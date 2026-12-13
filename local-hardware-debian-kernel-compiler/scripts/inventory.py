#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3

"""Collect read-only target evidence without loading drivers or changing the host."""

import argparse
import datetime
import gzip
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


def fRun(pArguments, pTimeout=30, pAllowedCodes=(0,)):
  if not shutil.which(pArguments[0]):
    return {"argv": pArguments, "status": "missing-command", "stdout": "", "stderr": ""}
  try:
    dEnvironment = os.environ.copy()
    dEnvironment["LC_ALL"] = "C"
    vResult = subprocess.run(pArguments, capture_output=True, text=True, errors="replace",
      timeout=pTimeout, env=dEnvironment, check=False)
    return {
      "argv": pArguments, "status": "ok" if vResult.returncode in pAllowedCodes else "failed",
      "returncode": vResult.returncode, "stdout": vResult.stdout, "stderr": vResult.stderr,
    }
  except (OSError, subprocess.TimeoutExpired) as vError:
    return {"argv": pArguments, "status": "failed", "stdout": "", "stderr": str(vError)}


def fRead(pPath, pWarnings):
  try:
    return pPath.read_text(encoding="utf-8", errors="replace")
  except OSError as vError:
    pWarnings.append({"path": str(pPath), "error": str(vError)})
    return ""


def fFindProxmoxEvidence(pReportsDir, pWarnings):
  vDmiDir = Path("/sys/class/dmi/id")
  for vField in ("bios_vendor", "bios_version", "sys_vendor", "product_name", "product_version",
      "product_family", "product_sku", "board_vendor", "board_name"):
    vPath = vDmiDir / vField
    if vPath.is_file() and re.search(r"\bproxmox\b", fRead(vPath, pWarnings), re.IGNORECASE):
      return f"SMBIOS field {vField} identifies Proxmox."

  vInterfaces = pReportsDir / "interfaces.txt"
  vText = fRead(vInterfaces, pWarnings)
  if not vText.strip():
    return ""
  try:
    lLinks = json.loads(vText)
  except json.JSONDecodeError as vError:
    pWarnings.append({"path": str(vInterfaces), "error": str(vError)})
    return ""

  if not isinstance(lLinks, list):
    return ""
  for dLink in lLinks:
    if not isinstance(dLink, dict):
      continue
    vName = dLink.get("ifname")
    vAddress = dLink.get("permaddr") or dLink.get("address")
    if (isinstance(vName, str) and isinstance(vAddress, str)
        and re.fullmatch(r"bc:24:11(?::[0-9a-f]{2}){3}", vAddress, re.IGNORECASE)
        and (Path("/sys/class/net") / vName / "device").is_symlink()):
      return f"Interface {vName} uses the Proxmox VE MAC prefix BC:24:11."
  return ""


def fTargetEnvironment(pReports, pReportsDir, pProxmoxEvidence, pWarnings):
  dVirt = pReports["virtualization"]
  dContainer = pReports["container"]
  vVirt = dVirt["stdout"].strip()
  vKind = "unknown"
  vEvidence = "The available virtualization reports do not identify the target."

  if dContainer.get("returncode") == 0:
    vKind = "container"
    vEvidence = f"systemd-detect-virt --container returned {dContainer['stdout'].strip()}."
  elif pReports["chroot"].get("returncode") == 0:
    vKind = "chroot"
    vEvidence = "systemd-detect-virt --chroot detected a chroot."
  elif dContainer.get("returncode") == 1 and dContainer["stdout"].strip() == "none":
    if pProxmoxEvidence:
      vKind = "proxmox-vm"
      vEvidence = f"Confirmed Proxmox VE host: {pProxmoxEvidence}"
    elif dVirt.get("returncode") == 1 and vVirt == "none":
      vKind = "bare-metal"
      vEvidence = "systemd-detect-virt reported no virtualization."
    elif dVirt.get("returncode") == 0 and vVirt:
      vKind = "vm"
      vEvidence = f"systemd-detect-virt returned {vVirt}."
      if vVirt in ("kvm", "qemu"):
        vProxmox = fFindProxmoxEvidence(pReportsDir, pWarnings)
        if vProxmox:
          vKind = "proxmox-vm"
          vEvidence = vProxmox

  dSuffixes = {"proxmox-vm": "-proxmox-vm-debian", "bare-metal": "-local-hardware"}
  return {"kind": vKind, "virtualization": vVirt or None, "localversion": dSuffixes.get(vKind),
    "evidence": vEvidence}


