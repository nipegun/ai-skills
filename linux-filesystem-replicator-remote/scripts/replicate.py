#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3

import argparse
import datetime
import glob
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
import uuid


cRuntimePaths = ("/dev", "/proc", "/sys", "/run", "/tmp", "/var/run", "/var/lock")
cLocalMountColumns = "TARGET,SOURCE,FSTYPE,FSROOT,MAJ:MIN,OPTIONS"

cVirtualFsTypes = {
  "autofs", "binfmt_misc", "bpf", "cgroup", "cgroup2", "configfs", "debugfs",
  "devpts", "devtmpfs", "efivarfs", "fuse.gvfsd-fuse", "fuse.lxcfs",
  "fuse.portal", "fusectl", "hugetlbfs", "mqueue", "nfsd", "nsfs", "overlay",
  "proc", "pstore", "ramfs", "rpc_pipefs", "securityfs", "sysfs", "tmpfs",
  "tracefs",
}
cHardBlockedFsTypes = {
  "autofs", "binfmt_misc", "bpf", "cgroup", "cgroup2", "configfs", "debugfs",
  "devpts", "devtmpfs", "efivarfs", "fusectl", "hugetlbfs", "mqueue", "nfsd",
  "nsfs", "proc", "pstore", "securityfs", "sysfs", "tracefs",
}
cNetworkFsTypes = {
  "9p", "afs", "ceph", "cifs", "fuse.rclone", "fuse.s3fs", "fuse.sshfs",
  "glusterfs", "lustre", "ncpfs", "nfs", "nfs4", "smb3", "smbfs",
}
cImageFsTypes = {"erofs", "iso9660", "squashfs", "udf"}
cPersistentFsTypes = {
  "bcachefs", "btrfs", "exfat", "ext2", "ext3", "ext4", "f2fs", "fat",
  "fuse.exfat", "hfsplus", "jfs", "minix", "msdos", "nilfs2", "ntfs", "ntfs3",
  "reiserfs", "ufs", "vfat", "xfs", "zfs",
}
cIncompatibleLocalFsTypes = {"exfat", "fuse.exfat", "msdos", "vfat"}


def fNormalizeMountPath(pPath):
  vText = (pPath or "").strip()
  if not vText.startswith("/"):
    raise ValueError(f"Mount point {pPath!r} must be an absolute POSIX path.")
  vNormalized = str(PurePosixPath(vText))
  return "/" if vNormalized == "/" else vNormalized.rstrip("/")


def fNormalizeFsRoot(pFsRoot):
  vText = (pFsRoot or "/").strip()
  if not vText.startswith("/"):
    return vText
  vNormalized = str(PurePosixPath(vText))
  return "/" if vNormalized == "/" else vNormalized.rstrip("/")


def fSplitRemoteSpec(pRemote):
  vText = (pRemote or "").strip()
  if not vText or vText.startswith("-"):
    raise ValueError("Specify a valid remote SSH target as [user@]host.")
  if "/" in vText:
    raise ValueError(
      "Specify the remote SSH target as [user@]host without ':/path' "
      "(partitions are discovered automatically; use --only-mount to filter)."
    )
  if "@" in vText:
    vUser, vHost = vText.rsplit("@", 1)
    if not vUser or not vHost:
      raise ValueError(f"Invalid remote SSH target {pRemote!r}.")
    vPrefix = f"{vUser}@"
  else:
    vPrefix = ""
    vHost = vText

  if vHost.startswith("[") and vHost.endswith("]"):
    vInner = vHost[1:-1]
    if not vInner or ":" not in vInner:
      raise ValueError(f"Invalid bracketed IPv6 host in {pRemote!r}.")
    return f"{vPrefix}{vInner}", f"{vPrefix}[{vInner}]"

  if vHost.count(":") >= 2:
    return f"{vPrefix}{vHost}", f"{vPrefix}[{vHost}]"

  if ":" in vHost:
    raise ValueError(
      "Specify the remote SSH target as [user@]host without ':'; "
      "use --port for a custom SSH port."
    )
  return f"{vPrefix}{vHost}", f"{vPrefix}{vHost}"


def fPartitionFolderName(pTarget, pUsedNames):
  vStripped = pTarget.strip("/")
  if not vStripped:
    vBase = "PartRoot"
  elif vStripped.lower() in {"boot/efi", "efi"}:
    vBase = "PartEFI"
  else:
    lTokens = re.findall(r"[A-Za-z0-9]+", vStripped)
    if not lTokens:
      vBase = "PartCustom"
    else:
      lParts = []
      for vToken in lTokens:
        if vToken.lower() == "efi":
          lParts.append("EFI")
        elif len(vToken) > 1 and vToken.isupper():
          lParts.append(vToken)
        else:
          lParts.append(vToken[0].upper() + vToken[1:].lower())
      vBase = "Part" + "".join(lParts)

  vCandidate = vBase
  vSuffix = 2
  while vCandidate in pUsedNames:
    vCandidate = f"{vBase}{vSuffix}"
    vSuffix += 1
  pUsedNames.add(vCandidate)
  return vCandidate


def fBuildSshBase(pArgs):
  lSsh = ["ssh"]
  if pArgs.port is not None:
    if pArgs.port <= 0 or pArgs.port > 65535:
      raise ValueError("SSH port must be between 1 and 65535.")
    lSsh.extend(["-p", str(pArgs.port)])
  if pArgs.identity:
    vIdentity = Path(pArgs.identity).expanduser().resolve(strict=True)
    lSsh.extend(["-i", str(vIdentity)])
  for vOption in pArgs.ssh_option:
    lSsh.extend(["-o", vOption])
  return lSsh


