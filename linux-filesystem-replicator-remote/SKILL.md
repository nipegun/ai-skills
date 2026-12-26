---
name: linux-filesystem-replicator-remote
description: Discover mounted partitions on a remote Linux system over SSH and replicate each partition with rsync into per-partition local directories (such as ClonedLinux/PartRoot, ClonedLinux/PartEFI, ClonedLinux/PartHome, and ClonedLinux/PartVar), preserving Unix metadata and skipping runtime data. Use for remote SSH Linux clones, backups, and migration staging; do not use for local-only copies without SSH (use linux-filesystem-replicator-local instead).
---

# Linux Filesystem Replicator (Remote)

## Connect and inspect the endpoints

- Confirm authorized SSH access to the remote Linux host (`root@host`, or an SSH account with passwordless sudo via `--remote-sudo`). Reading every system file, device node, and `security.*`/`trusted.*` xattr on the remote host requires remote `root` privileges, and writing preserved numeric ownership and privileged attributes into the local replica requires running `--apply` locally as `root`.
- Verify the local parent filesystem before creating the destination base directory (for example `./ClonedLinux` or `/mnt/backups/ClonedLinux`) using `df -h` and `findmnt`. The local destination filesystem must be writable, have free capacity for all selected remote partitions, and support full POSIX ownership, permissions, symlinks, hard links, ACLs, and xattrs (such as `ext4`, `XFS`, `Btrfs`, or `ZFS`, never `vfat` or `exfat`).
- Prefer a quiet remote source (maintenance mode, stopped database/VM services, or mounted read-only snapshots) when producing a restore-grade clone. On a live remote Linux system, identify active writers before treating the result as a consistent point-in-time backup.

## Automatic partition mapping rules

Run [scripts/replicate.py](scripts/replicate.py) locally with Python 3.9+, `rsync` (3.2+ recommended, 3.1+ compatible), OpenSSH `ssh`, and local `findmnt`. When connecting over SSH, the helper inspects the remote kernel mount table (`findmnt` / `/proc/self/mountinfo`), block attributes (`lsblk`), and `/etc/fstab` in a single read-only probe, then maps each persistent mounted partition to its own folder inside the destination base directory:

- `/` -> `<Destination>/PartRoot/`
- `/boot/efi` or `/efi` -> `<Destination>/PartEFI/`
- `/boot` -> `<Destination>/PartBoot/`
- `/home` -> `<Destination>/PartHome/`
- `/var` -> `<Destination>/PartVar/`
- Any additional persistent partition is named `Part<PascalCaseMountPath>` (for example `/opt` -> `<Destination>/PartOpt/`, `/srv` -> `<Destination>/PartSrv/`, `/var/log` -> `<Destination>/PartVarLog/`, `/usr/local` -> `<Destination>/PartUsrLocal/`).

Mount boundaries and exclusions are derived automatically from the remote mount topology:

- Kernel, virtual, and runtime mounts (`proc`, `sysfs`, `devtmpfs`, `devpts`, `tmpfs`, `cgroup2`, `efivarfs`, `autofs`, `overlay`, etc.), network shares (`nfs`, `cifs`, `sshfs`, etc.), read-only loop/Snap images (`squashfs`, `iso9660`), Btrfs `.snapshots` repositories, and same-filesystem bind mounts are automatically filtered out instead of creating redundant `Part*` folders.
- Nested mounts inside any cloned partition (for example `/boot/efi` beneath `/boot`, or `/boot`, `/home`, and `/var` beneath `/`) are excluded from the parent transfer while keeping their empty mountpoint directories (`PartRoot/boot/`, `PartRoot/home/`, `PartRoot/var/`, `PartBoot/efi/`).
- Runtime directory contents (`/dev`, `/proc`, `/sys`, `/run`, `/tmp`, `/var/run`, `/var/lock`) and top-level `lost+found` directories are excluded relative to whichever partition owns them (so a separate `/var` partition in `PartVar/` skips `/run/**` and `/lock/**` while keeping `/var/run` and `/var/lock` symlinks or empty directories).
- Discovery cross-checks remote `/etc/fstab` and warns when a persistent entry (such as a `noauto` or idle `x-systemd.automount` `/boot/efi` or `/boot` partition) is currently unmounted on the remote host. Arrange or wake that remote mount before cloning if it belongs in the replica.