def fModuleName(pName):
  return pName.replace("-", "_")


def fCollectDevices(pRelease, pModules, pWarnings):
  lDevices = []
  dAliases = {}
  for vDirectory, lDirectories, lFiles in os.walk("/sys/devices", followlinks=False,
      onerror=lambda pError: pWarnings.append({"path": pError.filename, "error": str(pError)})):
    vPath = Path(vDirectory)
    vDriverLink = vPath / "driver"
    if "modalias" not in lFiles and not vDriverLink.is_symlink():
      continue
    dDevice = {"sysfs_path": str(vPath), "modalias": "", "driver": None, "module": None}
    if "modalias" in lFiles:
      dDevice["modalias"] = fRead(vPath / "modalias", pWarnings).strip()
    try:
      if vDriverLink.is_symlink():
        dDevice["driver"] = vDriverLink.resolve(strict=True).name
      if (vDriverLink / "module").is_symlink():
        dDevice["module"] = fModuleName((vDriverLink / "module").resolve(strict=True).name)
        pModules.setdefault(dDevice["module"], set()).add(f"bound:{vPath}")
    except OSError as vError:
      pWarnings.append({"path": str(vDriverLink), "error": str(vError)})
    vAlias = dDevice["modalias"]
    if vAlias:
      if vAlias not in dAliases:
        dAliases[vAlias] = fRun(["modprobe", "--set-version", pRelease, "--resolve-alias", "--", vAlias])
      dResolution = dAliases[vAlias]
      lCandidates = [fModuleName(vLine.strip()) for vLine in dResolution["stdout"].splitlines()
        if re.fullmatch(r"[A-Za-z0-9_-]+", vLine.strip())]
      dDevice["candidate_modules"] = lCandidates
      dDevice["alias_status"] = dResolution["status"]
      if not lCandidates:
        dDevice["needs_review"] = "No current-kernel alias match; inspect built-ins and new source."
      for vModule in lCandidates:
        pModules.setdefault(vModule, set()).add(f"alias:{vAlias}")
    lDevices.append(dDevice)
  return lDevices, dAliases


def fCollectInitramfsInfo(pSnapshots, pWarnings):
  dCompressorSymbols = {
    "gzip": "CONFIG_RD_GZIP",
    "bzip2": "CONFIG_RD_BZIP2",
    "lzma": "CONFIG_RD_LZMA",
    "xz": "CONFIG_RD_XZ",
    "lzo": "CONFIG_RD_LZO",
    "lz4": "CONFIG_RD_LZ4",
    "zstd": "CONFIG_RD_ZSTD",
  }
  lConfFiles = [Path("/etc/initramfs-tools/initramfs.conf")]
  vConfDir = Path("/etc/initramfs-tools/conf.d")
  try:
    if vConfDir.is_dir():
      for vEntry in sorted(vConfDir.iterdir()):
        if vEntry.is_file() and not vEntry.name.startswith("."):
          lConfFiles.append(vEntry)
  except OSError as vError:
    pWarnings.append({"path": str(vConfDir), "error": str(vError)})

  vConfiguredCompressor = None
  for vPath in lConfFiles:
    if not vPath.is_file():
      continue
    vText = fRead(vPath, pWarnings)
    pSnapshots[str(vPath)] = vText
    for vLine in vText.splitlines():
      vMatch = re.match(r"^\s*COMPRESS\s*=\s*['\"]?([A-Za-z0-9_-]+)['\"]?\s*(?:#.*)?$", vLine)
      if vMatch:
        vConfiguredCompressor = vMatch.group(1).lower()

  lModuleFiles = [Path("/etc/initramfs-tools/modules"), Path("/etc/modules")]
  for vDirPath in (Path("/etc/modules-load.d"), Path("/etc/modprobe.d")):
    try:
      if vDirPath.is_dir():
        for vEntry in sorted(vDirPath.iterdir()):
          if vEntry.is_file() and vEntry.suffix == ".conf":
            lModuleFiles.append(vEntry)
    except OSError as vError:
      pWarnings.append({"path": str(vDirPath), "error": str(vError)})

  sConfiguredModules = set()
  for vPath in lModuleFiles:
    if not vPath.is_file():
      continue
    vText = fRead(vPath, pWarnings)
    pSnapshots[str(vPath)] = vText
    if vPath.parent == Path("/etc/modprobe.d"):
      continue
    for vLine in vText.splitlines():
      vStripped = vLine.split("#", 1)[0].strip()
      if not vStripped:
        continue
      vToken = vStripped.split()[0]
      if re.fullmatch(r"[A-Za-z0-9_-]+", vToken):
        sConfiguredModules.add(fModuleName(vToken))

  vEffectiveCompressor = vConfiguredCompressor or ("zstd" if Path("/etc/initramfs-tools").is_dir() else None)
  return {
    "configured_compressor": vConfiguredCompressor,
    "effective_default_compressor": vEffectiveCompressor,
    "required_kconfig_symbol": dCompressorSymbols.get(vEffectiveCompressor),
    "configured_boot_modules": sorted(sConfiguredModules),
  }