def fProbeRemote(pSshBase, pSshHost, pRemoteSudo):
  vMarker = f"__REPL_{uuid.uuid4().hex}__"
  vScript = "\n".join([
    "set -eu",
    "export LC_ALL=C",
    f"printf '%s_UID\\n' '{vMarker}'",
    "id -u",
    f"printf '%s_HOST\\n' '{vMarker}'",
    "uname -n 2>/dev/null || hostname 2>/dev/null || true",
    f"printf '%s_KERNEL\\n' '{vMarker}'",
    "uname -sr 2>/dev/null || true",
    f"printf '%s_ARCH\\n' '{vMarker}'",
    "uname -m 2>/dev/null || true",
    f"printf '%s_OS\\n' '{vMarker}'",
    "cat /etc/os-release 2>/dev/null || true",
    f"printf '%s_RSYNC\\n' '{vMarker}'",
    "rsync --version 2>/dev/null || true",
    f"printf '%s_FINDMNT\\n' '{vMarker}'",
    (
      "findmnt --kernel --json --list --output "
      "TARGET,SOURCE,FSTYPE,FSROOT,MAJ:MIN,OPTIONS,UUID,PARTUUID,LABEL,PARTLABEL,SIZE "
      "2>/dev/null || "
      "findmnt --kernel --json --list --output "
      "TARGET,SOURCE,FSTYPE,FSROOT,MAJ:MIN,OPTIONS 2>/dev/null || true"
    ),
    f"printf '%s_MOUNTINFO\\n' '{vMarker}'",
    "cat /proc/self/mountinfo 2>/dev/null || true",
    f"printf '%s_LSBLK\\n' '{vMarker}'",
    (
      "lsblk --json -o PATH,FSTYPE,LABEL,UUID,PARTTYPE,PARTLABEL,PARTUUID,SIZE "
      "2>/dev/null || true"
    ),
    f"printf '%s_FSTAB\\n' '{vMarker}'",
    "cat /etc/fstab 2>/dev/null || true",
    f"printf '%s_END\\n' '{vMarker}'",
  ]) + "\n"

  lRemoteCmd = ["sudo", "-n", "sh", "-s"] if pRemoteSudo else ["sh", "-s"]
  vResult = subprocess.run(
    [*pSshBase, "--", pSshHost, *lRemoteCmd],
    input=vScript, stdout=subprocess.PIPE, text=True, errors="surrogateescape",
    check=False,
  )
  if vResult.returncode != 0:
    raise ValueError(
      f"SSH discovery on {pSshHost!r} failed with exit code {vResult.returncode}."
    )

  dSections = {}
  vCurrentKey = None
  lBuffer = []
  vPrefix = f"{vMarker}_"
  for vLine in vResult.stdout.splitlines():
    if vLine.startswith(vPrefix):
      if vCurrentKey is not None:
        dSections[vCurrentKey] = "\n".join(lBuffer).strip()
      vCurrentKey = vLine[len(vPrefix):].strip()
      lBuffer = []
    elif vCurrentKey is not None:
      lBuffer.append(vLine)

  if "END" not in dSections and vCurrentKey != "END":
    raise ValueError(f"Incomplete discovery payload received from {pSshHost!r}.")
  return dSections


def fUnescapeMountInfo(pText):
  return re.sub(r"\\([0-7]{3})", lambda pMatch: chr(int(pMatch.group(1), 8)), pText)


def fParseMountInfo(pText):
  lMounts = []
  for vIndex, vLine in enumerate(pText.splitlines()):
    vStripped = vLine.strip()
    if not vStripped:
      continue
    lTokens = vStripped.split(" ")
    if "-" not in lTokens[6:]:
      continue
    vSep = lTokens.index("-", 6)
    lRight = lTokens[vSep + 1:]
    if len(lRight) < 2:
      continue
    vRawTarget = fUnescapeMountInfo(lTokens[4])
    if not vRawTarget.startswith("/"):
      continue
    vMountOpts = lTokens[5]
    vSuperOpts = lRight[2] if len(lRight) > 2 else ""
    sOpts = set(filter(None, f"{vMountOpts},{vSuperOpts}".split(",")))
    lMounts.append({
      "index": vIndex,
      "target": fNormalizeMountPath(vRawTarget),
      "source": fUnescapeMountInfo(lRight[1]),
      "fstype": lRight[0],
      "fsroot": fNormalizeFsRoot(fUnescapeMountInfo(lTokens[3])),
      "maj:min": lTokens[2],
      "options": ",".join(sorted(sOpts)),
      "uuid": None,
      "partuuid": None,
      "label": None,
      "partlabel": None,
      "parttype": None,
      "size": None,
    })
  return lMounts


def fFlattenFindMnt(pItems, pResult=None):
  if pResult is None:
    pResult = []
  for dItem in pItems:
    dLower = {k.lower(): v for k, v in dItem.items() if k.lower() != "children"}
    pResult.append(dLower)
    if isinstance(dItem.get("children"), list):
      fFlattenFindMnt(dItem["children"], pResult)
  return pResult