## Discover, preview, replicate, and verify

Set `REPLICATOR` to the absolute path of [scripts/replicate.py](scripts/replicate.py).

```bash
"$REPLICATOR" --discover-only root@remote-host ./ClonedLinux
"$REPLICATOR" root@remote-host ./ClonedLinux
sudo "$REPLICATOR" --apply root@remote-host ./ClonedLinux
sudo "$REPLICATOR" --checksum root@remote-host ./ClonedLinux
```

Common SSH and scope options:

- Custom SSH transport: `-p <port>`, `-i /path/to/id_ed25519`, `-o ProxyJump=bastion`, and `--remote-sudo` (when direct `root@` SSH login is disabled). Note that running `sudo "$REPLICATOR" --apply ...` switches to local `root`, so pass `-i` (and `-o UserKnownHostsFile=...` if needed) explicitly when the SSH key belongs to an unprivileged local user.
- Partition filtering: `--skip-mount /mnt/external` to omit an unwanted mounted drive, `--only-mount / --only-mount /boot/efi` to restrict replication to specific partitions, or `--include-mount /mnt/nas` to force-include a non-virtual mount skipped by default.

Follow this four-step procedure:

1. **Discover**: Run `--discover-only` first. Review the remote OS identity, effective UID, discovered persistent partitions, planned `<Destination>/Part*/` folders, skipped bind/network/snapshot mounts, and any unmounted `/etc/fstab` warnings. Refine `--skip-mount`, `--only-mount`, or `--include-mount` until the partition plan matches the user's intent.
2. **Simulate**: Run without `--discover-only` or `--apply` to execute a full `--dry-run` across every selected partition without creating directories or writing local files. If updating an existing `<Destination>/Part*/` replica as an exact mirror, add `--delete` to the simulation and obtain explicit user approval for displayed deletions before adding `--apply`.
3. **Replicate**: Run with `--apply` under local `root` privileges. The helper creates `<Destination>/` and every `<Destination>/Part*/` folder, writes `<Destination>/partitions-manifest.json` (recording mount points, devices, filesystem types, UUIDs/PARTUUIDs, mount options, exclusions, and remote `/etc/fstab` outside the `Part*` trees; omit with `--no-manifest`), and transfers each partition over SSH. An interrupted transfer can be rerun with the same arguments.
4. **Verify**: Run a post-copy simulation with `--checksum` (and the same scope and `--delete` flags, without `--apply`). Confirm that `rsync` exits with `0` and lists zero pending item changes for every `Part*` folder. If a live remote system produced vanished-file warnings (`exit 24`) or modified active files during the transfer, rerun `--apply` or report the remaining live differences.

## Metadata and restoration limits

- The helper negotiates capabilities across both the local and remote `rsync` binaries. It always enables archive mode, numeric UID/GID (`--numeric-ids`), per-partition hard links (`--hard-links`), sparse files (`--sparse`), `--super`, `--one-file-system`, and `--protect-args`. POSIX ACLs (`--acls`) and extended attributes (`--xattrs`) are enabled whenever supported by both endpoints (and required on `--apply` unless `--allow-reduced-metadata` is explicitly passed).
- When both endpoints run `rsync` 3.2+, the helper enables `--atimes`, `--open-noatime`, and nanosecond mtime comparisons (`--modify-window=-1`); when a remote host runs `rsync` 3.1.x, it falls back automatically and logs the capability note. `--crtimes` (`btime`) is enabled only when advertised by both endpoints. Kernel `ctime` always reflects local creation/update time.
- EFI System Partitions (`vfat` mounted at `/boot/efi` or `/efi`) are stored inside `<Destination>/PartEFI/` on the local Linux filesystem without losing their directory hierarchy or timestamps. When restoring a bootable machine from `<Destination>/Part*/`, consult `<Destination>/partitions-manifest.json` to recreate partition types, filesystem formats, UUIDs/labels, `/etc/fstab`, `/etc/crypttab`, and EFI/bootloader entries.