def fCollectNetworkStack(pReportsDir, pModules, pWarnings):
  dSysctlPaths = {
    "ipv4_ip_forward": Path("/proc/sys/net/ipv4/ip_forward"),
    "ipv6_forwarding": Path("/proc/sys/net/ipv6/conf/all/forwarding"),
    "tcp_congestion_control": Path("/proc/sys/net/ipv4/tcp_congestion_control"),
    "tcp_available_congestion_control": Path("/proc/sys/net/ipv4/tcp_available_congestion_control"),
    "default_qdisc": Path("/proc/sys/net/core/default_qdisc"),
    "bpf_jit_enable": Path("/proc/sys/net/core/bpf_jit_enable"),
    "nf_conntrack_max": Path("/proc/sys/net/netfilter/nf_conntrack_max"),
  }
  dSysctls = {}
  for vKey, vPath in dSysctlPaths.items():
    if vPath.is_file():
      dSysctls[vKey] = fRead(vPath, pWarnings).strip()

  ldMdioDevices = []
  vMdioDir = Path("/sys/bus/mdio_bus/devices")
  try:
    if vMdioDir.is_dir():
      for vEntry in sorted(vMdioDir.iterdir()):
        try:
          vResolved = vEntry.resolve(strict=True)
        except OSError as vError:
          pWarnings.append({"path": str(vEntry), "error": str(vError)})
          continue
        vDriverLink = vResolved / "driver"
        vDriverName = None
        vModuleName = None
        try:
          if vDriverLink.is_symlink():
            vDriverName = vDriverLink.resolve(strict=True).name
          if (vDriverLink / "module").is_symlink():
            vModuleName = fModuleName((vDriverLink / "module").resolve(strict=True).name)
            pModules.setdefault(vModuleName, set()).add(f"mdio-bound:{vResolved}")
        except OSError as vError:
          pWarnings.append({"path": str(vDriverLink), "error": str(vError)})
        vPhyId = fRead(vResolved / "phy_id", pWarnings).strip() if (vResolved / "phy_id").is_file() else ""
        vPhyMode = (fRead(vResolved / "phy_interface", pWarnings).strip()
          if (vResolved / "phy_interface").is_file() else "")
        ldMdioDevices.append({
          "mdio_name": vEntry.name,
          "sysfs_path": str(vResolved),
          "phy_id": vPhyId,
          "phy_interface": vPhyMode,
          "driver": vDriverName,
          "module": vModuleName,
          "needs_phy_review": vDriverName is None or vDriverName == "Generic PHY",
        })
  except OSError as vError:
    pWarnings.append({"path": str(vMdioDir), "error": str(vError)})

  ldNetInterfaces = []
  vHasEthtool = shutil.which("ethtool") is not None
  vNetDir = Path("/sys/class/net")
  try:
    if vNetDir.is_dir():
      for vEntry in sorted(vNetDir.iterdir()):
        vIfaceName = vEntry.name
        vDevType = None
        if (vEntry / "uevent").is_file():
          for vLine in fRead(vEntry / "uevent", pWarnings).splitlines():
            if vLine.startswith("DEVTYPE="):
              vDevType = vLine.split("=", 1)[1].strip()
              break
        vPhyPath = None
        vPhyDriver = None
        try:
          if (vEntry / "phydev").is_symlink():
            vPhyResolved = (vEntry / "phydev").resolve(strict=True)
            vPhyPath = str(vPhyResolved)
            if (vPhyResolved / "driver").is_symlink():
              vPhyDriver = (vPhyResolved / "driver").resolve(strict=True).name
        except OSError as vError:
          pWarnings.append({"path": str(vEntry / "phydev"), "error": str(vError)})
        vSwitchId = ""
        if (vEntry / "phys_switch_id").is_file():
          try:
            vSwitchId = (vEntry / "phys_switch_id").read_text(encoding="utf-8", errors="replace").strip()
          except OSError:
            vSwitchId = ""
        dIfaceEntry = {
          "ifname": vIfaceName,
          "device_backed": (vEntry / "device").is_symlink(),
          "devtype": vDevType,
          "phydev_sysfs": vPhyPath,
          "phydev_driver": vPhyDriver,
          "dsa_or_switch_id": vSwitchId or None,
        }
        if vHasEthtool and dIfaceEntry["device_backed"]:
          dEthtool = fRun(["ethtool", "-i", vIfaceName])
          if dEthtool["status"] == "ok":
            dDriverInfo = {}
            for vLine in dEthtool["stdout"].splitlines():
              if ":" in vLine:
                vField, vVal = vLine.split(":", 1)
                dDriverInfo[vField.strip()] = vVal.strip()
            dIfaceEntry["ethtool_driver_info"] = dDriverInfo
        ldNetInterfaces.append(dIfaceEntry)
  except OSError as vError:
    pWarnings.append({"path": str(vNetDir), "error": str(vError)})

  dOptionalCommands = {
    "qdiscs": ["tc", "-json", "qdisc", "show"],
    "socket-summary": ["ss", "-s"],
    "nftables-tables": ["nft", "list", "tables"],
  }
  dOptionalProbes = {}
  for vName, lCommand in dOptionalCommands.items():
    dResult = fRun(lCommand)
    if dResult["stdout"]:
      (pReportsDir / f"{vName}.txt").write_text(dResult["stdout"], encoding="utf-8")
    dOptionalProbes[vName] = {vKey: vValue for vKey, vValue in dResult.items() if vKey != "stdout"}
    if dResult["stdout"]:
      dOptionalProbes[vName]["output_file"] = f"reports/{vName}.txt"

  return {
    "sysctls": dSysctls,
    "mdio_devices": ldMdioDevices,
    "interface_hardware": ldNetInterfaces,
    "optional_probes": dOptionalProbes,
  }