def fParseLsblk(pText):
  if not pText:
    return {}
  try:
    dPayload = json.loads(pText)
  except json.JSONDecodeError:
    return {}
  dDevices = {}

  def fWalk(pItems):
    for dNode in pItems:
      vPath = dNode.get("path")
      if vPath:
        dDevices[vPath] = {k.lower(): v for k, v in dNode.items() if k.lower() != "children"}
      if isinstance(dNode.get("children"), list):
        fWalk(dNode["children"])

  if isinstance(dPayload.get("blockdevices"), list):
    fWalk(dPayload["blockdevices"])
  return dDevices


def fParseRemoteMounts(pSections):
  dLsblk = fParseLsblk(pSections.get("LSBLK", ""))
  lMounts = []
  vFindMntText = pSections.get("FINDMNT", "")
  if vFindMntText:
    try:
      lRaw = fFlattenFindMnt(json.loads(vFindMntText).get("filesystems", []))
      for vIndex, dItem in enumerate(lRaw):
        vTargetRaw = dItem.get("target")
        if not vTargetRaw or not str(vTargetRaw).startswith("/"):
          continue
        vSource = str(dItem.get("source") or "")
        vBaseDev = vSource.split("[", 1)[0]
        dBlk = dLsblk.get(vBaseDev, {})
        lMounts.append({
          "index": vIndex,
          "target": fNormalizeMountPath(str(vTargetRaw)),
          "source": vSource,
          "fstype": str(dItem.get("fstype") or ""),
          "fsroot": fNormalizeFsRoot(str(dItem.get("fsroot") or "/")),
          "maj:min": str(dItem.get("maj:min") or ""),
          "options": str(dItem.get("options") or ""),
          "uuid": dItem.get("uuid") or dBlk.get("uuid"),
          "partuuid": dItem.get("partuuid") or dBlk.get("partuuid"),
          "label": dItem.get("label") or dBlk.get("label"),
          "partlabel": dItem.get("partlabel") or dBlk.get("partlabel"),
          "parttype": dBlk.get("parttype"),
          "size": dItem.get("size") or dBlk.get("size"),
        })
    except json.JSONDecodeError:
      lMounts = []

  if not lMounts:
    lMounts = fParseMountInfo(pSections.get("MOUNTINFO", ""))
    for dMount in lMounts:
      vBaseDev = dMount["source"].split("[", 1)[0]
      dBlk = dLsblk.get(vBaseDev, {})
      for vField in ("uuid", "partuuid", "label", "partlabel", "parttype", "size"):
        if not dMount.get(vField) and dBlk.get(vField):
          dMount[vField] = dBlk.get(vField)

  if not lMounts:
    raise ValueError("Could not read mounted filesystems from the remote Linux host.")
  return lMounts


def fParseOsPrettyName(pText):
  for vLine in (pText or "").splitlines():
    if vLine.startswith("PRETTY_NAME="):
      return vLine.split("=", 1)[1].strip().strip('"').strip("'")
  return "Linux"


def fCheckUnmountedFstab(pFstabText, pActiveTargets):
  lWarnings = []
  sIgnoredTypes = (
    cVirtualFsTypes | cNetworkFsTypes | cImageFsTypes | {"none", "swap", "ignore", "auto"}
  )
  for vLine in (pFstabText or "").splitlines():
    vClean = vLine.split("#", 1)[0].strip()
    if not vClean:
      continue
    lFields = vClean.split()
    if len(lFields) < 3:
      continue
    vSpec, vMountPoint, vFsType = lFields[0], lFields[1], lFields[2].lower()
    vOptions = lFields[3] if len(lFields) >= 4 else "defaults"
    if not vMountPoint.startswith("/") or vFsType in sIgnoredTypes:
      continue
    if vSpec.startswith(("/dev/sr", "/dev/cdrom", "/dev/fd")):
      continue
    vTarget = fNormalizeMountPath(fUnescapeMountInfo(vMountPoint))
    if vTarget.startswith(("/media/", "/proc/", "/sys/", "/dev/", "/run/")):
      continue
    sOptTokens = set(vOptions.split(","))
    if "bind" in sOptTokens or "rbind" in sOptTokens:
      continue
    if vTarget not in pActiveTargets:
      lWarnings.append({
        "target": vTarget,
        "spec": vSpec,
        "fstype": vFsType,
        "options": vOptions,
      })
  return lWarnings


def fIsUnderRuntime(pTarget):
  if pTarget == "/":
    return False
  vPure = PurePosixPath(pTarget)
  return any(
    vPure == PurePosixPath(vRuntime) or vPure.is_relative_to(PurePosixPath(vRuntime))
    for vRuntime in cRuntimePaths
  )


