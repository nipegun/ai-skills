#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3

import argparse
import glob
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys


cRuntimeDirectories = ("dev", "proc", "sys", "run", "tmp", "var/run", "var/lock")
cMountColumns = "TARGET,SOURCE,FSTYPE,FSROOT,MAJ:MIN,OPTIONS"


def fDirectory(pValue):
  vPath = Path(pValue).expanduser().resolve(strict=True)
  if not vPath.is_dir():
    raise ValueError(f"{vPath!s} must be a directory or a mounted filesystem.")
  return vPath


def fFindMounts(pArguments, pColumns):
  vResult = subprocess.run(
    ["findmnt", "--kernel", "--json", "--output", pColumns, *pArguments],
    check=True, stdout=subprocess.PIPE, text=True, errors="surrogateescape",
  )
  return json.loads(vResult.stdout)["filesystems"]


def fBackingPath(pPath, pMount):
  return Path(pMount["fsroot"]) / pPath.relative_to(pMount["target"])


def fExcludePath(pPath):
  vPattern = glob.escape(pPath)
  # Rsync interprets backslashes as escapes once a pattern contains a wildcard.
  if vPattern != pPath:
    vPattern = vPattern.replace("\\", "\\\\")
  return f"--exclude=/{vPattern}"


def fMountExclusions(pBase, pMounts, pRuntime=()):
  sPaths = set()
  for vMount in pMounts:
    vTarget = Path(vMount["target"])
    if vTarget == pBase or not vTarget.is_relative_to(pBase):
      continue
    vRelative = vTarget.relative_to(pBase)
    if not any(vRelative.is_relative_to(vDirectory) for vDirectory in pRuntime):
      sPaths.add(str(vRelative))
  return sorted(sPaths)


def fMain():
  vParser = argparse.ArgumentParser(
    description="Preview or replicate local Linux files with rsync.", allow_abbrev=False,
  )
  vParser.add_argument("source", help="Existing source directory or mount point")
  vParser.add_argument("destination", help="Existing destination directory or mount point")
  vParser.add_argument(
    "--linux-root", action="store_true", help="Skip runtime data from a Linux system root",
  )
  vParser.add_argument("--apply", action="store_true", help="Write changes to the destination")
  vParser.add_argument("--delete", action="store_true", help="Remove extra destination files")
  vParser.add_argument("--checksum", action="store_true", help="Compare file contents by checksum")
  vArgs = vParser.parse_args()

  vSource = fDirectory(vArgs.source)
  vDestination = fDirectory(vArgs.destination)
  if vDestination.samefile("/"):
    raise ValueError("Choose a destination other than the running system root.")
  if vSource.samefile("/") and not vArgs.linux_root:
    raise ValueError("Use --linux-root when copying the running system root.")

  vSourceMount, = fFindMounts(["--first-only", "--target", str(vSource)], cMountColumns)
  vDestinationMount, = fFindMounts(["--first-only", "--target", str(vDestination)], cMountColumns)
  vSourceBacking = fBackingPath(vSource, vSourceMount)
  vDestinationBacking = fBackingPath(vDestination, vDestinationMount)
  if vSource.samefile(vDestination) or (
    vSourceMount["maj:min"] == vDestinationMount["maj:min"]
    and (
      vSourceBacking.is_relative_to(vDestinationBacking)
      or vDestinationBacking.is_relative_to(vSourceBacking)
    )
  ):
    raise ValueError("Choose independent source and destination directories that do not overlap.")
  if "ro" in vDestinationMount["options"].split(","):
    raise ValueError("The destination filesystem is mounted read-only.")
  if vDestinationMount["fstype"] in {"vfat", "msdos", "exfat", "fuse.exfat"}:
    raise ValueError("Choose a destination filesystem that supports Linux ownership and permissions.")
  if os.geteuid() != 0:
    if vArgs.linux_root and vArgs.apply:
      raise ValueError("Run the Linux root copy with root privileges to preserve system ownership.")
    print("Full ownership and privileged attributes require root privileges.", file=sys.stderr)

  vVersion = subprocess.run(
    ["rsync", "--version"], check=True, stdout=subprocess.PIPE, text=True,
  ).stdout
  lCommand = [
    "rsync", "--archive", "--hard-links", "--acls", "--xattrs", "--sparse",
    "--numeric-ids", "--super", "--atimes", "--open-noatime", "--modify-window=-1",
    "--one-file-system", "--itemize-changes",
  ]
  vCapabilities = " ".join(vVersion.split())
  if re.search(r"(?<!no )\bcrtimes\b", vCapabilities):
    lCommand.append("--crtimes")
  else:
    print("This rsync build lacks support for creation time (btime).", file=sys.stderr)

  lMounts = fFindMounts(["--list"], "TARGET")
  lRuntime = cRuntimeDirectories if vArgs.linux_root else ()
  lSourceExclusions = fMountExclusions(vSource, lMounts, lRuntime)
  lDestinationExclusions = fMountExclusions(vDestination, lMounts)
  if vArgs.linux_root:
    lCommand.extend(f"--exclude=/{vDirectory}/**" for vDirectory in lRuntime)
    lCommand.append("--exclude=/lost+found/")
  # Exclude destination mounts on both sides, including from mirror deletions.
  lCommand.extend(fExcludePath(vPath) for vPath in sorted(set(lSourceExclusions + lDestinationExclusions)))
  if not vArgs.apply:
    lCommand.append("--dry-run")
  if vArgs.delete:
    lCommand.append("--delete-delay")
  if vArgs.checksum:
    lCommand.append("--checksum")
  lCommand.extend(("--", f"{str(vSource).rstrip('/')}/", f"{vDestination}/"))

  print(f"Source {str(vSource)!r} on {vSourceMount['source']} ({vSourceMount['fstype']})", file=sys.stderr)
  print(
    f"Destination {str(vDestination)!r} on {vDestinationMount['source']} ({vDestinationMount['fstype']})",
    file=sys.stderr,
  )
  for vRole, lPaths in (("source", lSourceExclusions), ("destination", lDestinationExclusions)):
    for vPath in lPaths:
      print(f"Skipping nested {vRole} mount /{vPath}", file=sys.stderr)
  print(shlex.join(lCommand), file=sys.stderr, flush=True)
  return subprocess.run(lCommand).returncode


if __name__ == "__main__":
  try:
    sys.exit(fMain())
  except (OSError, ValueError, subprocess.CalledProcessError) as vError:
    print(f"Cannot replicate filesystem. {vError}", file=sys.stderr)
    sys.exit(1)
  except KeyboardInterrupt:
    sys.exit(130)
