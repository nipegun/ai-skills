---
name: linux-filesystem-replicator-local
description: Replicate a local Linux installation or directory onto another local mounted filesystem or directory with rsync, preserving Unix metadata and skipping runtime data when copying a system root. Use for local file-level Linux clones, backups, and restores; do not use for remote SSH systems (use linux-filesystem-replicator-remote instead).
---

# Linux Filesystem Replicator (Local)

## Identify the source and destination

- Use the mount directories for partitions. For a device name or a volume label, use `lsblk -f` and `findmnt` to match both endpoints to their devices and mount points. Verify expected mount points with `findmnt --mountpoint`. If a partition is unmounted, arrange an authorized mount before copying, preferably read-only for the source. For a new destination directory, verify the parent filesystem before creating it.
- Use a quiet source such as an offline root or a consistent snapshot when possible. For a live system, identify applications that can change files during the copy and arrange a consistent source before treating the result as a restore point.
- Use a destination that represents the Linux metadata needed by the source, such as ext4, XFS, or Btrfs with ACLs and xattrs. An empty destination gives a clean hard-link layout for a fresh replica. When updating an existing copy, check that its files are independent of the source. Use root privileges for a full Linux root or a tree with owners or privileged attributes the current user cannot reproduce.

## Replicate and verify

Run [scripts/replicate.py](scripts/replicate.py) with Python 3.13+, rsync 3.2+ with ACLs and xattrs, and `findmnt`. Set `REPLICATOR` to the absolute path of the script. Use `--linux-root` when copying a Linux system tree. Omit it for an ordinary directory.

```bash
"$REPLICATOR" --linux-root /mnt/source /mnt/destination
"$REPLICATOR" --linux-root --apply /mnt/source /mnt/destination
"$REPLICATOR" --linux-root --checksum /mnt/source /mnt/destination
```

1. Start with the itemized simulation. Review the resolved paths, mount identities, exclusions, and planned replacements. Repeat the same command with `--apply` once the source and destination match the authorized operation. Keep the mounts stable from preview through verification. Existing matching paths can be updated. Extra destination paths are retained by default. For an exact mirror, add `--delete` to the simulation and get approval for the displayed deletions before adding `--apply`.
2. For an existing destination where equal sizes and modification times could hide different contents, include `--checksum` in the simulation and copy. After the copy, run the simulation with `--checksum` and the same scope and deletion settings. Verify that rsync exits successfully and lists zero pending changes. Resolve errors or report remaining differences. An interrupted copy can be rerun with the same scope.

## Linux root scope

- `--linux-root` keeps `/dev`, `/proc`, `/sys`, `/run`, and `/tmp` directory entries when present and skips their contents. It also skips the contents of legacy `/var/run` and `/var/lock` directories, preserves those paths when they are symlinks, and excludes the root-level `/lost+found` directory. Check `/lost+found` separately if recovered files are part of the request.
- Nested mounts are outside each transfer, including bind mounts. Review skipped mounts for persistent data such as separate `/boot`, `/home`, or `/var` filesystems. Invoke the helper separately for each required pair of source and destination mount points. Ordinary unmounted directories at those paths are included. Check Btrfs subvolumes separately when rsync sees them as distinct filesystems.
- When booting the target is part of the request, account for the target partition layout, `/etc/fstab`, `/etc/crypttab` if used, and the bootloader and EFI partition as applicable. The rsync transfer operates at file level.

## Metadata

The helper uses rsync archive mode with numeric UID/GID, hard links, POSIX ACLs, xattrs, sparse files, and access times. It compares modification times with nanosecond precision on filesystems that support it. Rsync preserves non-directory access times at second precision. The helper uses `--open-noatime` for file reads. Accessing a writable live source can still update access times, especially on directories. Prefer an offline read-only source when its timestamps must stay intact. [Rsync manual](https://download.samba.org/pub/rsync/rsync.1.html), [Rsync file list implementation](https://github.com/RsyncProject/rsync/blob/master/flist.c)

Report the limits of the actual transfer. `--crtimes` is used only when the installed rsync advertises it and requires destination support for setting arbitrary creation times. Typical Linux builds lack this capability. `ctime` is maintained by the kernel as the last inode change time. If original `btime` is essential and unavailable, explain the limitation before copying. An inventory of observed birth times can preserve this information separately when requested. [Linux inode timestamps](https://man7.org/linux/man-pages/man7/inode.7.html), [Rsync creation times](https://download.samba.org/pub/rsync/rsync.1.html#opt--crtimes)