def fSelectRemotePartitions(pAllMounts, pOnlyMounts, pSkipMounts, pIncludeMounts):
  lNonAutofs = [dMount for dMount in pAllMounts if dMount["fstype"] != "autofs"]

  dTopmostByTarget = {}
  lSkipped = []
  for dMount in lNonAutofs:
    vTarget = dMount["target"]
    if vTarget in dTopmostByTarget:
      dShadowed = dTopmostByTarget[vTarget]
      lSkipped.append({
        "target": vTarget,
        "source": dShadowed["source"],
        "fstype": dShadowed["fstype"],
        "reason": "shadowed by a later mount on the same mount point",
      })
    dTopmostByTarget[vTarget] = dMount

  lVisibleMounts = list(dTopmostByTarget.values())
  sVisibleTargets = set(dTopmostByTarget.keys())

  for vRequested in sorted(pOnlyMounts | pIncludeMounts):
    if vRequested not in sVisibleTargets:
      raise ValueError(f"Remote host has no active filesystem mounted at {vRequested!r}.")

  lCandidates = []
  vVirtualCount = 0
  vSnapLoopCount = 0
  for dMount in lVisibleMounts:
    vTarget = dMount["target"]
    vFstype = dMount["fstype"].lower()
    vSource = dMount["source"]
    vForced = vTarget in pIncludeMounts

    if vTarget in pSkipMounts:
      lSkipped.append({
        "target": vTarget, "source": vSource, "fstype": vFstype,
        "reason": "excluded by --skip-mount",
      })
      continue

    if pOnlyMounts and vTarget not in pOnlyMounts:
      if vFstype not in cVirtualFsTypes and not fIsUnderRuntime(vTarget):
        lSkipped.append({
          "target": vTarget, "source": vSource, "fstype": vFstype,
          "reason": "not selected in --only-mount",
        })
      continue

    if vFstype in cHardBlockedFsTypes:
      if vForced or (pOnlyMounts and vTarget in pOnlyMounts):
        raise ValueError(
          f"Cannot clone kernel virtual filesystem {vTarget!r} ({vFstype})."
        )
      vVirtualCount += 1
      continue

    if not vForced:
      if vTarget != "/" and vFstype in cVirtualFsTypes:
        vVirtualCount += 1
        continue

      if fIsUnderRuntime(vTarget):
        if vFstype not in cVirtualFsTypes:
          lSkipped.append({
            "target": vTarget, "source": vSource, "fstype": vFstype,
            "reason": "mounted inside runtime path (use --include-mount to include)",
          })
        else:
          vVirtualCount += 1
        continue

      if vFstype in cNetworkFsTypes:
        lSkipped.append({
          "target": vTarget, "source": vSource, "fstype": vFstype,
          "reason": "network/remote filesystem (use --include-mount to include)",
        })
        continue

      vIsSnap = PurePosixPath(vTarget).is_relative_to(PurePosixPath("/snap"))
      vIsImage = (
        vFstype in cImageFsTypes
        or vSource.startswith(("/dev/sr", "/dev/cdrom", "/dev/fd"))
        or (vSource.startswith("/dev/loop") and vFstype not in cPersistentFsTypes)
      )
      if vTarget != "/" and (vIsSnap or vIsImage):
        if vIsSnap:
          vSnapLoopCount += 1
        else:
          lSkipped.append({
            "target": vTarget, "source": vSource, "fstype": vFstype,
            "reason": "read-only image or loop mount (use --include-mount to include)",
          })
        continue

      if vFstype == "btrfs" and (vTarget == "/.snapshots" or vTarget.endswith("/.snapshots")):
        lSkipped.append({
          "target": vTarget, "source": vSource, "fstype": vFstype,
          "reason": "Btrfs snapshot repository (use --include-mount to include)",
        })
        continue

      vIsPersistent = (
        vTarget == "/"
        or vFstype in cPersistentFsTypes
        or (vFstype == "fuseblk" and vSource.startswith("/dev/"))
        or (
          vSource.startswith("/dev/")
          and not vSource.startswith(("/dev/loop", "/dev/ram"))
        )
      )
      if not vIsPersistent:
        lSkipped.append({
          "target": vTarget, "source": vSource, "fstype": vFstype,
          "reason": f"non-disk filesystem ({vFstype})",
        })
        continue

    lCandidates.append(dMount)

  lBindCheckOrder = sorted(
    lCandidates,
    key=lambda dItem: (
      0 if dItem["target"] == "/" else 1,
      len(PurePosixPath(dItem["fsroot"]).parts),
      len(PurePosixPath(dItem["target"]).parts),
      dItem["index"],
    ),
  )

  lAccepted = []
  for dCandidate in lBindCheckOrder:
    vCandTarget = dCandidate["target"]
    vCandRoot = PurePosixPath(dCandidate["fsroot"])
    dCovering = None
    if vCandTarget not in pIncludeMounts and dCandidate["maj:min"] and dCandidate["fsroot"].startswith("/"):
      for dExisting in lAccepted:
        if dExisting["maj:min"] != dCandidate["maj:min"] or not dExisting["fsroot"].startswith("/"):
          continue
        vExistingRoot = PurePosixPath(dExisting["fsroot"])
        if vCandRoot == vExistingRoot or vCandRoot.is_relative_to(vExistingRoot):
          dCovering = dExisting
          break
    if dCovering is not None:
      lSkipped.append({
        "target": vCandTarget,
        "source": dCandidate["source"],
        "fstype": dCandidate["fstype"],
        "reason": (
          f"bind mount already covered by {dCovering['target']} "
          f"(fsroot {dCandidate['fsroot']})"
        ),
      })
    else:
      lAccepted.append(dCandidate)

  lOrdered = sorted(
    lAccepted,
    key=lambda dItem: (
      0 if dItem["target"] == "/" else 1,
      PurePosixPath(dItem["target"]).parts,
    ),
  )

  sUsedNames = set()
  for dPartition in lOrdered:
    dPartition["folder"] = fPartitionFolderName(dPartition["target"], sUsedNames)

  if not lOrdered:
    raise ValueError("No remote persistent partitions matched the selection criteria.")

  dStats = {
    "virtual_skipped_count": vVirtualCount,
    "snap_loop_skipped_count": vSnapLoopCount,
    "visible_targets": sVisibleTargets,
  }
  return lOrdered, lSkipped, dStats