def fCollectModuleDetails(pRelease, pModules):
  dDetails = {}
  lPending = sorted(pModules)
  while lPending:
    vModule = lPending.pop()
    if vModule in dDetails:
      continue
    dInfo = fRun(["modinfo", "--set-version", pRelease, vModule])
    dDependencies = fRun(["modprobe", "--set-version", pRelease, "--show-depends",
      "--ignore-install", "--", vModule])
    dDetails[vModule] = {"modinfo": dInfo, "dependencies": dDependencies}
    for vLine in dDependencies["stdout"].splitlines():
      if not vLine.startswith("insmod "):
        continue
      aParts = vLine.split()
      if len(aParts) < 2:
        continue
      vName = re.sub(r"\.ko(?:\.(?:xz|gz|zst))?$", "", Path(aParts[1]).name)
      if not re.fullmatch(r"[A-Za-z0-9_-]+", vName):
        continue
      vName = fModuleName(vName)
      pModules.setdefault(vName, set()).add(f"dependency:{vModule}")
      if vName not in dDetails:
        lPending.append(vName)
  return dDetails


def fMain():
  if sys.version_info < (3, 13):
    raise RuntimeError("Python 3.13 or later is required.")
  if platform.system() != "Linux":
    raise RuntimeError("Collect inventory on the actual Linux target.")
  vParser = argparse.ArgumentParser(description=__doc__)
  vParser.add_argument("--output-dir", required=True, type=Path, help="A new local directory")
  vParser.add_argument("--extra-module", action="append", default=[], help="Known required module; repeatable")
  vParser.add_argument("--proxmox-evidence", default="",
    help="User confirmation or host-side evidence that the target is a Proxmox VE guest")
  vArgs = vParser.parse_args()
  for vModule in vArgs.extra_module:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", vModule):
      raise ValueError(f"Invalid module name: {vModule}")
  vOutput = vArgs.output_dir.resolve()
  vOutput.mkdir(parents=True, exist_ok=False)
  vReports = vOutput / "reports"
  vReports.mkdir()
  lWarnings = []
  vRelease = platform.release()
  dCommands = {
    "uname": ["uname", "-a"],
    "architecture": ["dpkg", "--print-architecture"],
    "cpu": ["lscpu", "--json"],
    "pci": ["lspci", "-Dnnk"],
    "usb": ["lsusb"],
    "usb-tree": ["lsusb", "-t"],
    "block": ["lsblk", "--json", "--paths", "--output", "NAME,KNAME,TYPE,FSTYPE,MOUNTPOINTS,PKNAME,UUID,PARTUUID"],
    "mounts": ["findmnt", "--json", "--output", "TARGET,SOURCE,FSTYPE,OPTIONS"],
    "swap": ["swapon", "--show", "--output", "NAME,TYPE,SIZE,USED,PRIO"],
    "interfaces": ["ip", "-details", "-json", "link", "show"],
    "routes-ipv4": ["ip", "-json", "route", "show", "table", "all"],
    "routes-ipv6": ["ip", "-6", "-json", "route", "show", "table", "all"],
    "routing-rules": ["ip", "-json", "rule", "show"],
    "dkms": ["dkms", "status"],
    "secure-boot": ["mokutil", "--sb-state"],
    "services-running": ["systemctl", "list-units", "--type=service", "--state=running", "--no-pager", "--no-legend"],
    "services-enabled": ["systemctl", "list-unit-files", "--state=enabled", "--no-pager", "--no-legend"],
    "packages": ["dpkg-query", "-W", "-f=${binary:Package}\t${Version}\t${db:Status-Abbrev}\n"],
    "hardware": ["lshw", "-json"],
    "rfkill": ["rfkill", "--json"],
    "audio": ["aplay", "-l"],
    "space": ["df", "-B1", str(vOutput)],
  }
  dReports = {}
  for vName, lCommand in dCommands.items():
    dResult = fRun(lCommand, pTimeout=90 if vName == "hardware" else 30)
    (vReports / f"{vName}.txt").write_text(dResult["stdout"], encoding="utf-8")
    dReports[vName] = {vKey: vValue for vKey, vValue in dResult.items() if vKey != "stdout"}
    dReports[vName]["output_file"] = f"reports/{vName}.txt"
  dReports["virtualization"] = fRun(["systemd-detect-virt"], pAllowedCodes=(0, 1))
  dReports["container"] = fRun(["systemd-detect-virt", "--container"], pAllowedCodes=(0, 1))
  dReports["chroot"] = fRun(["systemd-detect-virt", "--chroot"], pAllowedCodes=(0, 1))
  dTarget = fTargetEnvironment(dReports, vReports, vArgs.proxmox_evidence.strip(), lWarnings)
  dModules = {}
  vLoaded = fRead(Path("/proc/modules"), lWarnings)
  for vLine in vLoaded.splitlines():
    if vLine.split():
      dModules.setdefault(fModuleName(vLine.split()[0]), set()).add("loaded")
  for vModule in vArgs.extra_module:
    dModules.setdefault(fModuleName(vModule), set()).add("explicit-requirement")
  lDevices, dAliases = fCollectDevices(vRelease, dModules, lWarnings)
  dNetworkStack = fCollectNetworkStack(vReports, dModules, lWarnings)
  dModuleDetails = fCollectModuleDetails(vRelease, dModules)
  lFiles = [
    "/etc/os-release", "/etc/fstab", "/proc/cmdline", "/proc/filesystems", "/proc/swaps",
    "/proc/mdstat", "/proc/meminfo", "/proc/1/cgroup", "/proc/asound/cards",
    f"/lib/modules/{vRelease}/modules.builtin", f"/lib/modules/{vRelease}/modules.softdep",
  ]
  dSnapshots = {}
  for vName in lFiles:
    vPath = Path(vName)
    if vPath.exists():
      dSnapshots[vName] = fRead(vPath, lWarnings)
  dInitramfs = fCollectInitramfsInfo(dSnapshots, lWarnings)
  vConfigSource = None
  for vPath in (Path(f"/boot/config-{vRelease}"), Path("/proc/config.gz")):
    if not vPath.exists():
      continue
    try:
      vConfig = gzip.decompress(vPath.read_bytes()) if vPath.suffix == ".gz" else vPath.read_bytes()
      if b"CONFIG_" not in vConfig:
        raise ValueError("No Kconfig entries in candidate baseline.")
      (vOutput / "baseline.config").write_bytes(vConfig)
      vConfigSource = str(vPath)
      break
    except (OSError, ValueError, EOFError) as vError:
      lWarnings.append({"path": str(vPath), "error": str(vError)})
  if not vConfigSource:
    lWarnings.append({"error": "No readable running-kernel baseline config; obtain it before configuration."})
  if not lDevices:
    lWarnings.append({"error": "No sysfs devices collected; target visibility is incomplete."})
  lReview = [dDevice["sysfs_path"] for dDevice in lDevices if dDevice.get("needs_review")]
  dInventory = {
    "created_at_utc": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d@%H-%M-%S.%f")[:-3],
    "kernel_release": vRelease, "machine": platform.machine(), "effective_uid": os.geteuid(),
    "status": "partial" if (lWarnings or lReview
      or any(dResult["status"] != "ok" for dResult in dReports.values())
      or any(dData["modinfo"]["status"] != "ok" or dData["dependencies"]["status"] != "ok"
        for dData in dModuleDetails.values())) else "collected-needs-review",
    "baseline_source": vConfigSource, "efi_present": Path("/sys/firmware/efi").exists(),
    "target_environment": dTarget,
    "initramfs": dInitramfs,
    "network_stack": dNetworkStack,
    "commands": dReports, "files": dSnapshots, "devices": lDevices,
    "alias_resolution": dAliases, "module_details": dModuleDetails,
    "candidate_module_evidence": {vName: sorted(sReasons) for vName, sReasons in sorted(dModules.items())},
    "devices_requiring_review": lReview, "warnings": lWarnings,
    "limits": ["One snapshot cannot establish disconnected or disabled hardware.",
      "Current-kernel aliases do not prove new-kernel support.",
      "Built-in drivers, boot requirements and software still need explicit review."],
  }
  with (vOutput / "inventory.json").open("x", encoding="utf-8") as vFile:
    json.dump(dInventory, vFile, indent=2, ensure_ascii=False)
    vFile.write("\n")
  (vOutput / "loaded-modules.txt").write_text(vLoaded, encoding="utf-8")
  (vOutput / "candidate-modules.lsmod").write_text("Module Size Used by\n" +
    "".join(f"{vName} 0 0\n" for vName in sorted(dModules)), encoding="utf-8")
  print(json.dumps({"output_directory": str(vOutput), "status": dInventory["status"],
    "target_environment": dTarget, "devices": len(lDevices), "candidate_modules": len(dModules),
    "warnings": lWarnings}, indent=2))
  return 0


if __name__ == "__main__":
  try:
    sys.exit(fMain())
  except (OSError, ValueError, RuntimeError) as vError:
    print(f"Inventory failed: {vError}", file=sys.stderr)
    sys.exit(1)
