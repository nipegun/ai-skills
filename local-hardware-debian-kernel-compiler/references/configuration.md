# Configuration reduction

## Baseline and migration

Use the target's known-working `/boot/config-$(uname -r)` or `/proc/config.gz`; the inventory helper copies it when readable. If unavailable, obtain the config from that exact Debian kernel package or extract IKCONFIG from its image. Do not silently replace an unknown baseline with `defconfig` and claim equivalent support.

Check the new release's `Documentation/process/changes.rst` against the installed toolchain. Build natively for the target architecture by default. `uname -m`, Debian's architecture and Kbuild `ARCH` use different names (for example x86_64/amd64/x86); do not pass one as another. Cross-compilation requires the actual target inventory, config and explicit toolchain setup.

Use a pristine verified source directory and a separate, fresh output directory. Define absolute `vSource`, `vBuild`, `vInventory`, `vRun` and `vSkill` paths for the current run, and keep `O="$vBuild"` consistent on every make call. Copy the baseline, run `listnewconfig` before migration, preserve its output, then `olddefconfig`. Save the resulting config as `baseline-migrated.config`. Review new, renamed and removed symbols; defaults alone do not establish compatibility.

Example commands once those paths exist:

```bash
cp "$vInventory/baseline.config" "$vBuild/.config"
make -C "$vSource" O="$vBuild" listnewconfig > "$vRun/new-symbols.txt"
make -C "$vSource" O="$vBuild" olddefconfig </dev/null
cp "$vBuild/.config" "$vRun/baseline-migrated.config"
```

## Preemption mode

Apply the user's selected mode after migrating the baseline. Review the chosen release's `kernel/Kconfig.preempt` or equivalent preemption definitions and the target architecture's Kconfig. Compare the effective config after `olddefconfig`.

- **Normal (`normal`).** Keep the working non-RT preemption model where the new source supports it. Disable `PREEMPT_RT` when exposed. When migrating an RT baseline, select a supported normal model from the new source's preemption choices. Verify that the effective config has no `CONFIG_PREEMPT_RT=y`. Add an `"allowed": ["n"]` requirement when the symbol is present and explicitly disabled. The symbol can be absent in releases or configurations where it is unavailable.
- **Real-time (`real-time`).** Require `CONFIG_PREEMPT_RT=y`. The source may require `EXPERT` and architecture support through `ARCH_SUPPORTS_RT`. Satisfy the selected release's dependencies and review any resulting config changes. Retain high-resolution timers where supported by the target. If the architecture or release cannot provide the requested mode, record the precise blocker and keep the RT build incomplete.

For a source that exposes `PREEMPT_RT` with `EXPERT` and architecture support, an example is shown below. Resolve any additional dependencies from that release before applying it.

```bash
"$vSource/scripts/config" --file "$vBuild/.config" -e EXPERT -e PREEMPT_RT
make -C "$vSource" O="$vBuild" olddefconfig </dev/null
grep -Fx 'CONFIG_PREEMPT_RT=y' "$vBuild/.config"
```

For real-time builds, add `CONFIG_PREEMPT_RT` to `requirements.json` with `"allowed": ["y"]` and the user's selected mode as the reason. Resolve a failed check before compiling. Verify the mode again in the final audit and in the packaged config. [Linux real-time preemption](https://docs.kernel.org/core-api/real-time/) · [Architecture support for PREEMPT_RT](https://docs.kernel.org/next/core-api/real-time/architecture-porting.html)

### Router and firewall workloads