def fFindLocalMounts(pArguments, pColumns):
  vResult = subprocess.run(
    ["findmnt", "--kernel", "--json", "--output", pColumns, *pArguments],
    check=True, stdout=subprocess.PIPE, text=True, errors="surrogateescape",
  )
  return json.loads(vResult.stdout)["filesystems"]


def fNearestExistingDirectory(pPath):
  vProbe = pPath
  while not vProbe.exists():
    vParent = vProbe.parent
    if vParent == vProbe:
      break
    vProbe = vParent
  if not vProbe.is_dir():
    raise ValueError(f"Ancestor {vProbe!s} exists and is not a directory.")
  return vProbe


def fValidateDestination(pRawDestination, pPartitions):
  vExpanded = Path(os.path.abspath(Path(pRawDestination).expanduser()))
  vNearest = fNearestExistingDirectory(vExpanded)
  vExistingAncestor = vNearest.resolve(strict=True)
  if vExpanded.exists():
    vDestination = vExpanded.resolve(strict=True)
    if not vDestination.is_dir():
      raise ValueError(f"Destination {vDestination!s} exists and is not a directory.")
  else:
    vRelativeTail = vExpanded.relative_to(vNearest)
    vDestination = vExistingAncestor / vRelativeTail

  if vDestination == Path("/") or (vDestination.exists() and vDestination.samefile("/")):
    raise ValueError("Choose a destination directory other than the local system root '/'.")

  lProtectedLocalDirs = ("/bin", "/boot", "/dev", "/etc", "/lib", "/lib64", "/proc", "/sbin", "/sys", "/usr", "/var")
  for vProtected in lProtectedLocalDirs:
    if str(vDestination) == vProtected:
      raise ValueError(f"Refusing to use local system directory {vDestination!s} as clone base.")

  dBaseMount, = fFindLocalMounts(["--first-only", "--target", str(vExistingAncestor)], cLocalMountColumns)
  if "ro" in dBaseMount["options"].split(","):
    raise ValueError(f"Local destination filesystem on {dBaseMount['source']} is mounted read-only.")
  if dBaseMount["fstype"] in cIncompatibleLocalFsTypes:
    raise ValueError(
      f"Local destination filesystem ({dBaseMount['fstype']}) does not support Linux ownership and permissions."
    )

  for dPartition in pPartitions:
    vPartPath = vDestination / dPartition["folder"]
    if vPartPath.exists() and not vPartPath.is_dir():
      raise ValueError(f"Target path {vPartPath!s} exists and is not a directory.")
    vPartAncestor = fNearestExistingDirectory(vPartPath).resolve(strict=True)
    dPartMount, = fFindLocalMounts(["--first-only", "--target", str(vPartAncestor)], cLocalMountColumns)
    if "ro" in dPartMount["options"].split(","):
      raise ValueError(f"Local partition destination {vPartPath!s} is on a read-only mount.")
    if dPartMount["fstype"] in cIncompatibleLocalFsTypes:
      raise ValueError(
        f"Local partition destination {vPartPath!s} is on {dPartMount['fstype']}, "
        "which lacks POSIX ownership and attributes."
      )
    dPartition["local_dir"] = vPartPath
    dPartition["local_mount"] = dPartMount

  return vDestination, dBaseMount


def fCollapseRelativePaths(pRelativePaths):
  lSorted = sorted(set(pRelativePaths), key=lambda pRel: (len(PurePosixPath(pRel).parts), pRel))
  lKept = []
  for vRel in lSorted:
    vPure = PurePosixPath(vRel)
    if not any(vPure.is_relative_to(PurePosixPath(vAncestor)) for vAncestor in lKept):
      lKept.append(vRel)
  return lKept


def fExcludePath(pPath, pContentsOnly=False):
  vPattern = glob.escape(pPath)
  vSuffix = "/**" if pContentsOnly else ""
  if vPattern != pPath or pContentsOnly:
    vPattern = vPattern.replace("\\", "\\\\")
  return f"--exclude=/{vPattern}{vSuffix}"


def fPartitionExclusions(pMountTarget, pAllRemoteMounts, pLocalDir, pLocalMounts):
  vBase = PurePosixPath(pMountTarget)

  lRuntimeRel = []
  for vRt in cRuntimePaths:
    vPureRt = PurePosixPath(vRt)
    if vPureRt != vBase and vPureRt.is_relative_to(vBase):
      lRuntimeRel.append(str(vPureRt.relative_to(vBase)))
  lRuntimeRel = fCollapseRelativePaths(lRuntimeRel)

  lNestedRemote = []
  for dOther in pAllRemoteMounts:
    vOther = PurePosixPath(dOther["target"])
    if vOther == vBase or not vOther.is_relative_to(vBase):
      continue
    vRel = vOther.relative_to(vBase)
    if not any(
      vRel == PurePosixPath(vRtRel) or vRel.is_relative_to(PurePosixPath(vRtRel))
      for vRtRel in lRuntimeRel
    ):
      lNestedRemote.append(str(vRel))
  lNestedRemote = fCollapseRelativePaths(lNestedRemote)

  lNestedLocal = []
  for dLocalMount in pLocalMounts:
    vLocalTarget = Path(dLocalMount["target"])
    if vLocalTarget == pLocalDir or not vLocalTarget.is_relative_to(pLocalDir):
      continue
    lNestedLocal.append(vLocalTarget.relative_to(pLocalDir).as_posix())
  lNestedLocal = fCollapseRelativePaths(lNestedLocal)

  return lRuntimeRel, lNestedRemote, lNestedLocal


def fParseRsyncInfo(pVersionText, pLabel):
  if not pVersionText or "rsync" not in pVersionText.lower():
    raise ValueError(f"{pLabel} rsync is missing or returned no version header.")
  vMatch = re.search(r"rsync\s+version\s+(\d+)\.(\d+)(?:\.(\d+))?", pVersionText)
  vVersionTuple = (
    (int(vMatch.group(1)), int(vMatch.group(2)), int(vMatch.group(3) or 0))
    if vMatch else (0, 0, 0)
  )
  vCapabilities = " ".join(pVersionText.split())
  return {
    "version": vVersionTuple,
    "acls": bool(re.search(r"(?<!no )\bACLs\b", vCapabilities)),
    "xattrs": bool(re.search(r"(?<!no )\bxattrs\b", vCapabilities)),
    "crtimes": bool(re.search(r"(?<!no )\bcrtimes\b", vCapabilities)),
  }


def fBuildRsyncBase(pLocalInfo, pRemoteInfo, pSshBase, pArgs):
  lCommand = [
    "rsync", "--archive", "--hard-links", "--sparse", "--numeric-ids",
    "--super", "--one-file-system", "--itemize-changes", "--protect-args",
  ]
  lNotes = []

  if pLocalInfo["acls"] and pRemoteInfo["acls"]:
    lCommand.append("--acls")
  else:
    if pArgs.apply and not pArgs.allow_reduced_metadata:
      raise ValueError(
        "One of the rsync endpoints lacks POSIX ACL support; "
        "install an ACL-capable rsync or pass --allow-reduced-metadata."
      )
    lNotes.append("POSIX ACL transfer disabled because an rsync endpoint lacks ACL support.")

  if pLocalInfo["xattrs"] and pRemoteInfo["xattrs"]:
    lCommand.append("--xattrs")
  else:
    if pArgs.apply and not pArgs.allow_reduced_metadata:
      raise ValueError(
        "One of the rsync endpoints lacks xattr support; "
        "install an xattr-capable rsync or pass --allow-reduced-metadata."
      )
    lNotes.append("Extended attribute (xattr) transfer disabled because an rsync endpoint lacks xattr support.")

  if pLocalInfo["version"] >= (3, 2, 0) and pRemoteInfo["version"] >= (3, 2, 0):
    lCommand.extend(["--atimes", "--open-noatime", "--modify-window=-1"])
  else:
    lNotes.append(
      "Using rsync < 3.2 compatibility mode (without --atimes, --open-noatime, and nanosecond --modify-window=-1)."
    )

  if pLocalInfo["crtimes"] and pRemoteInfo["crtimes"]:
    lCommand.append("--crtimes")
  else:
    lNotes.append("Creation time (btime) transfer is not supported by both rsync endpoints.")

  lCommand.extend(["--rsh", shlex.join(pSshBase)])
  if pArgs.remote_sudo:
    lCommand.append("--rsync-path=sudo -n rsync")
  if not pArgs.apply:
    lCommand.append("--dry-run")
  if pArgs.delete:
    lCommand.append("--delete-delay")
  if pArgs.checksum:
    lCommand.append("--checksum")
  return lCommand, lNotes


def fPrintDiscoverySummary(pSshHost, pRemoteMeta, pDestination, pBaseMount, pPartitions, pSkipped, pStats, pFstabWarnings):
  print(
    f"Remote host: {pSshHost} (hostname={pRemoteMeta['hostname']!r}, "
    f"os={pRemoteMeta['os']!r}, kernel={pRemoteMeta['kernel']!r}, "
    f"arch={pRemoteMeta['arch']!r}, remote_uid={pRemoteMeta['uid']})",
    file=sys.stderr,
  )
  print(
    f"Local base destination: {str(pDestination)!r} on {pBaseMount['source']} ({pBaseMount['fstype']})",
    file=sys.stderr,
  )
  print(f"Discovered {len(pPartitions)} remote partition(s) to replicate:", file=sys.stderr)
  for dPart in pPartitions:
    lDetails = [f"source={dPart['source']}", f"fstype={dPart['fstype']}"]
    if dPart.get("fsroot") and dPart["fsroot"] != "/":
      lDetails.append(f"fsroot={dPart['fsroot']}")
    if dPart.get("size"):
      lDetails.append(f"size={dPart['size']}")
    if dPart.get("uuid"):
      lDetails.append(f"uuid={dPart['uuid']}")
    print(
      f"  {dPart['target']} -> {dPart['local_dir']}/ ({', '.join(lDetails)})",
      file=sys.stderr,
    )

  if pStats["virtual_skipped_count"] or pStats["snap_loop_skipped_count"]:
    print(
      f"Filtered {pStats['virtual_skipped_count']} virtual/kernel mount(s) "
      f"and {pStats['snap_loop_skipped_count']} /snap loop mount(s).",
      file=sys.stderr,
    )
  for dSkip in pSkipped:
    print(
      f"Skipping remote mount {dSkip['target']} ({dSkip['source']}, {dSkip['fstype']}): {dSkip['reason']}",
      file=sys.stderr,
    )
  for dWarn in pFstabWarnings:
    print(
      f"WARNING: Remote /etc/fstab defines {dWarn['target']} ({dWarn['spec']}, {dWarn['fstype']}), "
      "which is not currently mounted on the remote system.",
      file=sys.stderr,
    )