Use the target's traffic path and the user's priorities to select features in either preemption mode. PREEMPT_RT changes interrupt handling and scheduling to improve predictability. Peak packet throughput and forwarding latency depend on the load, hardware, drivers and ruleset. [Behavior of PREEMPT_RT](https://docs.kernel.org/core-api/real-time/differences.html)

- Map physical or VirtIO NICs, MDIO buses, PHYs and SFP cages (`PHYLIB`, `MDIO_BUS`, `MDIO_DEVICE`, `FIXED_PHY`, `SWPHY`, `PHYLINK`, `SFP`, `I2C` and concrete vendor `*_PHY` or `NET_DSA_TAG_*` symbols) and their queues to the actual routing, firewall and shaping configuration. Unplugged SFP cages and lazy-loaded netfilter/tc/tunnel subsystems do not appear in `lsmod` during an idle snapshot; capture them from rulesets, `sysctl`, service configs and planned workloads before pruning:
  - **Core routing and diagnostics:** `IP_ADVANCED_ROUTER`, `IP_MULTIPLE_TABLES`, `IP_ROUTE_MULTIPATH`, `IPV6_MULTIPLE_TABLES`, `IPV6_SUBTREES`, `IPV6_MROUTE`, `SYN_COOKIES`, plus socket diagnostic modules (`INET_DIAG`, `INET_TCP_DIAG`, `INET_UDP_DIAG`, `INET_RAW_DIAG`, `PACKET_DIAG`, `UNIX_DIAG`) required by `iproute2`/`ss`.
  - **Netfilter and `nftables`:** `NF_CONNTRACK*` (including marks, zones, events, timeouts, labels and only required ALGs), `NF_NAT*`, `NF_TABLES`, `NF_TABLES_INET`, `NF_TABLES_IPV4`, `NF_TABLES_IPV6`, `NF_TABLES_NETDEV` and lazy-loaded expressions used by the ruleset (`NFT_CT`, `NFT_FIB*`, `NFT_MASQ`, `NFT_REDIR`, `NFT_NAT`, `NFT_FLOW_OFFLOAD`, `NF_FLOW_TABLE*`, `NFT_LIMIT`, `NFT_QUOTA`, `NFT_CONNLIMIT`, `NFT_REJECT*`, `NFT_HASH`, `NFT_NUMGEN`, `NFT_LOG`, `NFT_SYNPROXY`, `NFT_TPROXY`, `NFT_OSF`, `NFT_SOCKET`, `NFT_XFRM`, `NFT_TUNNEL`, `NFT_DUP_NETDEV`, `NFT_FWD_NETDEV`). Remove legacy `IP_NF_IPTABLES`, `IP6_NF_IPTABLES`, `NETFILTER_XTABLES`, `BRIDGE_NF_EBTABLES` and `NFT_COMPAT` **only** after verifying no service, container runtime or administrator workflow invokes `iptables-legacy` or `iptables-nft`.
  - **Bridging, VLANs, tunnels and VPNs:** `BRIDGE`, `BRIDGE_VLAN_FILTERING`, `VLAN_8021Q`, `BONDING`, `VETH`, `MACVLAN`, `IPVLAN`, `TUN`/`TAP`, `VXLAN`, `GENEVE`, `PPP`/`PPPOE`, `WIREGUARD`, upstream OpenVPN Data Channel Offload (`CONFIG_OVPN` in Linux 6.16+), and IPsec/XFRM (`XFRM_USER`, `XFRM_INTERFACE`, `INET_ESP`, `INET6_ESP`, `INET_ESP_OFFLOAD`, `INET6_ESP_OFFLOAD`) together with hardware-accelerated crypto (`CRYPTO_AES_NI_INTEL`, `CRYPTO_CHACHA20_X86_64`, `CRYPTO_POLY1305_X86_64`, `CRYPTO_CURVE25519_X86` on x86_64) as applicable to the target.
  - **Traffic control, TCP and stack scaling:** `NET_SCHED`, required qdiscs/classifiers/actions (`NET_SCH_FQ_CODEL`, `NET_SCH_CAKE`, `NET_SCH_FQ`, `NET_SCH_HTB`, `NET_SCH_HFSC`, `NET_SCH_INGRESS`, `NET_CLS_FLOWER`, `NET_CLS_U32`, `NET_CLS_BPF`, `NET_ACT_MIRRED`, `NET_ACT_CONNMARK`, `NET_ACT_VLAN`), active congestion control (`TCP_CONG_BBR`, `TCP_CONG_CUBIC`), non-modular scaling features (`NET_RX_BUSY_POLL`, `BQL`, `XPS`, `RPS`, `RFS_ACCEL`, `NET_FLOW_LIMIT`, `PAGE_POOL`, `GRO_CELLS`, `FAILOVER`) and XDP/eBPF (`BPF_SYSCALL`, `BPF_JIT`, `NET_INGRESS`, `NET_EGRESS`, `NET_REDIRECT`) when used.
  - **Low-latency `normal` mode tuning:** when packet throughput favors `normal` preemption over `PREEMPT_RT`, evaluate `PREEMPT` or `PREEMPT_DYNAMIC`, `HZ_1000` (`CONFIG_HZ_1000=y`), `HIGH_RES_TIMERS` and `IRQ_FORCED_THREADING` (plus `NO_HZ_FULL` / `RCU_NOCB_CPU` only when CPU isolation is planned).
- Review multiqueue support, RSS, IRQ and queue affinity, coalescing and offloads with the actual NIC driver and workload. Use read-only evidence from `ethtool` when available and `/proc/interrupts`. Consider host scheduling and virtual NIC queues for a VM. Base any tuning proposal on observed bottlenecks or latency goals. Keep runtime tuning separate from package generation. [Network stack scaling](https://docs.kernel.org/networking/scaling.html) · [NAPI](https://docs.kernel.org/networking/napi.html)
- When authorized to measure the target, use representative forwarded traffic with the actual firewall rules, packet sizes, flow count and offered loads. Report tail latency such as p99 and p99.9, jitter, drops, packets per second, throughput and CPU usage. For a normal-versus-RT comparison, keep the target, ruleset and traffic comparable. A tool such as `rtla timerlat` measures scheduler wake-up latency. Use a packet-level measurement for forwarding latency. Record the conditions and measurements behind any performance claim. [Timer latency measurement](https://docs.kernel.org/tools/rtla/rtla-timerlat.html)

## WireGuard

WireGuard is in-tree since Linux 5.6, so its inclusion never affects candidate selection; it only has to survive the reduction. This matters because an idle snapshot rarely shows it: `localmodconfig` keeps a module only when it appears in `required-modules.lsmod` or is bound/aliased to a device, and the second pruning pass removes unused VPN facilities. A `wg-quick` setup that is down during the inventory therefore disappears unless the answer to the question in [SKILL.md](../SKILL.md) retains it.

Collect read-only evidence before asking: the `wireguard` module in `lsmod`, `wg*` interfaces (`ip link`), routes and rules that point at them, `/etc/wireguard/*.conf`, enabled `wg-quick@*.service` units, NetworkManager WireGuard connections, container/VM network definitions and firewall rules that match `wg*`. Distinguish active use from an installed but unused package.

### Include WireGuard

Apply the answer after the pruning passes and before the final audit, so that a later pruning does not revert it:

```bash
"$vSource/scripts/config" --file "$vBuild/.config" --module WIREGUARD
make -C "$vSource" O="$vBuild" olddefconfig </dev/null
grep -E '^CONFIG_WIREGUARD=|^CONFIG_(NET_UDP_TUNNEL|CRYPTO_LIB_CURVE25519|CRYPTO_LIB_CHACHA20POLY1305|CRYPTO_LIB_BLAKE2S)=' "$vBuild/.config"
```

- Confirm the parent gates (`NET`, `INET`) are enabled; otherwise `olddefconfig` silently drops the choice.
- Inspect the release's own `drivers/net/wireguard/Kconfig`. The crypto, ChaCha/Poly1305, Blake2s, Curve25519 and `NET_UDP_TUNNEL` helpers are `select`ed, and their exact set changes between releases. Let `olddefconfig` resolve them and never hand-disable a selected helper while WireGuard is retained.
- Prefer `m`. Use `y` only when the boot path needs WireGuard before the initramfs is available, such as a network that reaches the root filesystem through a `wg*` interface or `wg` brought up from the initramfs; record that boot path in `coverage.tsv` and the initramfs must then carry the module and any required dependencies.
- Leave `WIREGUARD_DEBUG` disabled unless the user asks for diagnostics; it adds runtime checks without adding reachability.
- Add `CONFIG_WIREGUARD` to `requirements.json` with `"allowed": ["m"]` (or `["y"]` when built-in) and a reason quoting the evidence or the user's decision.
- In the staged packages, verify `kernel/drivers/net/wireguard/wireguard.ko*` (or the symbol in `modules.builtin`), its `modules.dep` dependencies, and a `modinfo -k <release> wireguard` result against the staged module tree.

### Exclude WireGuard

Only after an explicit negative answer with no documented active use. After the pruning passes:

```bash
"$vSource/scripts/config" --file "$vBuild/.config" --disable WIREGUARD
make -C "$vSource" O="$vBuild" olddefconfig </dev/null
grep -Fx 'CONFIG_WIREGUARD=n' "$vBuild/.config" || grep -Fx '# CONFIG_WIREGUARD is not set' "$vBuild/.config"
```

Add `"allowed": ["n"]` to `requirements.json` and record the user's decision as the reason. Crypto helpers that only WireGuard needed may then be pruned as well, which is legitimate; do not remove a helper that another retained feature uses. If the inventory shows a `wg*` interface, an enabled `wg-quick` unit or an unattributable route, report the conflict and ask for confirmation before applying the exclusion: the skill must not silently remove a function that the target is using.

### User space and delivery

The kernel feature does not provide `wg` or `wg-quick`; they come from the separate `wireguard-tools` Debian package, and `wireguard-dkms` is only a fallback for kernels older than 5.6. Report the decision, the retained or removed symbol, the module/package evidence and any `wireguard-tools` version requirement. Never present the kernel package as providing the tools, and never claim tunnel operation from a build check alone.

## Module pruning

`candidate-modules.lsmod` contains the union of loaded modules, modules bound to devices, alias matches, dependency closure and explicit `--extra-module` entries. These are candidates, not a whitelist ready for blind use. Reconcile the file with previous snapshots, boot modules, software needs, blacklists and new-source driver mappings. Write the reviewed result as `required-modules.lsmod` with the `Module Size Used by` header and one `module_name 0 0` row per retained module.

Run:

```bash
make -C "$vSource" O="$vBuild" LSMOD="$vRun/required-modules.lsmod" localmodconfig
make -C "$vSource" O="$vBuild" olddefconfig </dev/null
cp "$vBuild/.config" "$vRun/after-localmodconfig.config"
```

Read warnings about unmapped modules. Do not feed `yes` to configuration to hide unresolved choices. If the target requires input, capture and resolve each choice using the coverage ledger, then rerun the operation. Do not use `LMC_KEEP=drivers:fs` or preserve entire USB/network/storage trees as the finished result. A narrow temporary `LMC_KEEP` can help investigate a mapping issue, but must be reviewed and reduced before completion.

`localmodconfig` chiefly trims modules; it does not fully remove unwanted built-ins or identify firmware/user-space dependencies. It cannot enable a previously disabled driver merely because its name appears in the keep list. A module name is not reliably a Kconfig symbol. Inspect the new Makefile/Kbuild and Kconfig definitions, including parent gates, composite objects and `select`/`imply` relationships.

## Aggressive second pass

Review the entire remaining `y`/`m` feature set by subsystem. Assign retained options to hardware evidence, boot requirements, active software, security, or a named dependency. Remove unrelated vendor platforms, drivers for absent devices, unused filesystems, obsolete protocols, unused emulation/virtualization, instrumentation and development facilities when their absence is established. A loaded generic distro module without a required use can also be removed after review.

Do not adopt a blanket allnoconfig/tinyconfig baseline: required `depends on` parents are not enabled automatically just because a leaf was requested. Do not replace every `m` with `y`; doing so can increase the image and alter probing order, firmware timing and unloading behavior. Keep built-ins required before the initramfs is accessible, and use modules for other supported drivers when practical. All module-based boot dependencies must be present in the generated initramfs.

Use the release's `scripts/config --file "$vBuild/.config"` for explicit edits, followed by `make -C "$vSource" O="$vBuild" olddefconfig </dev/null` (closing standard input ensures an unexpected unresolved prompt fails fast rather than hanging). `scripts/config` only rewrites text lines and ignores Kconfig dependencies, so account for three common Kbuild pitfalls:

- **Boolean parent/umbrella gates:** enabling a modular or built-in driver while its boolean umbrella symbol is `n` causes `olddefconfig` to silently drop the child. Check parent gates such as `CONFIG_NET_VENDOR_*`, `CONFIG_SND_PCI`, `CONFIG_MEDIA_SUPPORT` + `CONFIG_MEDIA_USB_SUPPORT`, `CONFIG_VIRTUALIZATION` and `CONFIG_HYPERV` whenever retaining or re-enabling a child driver.
- **Mutually exclusive `choice` blocks:** `--set-val` or `--set-str` alone (for example on `CONFIG_HZ`, `CONFIG_DEFAULT_TCP_CONG` or `CONFIG_DEFAULT_NET_SCH`) is reverted by `olddefconfig` unless the chosen boolean `choice` entry is enabled **and** the previously active peer choice is disabled (for example `-e HZ_1000 -d HZ_250`, `-e DEFAULT_BBR -d DEFAULT_CUBIC`, `-e NET_SCH_DEFAULT -e DEFAULT_FQ_CODEL`, or `-e KERNEL_ZSTD -d KERNEL_GZIP -d KERNEL_XZ`).
- **Boolean sub-options under modular drivers:** several `=m` drivers have `bool` feature gates that fail if passed `--module` or get lost during pruning. Notable cases include `CONFIG_VIRTIO_PCI_LEGACY=y` under `VIRTIO_PCI` (needed on Proxmox/QEMU `i440fx` and transitional VirtIO devices alongside `VIRTIO_BLK`, `VIRTIO_SCSI`/`SCSI_VIRTIO`, `VIRTIO_NET`, `VIRTIO_CONSOLE`, `VIRTIO_BALLOON` and `HW_RANDOM_VIRTIO`), and `CONFIG_DRM_AMDGPU_SI=y`, `CONFIG_DRM_AMDGPU_CIK=y`, `CONFIG_DRM_AMDGPU_USERPTR=y` under `DRM_AMDGPU` when those GPU generations or userptr paths apply.

Examples of optional removal targets, **only after checking actual requirements**, include debug info, KUnit, GCOV, KCOV, fault injection, unused tracing, test drivers and unused filesystems. Do not treat every `DEBUG_*` symbol as removable or disable `EXPERT`-hidden core functions indiscriminately.

Special cases:

- Debug info/BTF: when BPF CO-RE, observability tools and external modules do **not** need BTF or DWARF metadata, select `CONFIG_DEBUG_INFO_NONE=y` and disable `DEBUG_INFO`, `DEBUG_INFO_BTF`, `DEBUG_INFO_BTF_MODULES`, `DEBUG_INFO_DWARF4`, `DEBUG_INFO_DWARF5` and `GDB_SCRIPTS` to cut build time, RAM and disk footprint drastically. Inspect BPF/CO-RE uses before disabling BTF, and compare the effective config after `olddefconfig`.
- CPU: retain the target vendor and required instruction baseline, SMP/topology, microcode path, power/thermal management (`CPU_FREQ`, `X86_INTEL_PSTATE` / `X86_AMD_PSTATE` as applicable) and mitigations. Do not inject `-march=native`, force LTO or choose an unsupported CPU subtype as a generic optimization. NUMA, IOMMU, PCIe services (`PCIEPORTBUS`, `PCIEAER`, `PCIE_PME`) and RAS can be needed on the actual platform.
- Firmware boot, graphics and audio: retain EFI/ACPI (`EFIVAR_FS`, `EFI_STUB`, `EFI_PARTITION`) or Device Tree and the target bootloader's image requirements, early console/framebuffer (`DRM_SIMPLEDRM`, `FB_EFI`, `FRAMEBUFFER_CONSOLE`) and input (`HID_GENERIC`, `USB_HID`, `KEYBOARD_ATKBD` as applicable) for recovery, `I2C`/`I2C_SMBUS` for display EDID/DDC, `DRM_XE` vs `DRM_I915` according to the actual Intel GPU generation, `SND_INTEL_DSP_CONFIG` (plus SOF/`SND_SOC` where used) alongside `SND_HDA_INTEL` on modern Intel audio controllers, RTC, TPM (`TCG_TPM`, `TCG_CRB`, `TCG_TIS`) and hardware/jitter RNG (`CRYPTO_DRBG_HMAC`, `CRYPTO_JITTERENTROPY` for `systemd-random-seed`). Preserve Secure Boot/lockdown policy where in use.
- Debian user space and initramfs: preserve executable loaders, ELF/script support, futexes, `FHANDLE` (mandatory for `systemd`), `INOTIFY_USER`, `FANOTIFY`, `EPOLL`, `EVENTFD`, `SIGNALFD`, `TIMERFD`, `POSIX_MQUEUE`, UNIX sockets, `PROC_FS`, `SYSFS`, `TMPFS` (`TMPFS_POSIX_ACL`, `TMPFS_XATTR`), `DEVTMPFS`, `UNIX98_PTYS`, `SECCOMP`/`SECCOMP_FILTER`, `DMIID`, `PSI`, `KEYS` and required cgroups/namespaces (`CGROUPS`, `MEMCG`, `BLK_CGROUP`, `CGROUP_SCHED`, `CGROUP_PIDS`, `CGROUP_FREEZER`, `CPUSETS`, `CGROUP_DEVICE`, `CGROUP_BPF`, `NAMESPACES`, `UTS_NS`, `IPC_NS`, `USER_NS`, `PID_NS`, `NET_NS`). Match `BLK_DEV_INITRD` with the target's actual initramfs compression symbol from `inventory.json` (`CONFIG_RD_ZSTD=y` by default on modern Debian, plus any `RD_GZIP`/`RD_XZ`/`RD_LZ4` needed by microcode/initramfs archives). Derive exact symbols from the release and installed init system, and include these user-space invariants in `requirements.json`. Retain 32-bit compatibility if applications use it, including existing Wine/Steam or multilib needs.
- Networking: real networking needs protocols as well as NIC drivers. Account for IPv4/IPv6, nftables/netfilter, NetworkManager, Wi-Fi authentication crypto, VPN/TUN, bridge, VLAN, routing and virtual interfaces actually used. Do not infer their absence from a quiet snapshot.
- Storage: preserve filesystem features used on disk, ACL/xattr/security labels, partition parsers and mount options. Trace LUKS/dm-crypt/LVM/RAID/multipath and crypto dependencies to the physical controller. FUSE, overlay, loop, squashfs, NFS and removable-media filesystems depend on real workflows, not just current mounts.
- Power: sleeping sensors, Bluetooth, radios, USB functions and GPU power states are still current hardware. Retain suspend/resume/hibernation only as applicable, including swap/resume support and firmware-loader timing.
- Security: preserve CPU mitigations, relevant LSMs (for example AppArmor), cryptography, keyrings and module-signing controls. Missing Debian certificate paths should be replaced by the correct local trust arrangement; never disable required trust checks merely to make compilation succeed.

For each coherent reduction, preserve the preceding config, run `olddefconfig`, audit required values and inspect the diff. Restore the smallest needed dependency closure if a required value falls back to `n`. Do not re-enable broad subsystems without evidence. Newly selected hidden helpers are legitimate requirements; record their parent driver/feature rather than trying to force them off.

## Requirements file

Write `requirements.json` from the target's coverage ledger. It is a JSON object keyed by the actual new-release symbols. Each value has `allowed` (a nonempty list of exact textual config values) and `reason` (specific evidence). Example **fragment**, not a complete boot profile:

```json
{
  "CONFIG_BLK_DEV_INITRD": {
    "allowed": ["y"],
    "reason": "Target boots through an initramfs with the root-storage modules."
  },
  "CONFIG_EXT4_FS": {
    "allowed": ["y", "m"],
    "reason": "Root filesystem is ext4; when modular it must be in the initramfs."
  }
}
```

Use only values valid for this target; the sample is inappropriate for a root filesystem other than ext4. Require `y` when early availability cannot rely on initramfs. For string values, include the config's literal quotes, for example `"allowed": ["\"-localhw-example\""]`. Requirements can also enforce a reviewed exclusion with `"allowed": ["n"]`. A missing symbol is a failure even when `n` is allowed: investigate renames/removal and adjust the ledger rather than silently ignoring a misspelled option.

Run with a new report filename for each revision:

```bash
python3 "$vSkill/scripts/audit_config.py" --config "$vBuild/.config" \
  --baseline "$vRun/baseline-migrated.config" --requirements "$vRun/requirements.json" \
  --output "$vRun/config-audit-final.json"
"$vSource/scripts/diffconfig" "$vRun/baseline-migrated.config" "$vBuild/.config" > "$vRun/config.diff"
```

Exit code 2 means declared requirements are unmet; exit code 1 means the audit could not run. Success proves only the explicit value constraints, not dependency-independent bootability or completeness of the input requirements. Compare retained/removed symbol counts and package/installed sizes when available; symbol counts alone do not measure bytes or performance.

## Primary references

- [Kconfig configuration targets](https://docs.kernel.org/kbuild/kconfig.html): migration, mini-config and dependency constraints.
- [Kconfig language](https://docs.kernel.org/kbuild/kconfig-language.html): types, defaults, selections and dependency semantics.
- [Kernel build overview](https://docs.kernel.org/admin-guide/README.html): output directories and configuration workflow.
- [Upstream localmodconfig implementation](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/scripts/kconfig/streamline_config.pl): inspect the **downloaded release's** copy for exact behavior.