def fWriteManifest(pDestination, pSshHost, pRemoteMeta, pPartitions, pSkipped, pFstabWarnings, pFstabText):
  vManifestPath = pDestination / "partitions-manifest.json"
  dManifest = {
    "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "remote_target": pSshHost,
    "remote_host": pRemoteMeta,
    "destination_base": str(pDestination),
    "partitions": [
      {
        "folder": dPart["folder"],
        "local_path": str(dPart["local_dir"]),
        "remote_mountpoint": dPart["target"],
        "source": dPart["source"],
        "fstype": dPart["fstype"],
        "fsroot": dPart["fsroot"],
        "maj_min": dPart["maj:min"],
        "options": dPart["options"],
        "uuid": dPart["uuid"],
        "partuuid": dPart["partuuid"],
        "label": dPart["label"],
        "partlabel": dPart["partlabel"],
        "parttype": dPart["parttype"],
        "size": dPart["size"],
        "runtime_exclusions": dPart.get("runtime_exclusions", []),
        "nested_mount_exclusions": dPart.get("nested_exclusions", []),
      }
      for dPart in pPartitions
    ],
    "skipped_mounts": pSkipped,
    "unmounted_fstab_entries": pFstabWarnings,
    "remote_fstab": (pFstabText or "").splitlines(),
  }
  vTempPath = pDestination / f".partitions-manifest.{os.getpid()}.tmp"
  vTempPath.write_text(json.dumps(dManifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  vTempPath.replace(vManifestPath)
  return vManifestPath


def fMain():
  vParser = argparse.ArgumentParser(
    description=(
      "Discover mounted partitions on a remote Linux host over SSH and "
      "preview or replicate each partition into <destination>/Part*/ directories with rsync."
    ),
    allow_abbrev=False,
  )
  vParser.add_argument("remote", help="Remote SSH target ([user@]host)")
  vParser.add_argument("destination", help="Local base directory (for example ./ClonedLinux)")
  vParser.add_argument(
    "--discover-only", action="store_true",
    help="Inspect remote partitions and planned Part* folders without running rsync",
  )
  vParser.add_argument("--apply", action="store_true", help="Create Part* folders and write changes")
  vParser.add_argument("--delete", action="store_true", help="Remove extra destination files per partition")
  vParser.add_argument("--checksum", action="store_true", help="Compare file contents by checksum")
  vParser.add_argument("-p", "--port", type=int, help="Remote SSH port")
  vParser.add_argument("-i", "--identity", help="Path to SSH private key")
  vParser.add_argument(
    "-o", "--ssh-option", action="append", default=[],
    help="Additional ssh -o KEY=VALUE option (repeatable)",
  )
  vParser.add_argument(
    "--remote-sudo", action="store_true",
    help="Run remote discovery and remote rsync via passwordless sudo (sudo -n)",
  )
  vParser.add_argument(
    "--only-mount", action="append", default=[],
    help="Replicate only the specified remote mount point (repeatable)",
  )
  vParser.add_argument(
    "--skip-mount", action="append", default=[],
    help="Exclude a specific remote mount point from replication (repeatable)",
  )
  vParser.add_argument(
    "--include-mount", action="append", default=[],
    help="Force-include a non-virtual remote mount point skipped by default (repeatable)",
  )
  vParser.add_argument(
    "--no-manifest", action="store_true",
    help="Do not write partitions-manifest.json in the base destination on --apply",
  )
  vParser.add_argument(
    "--allow-unprivileged", action="store_true",
    help="Permit --apply without root privileges on either side (ownership/xattrs will be incomplete)",
  )
  vParser.add_argument(
    "--allow-reduced-metadata", action="store_true",
    help="Permit --apply when an rsync endpoint lacks ACL or xattr support",
  )
  vArgs = vParser.parse_args()

  if vArgs.discover_only and vArgs.apply:
    raise ValueError("Cannot combine --discover-only with --apply.")

  vSshHost, vRsyncHost = fSplitRemoteSpec(vArgs.remote)
  sOnlyMounts = {fNormalizeMountPath(vItem) for vItem in vArgs.only_mount}
  sSkipMounts = {fNormalizeMountPath(vItem) for vItem in vArgs.skip_mount}
  sIncludeMounts = {fNormalizeMountPath(vItem) for vItem in vArgs.include_mount}
  if sSkipMounts & (sOnlyMounts | sIncludeMounts):
    raise ValueError("A mount point cannot be passed to --skip-mount and --only-mount/--include-mount simultaneously.")

  lSshBase = fBuildSshBase(vArgs)
  vLocalRsyncOut = subprocess.run(
    ["rsync", "--version"], check=True, stdout=subprocess.PIPE, text=True,
  ).stdout
  dLocalRsync = fParseRsyncInfo(vLocalRsyncOut, "Local")

  dSections = fProbeRemote(lSshBase, vSshHost, vArgs.remote_sudo)
  try:
    vRemoteUid = int((dSections.get("UID") or "").strip())
  except ValueError as vUidErr:
    raise ValueError("Could not determine effective UID on the remote host.") from vUidErr

  dRemoteMeta = {
    "hostname": (dSections.get("HOST") or "").strip() or vSshHost,
    "kernel": (dSections.get("KERNEL") or "").strip(),
    "arch": (dSections.get("ARCH") or "").strip(),
    "os": fParseOsPrettyName(dSections.get("OS", "")),
    "uid": vRemoteUid,
  }

  lAllRemoteMounts = fParseRemoteMounts(dSections)
  lPartitions, lSkipped, dStats = fSelectRemotePartitions(
    lAllRemoteMounts, sOnlyMounts, sSkipMounts, sIncludeMounts,
  )
  vDestination, dBaseMount = fValidateDestination(vArgs.destination, lPartitions)
  lFstabWarnings = fCheckUnmountedFstab(dSections.get("FSTAB", ""), dStats["visible_targets"])

  fPrintDiscoverySummary(
    vSshHost, dRemoteMeta, vDestination, dBaseMount,
    lPartitions, lSkipped, dStats, lFstabWarnings,
  )

  if vRemoteUid != 0:
    if vArgs.apply and not vArgs.allow_unprivileged:
      raise ValueError(
        f"Remote session runs as UID {vRemoteUid} (not root). Connect as root@{vSshHost.split('@')[-1]} "
        "or pass --remote-sudo so all files and privileged xattrs can be read."
      )
    print(
      f"WARNING: Remote session runs as UID {vRemoteUid}; unreadable root-owned files and "
      "privileged xattrs require root@host or --remote-sudo.",
      file=sys.stderr,
    )

  if os.geteuid() != 0:
    if vArgs.apply and not vArgs.allow_unprivileged:
      raise ValueError(
        "Run --apply with local root privileges to preserve system ownership, device nodes, and privileged xattrs."
      )
    print(
      "WARNING: Local process is not root; preserving numeric ownership and privileged attributes requires root.",
      file=sys.stderr,
    )

  if vArgs.discover_only:
    return 0

  dRemoteRsync = fParseRsyncInfo(dSections.get("RSYNC", ""), "Remote")
  lRsyncBase, lCapabilityNotes = fBuildRsyncBase(dLocalRsync, dRemoteRsync, lSshBase, vArgs)
  for vNote in lCapabilityNotes:
    print(vNote, file=sys.stderr)

  lLocalMounts = fFindLocalMounts(["--list"], "TARGET")
  for dPart in lPartitions:
    lRuntimeRel, lNestedRemote, lNestedLocal = fPartitionExclusions(
      dPart["target"], lAllRemoteMounts, dPart["local_dir"], lLocalMounts,
    )
    dPart["runtime_exclusions"] = lRuntimeRel
    dPart["nested_exclusions"] = lNestedRemote
    dPart["local_exclusions"] = lNestedLocal

  if vArgs.apply:
    vDestination.mkdir(parents=True, exist_ok=True)
    for dPart in lPartitions:
      dPart["local_dir"].mkdir(parents=True, exist_ok=True)
    if not vArgs.no_manifest:
      vManifestFile = fWriteManifest(
        vDestination, vSshHost, dRemoteMeta, lPartitions,
        lSkipped, lFstabWarnings, dSections.get("FSTAB", ""),
      )
      print(f"Wrote partition manifest to {str(vManifestFile)!r}", file=sys.stderr)

  vOverallExit = 0
  for vIdx, dPart in enumerate(lPartitions, start=1):
    vRemotePath = "/" if dPart["target"] == "/" else f"{dPart['target'].rstrip('/')}/"
    vRemoteSpec = f"{vRsyncHost}:{vRemotePath}"
    vLocalSpec = f"{dPart['local_dir']}/"

    lPartCmd = list(lRsyncBase)
    lPartCmd.extend(fExcludePath(vRel, pContentsOnly=True) for vRel in dPart["runtime_exclusions"])
    lPartCmd.append("--exclude=/lost+found/")
    lPartCmd.extend(fExcludePath(vRel, pContentsOnly=True) for vRel in dPart["nested_exclusions"])
    lPartCmd.extend(fExcludePath(vRel, pContentsOnly=False) for vRel in dPart["local_exclusions"])
    lPartCmd.extend(["--", vRemoteSpec, vLocalSpec])

    print(
      f"\n[{vIdx}/{len(lPartitions)}] Partition {dPart['target']!r} ({dPart['source']}, {dPart['fstype']}) "
      f"-> {str(dPart['local_dir'])!r}",
      file=sys.stderr,
    )
    for vRel in dPart["runtime_exclusions"]:
      print(f"  Skipping runtime directory contents /{vRel}/**", file=sys.stderr)
    for vRel in dPart["nested_exclusions"]:
      print(f"  Skipping nested remote mount contents /{vRel}/**", file=sys.stderr)
    for vRel in dPart["local_exclusions"]:
      print(f"  Skipping nested local mount /{vRel}", file=sys.stderr)
    print(shlex.join(lPartCmd), file=sys.stderr, flush=True)

    vCode = subprocess.run(lPartCmd).returncode
    if vCode != 0:
      if vCode == 24:
        print(
          f"WARNING: rsync reported vanished live source files (exit 24) while copying {dPart['target']!r}.",
          file=sys.stderr,
        )
        vOverallExit = 24
      else:
        print(
          f"ERROR: rsync failed for partition {dPart['target']!r} -> {str(dPart['local_dir'])!r} "
          f"(exit code {vCode}).",
          file=sys.stderr,
        )
        return vCode

  return vOverallExit


if __name__ == "__main__":
  try:
    sys.exit(fMain())
  except (OSError, ValueError, subprocess.CalledProcessError) as vError:
    print(f"Cannot replicate remote filesystem. {vError}", file=sys.stderr)
    sys.exit(1)
  except KeyboardInterrupt:
    sys.exit(130)
