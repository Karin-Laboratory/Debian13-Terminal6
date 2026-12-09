# Debian 13 on SoftBank Air Terminal 6

Experimental, community-maintained project to run **Debian 13 (arm64)** on SoftBank Air Terminal 6, reusing publicly redistributable hardware-enablement work from the OpenWrt port.

## Goals

- Boot a minimal Debian 13 arm64 userspace using a device-specific Linux 6.18 LTS kernel.
- Use the existing signed P25 boot path and an ext4 root filesystem on P44, subject to validation.
- Preserve the stock slot B as a recovery path; leave P26 untouched where possible.
- Enable UART, Ethernet, SSH, NFS, and hardware diagnostics to accelerate OpenWrt development.
- Document reproducible builds, tests, known limitations, and recovery prerequisites.

## P25 foundation architecture / Codex guidance

**Architecture source of truth:** [P25 stable-foundation design charter (Japanese)](docs/architecture/P25-FOUNDATION-POLICY.ja.md). It defines the separation of P25 boot/kernel/initramfs and P44 Debian/modules, management and recovery requirements, ABI/Device Tree limits, reproducible upgrades and decision controls. **It is a policy, not evidence that any candidate has passed a physical boot test.**

**For Codex and other repository agents:** start with [AGENTS.md](AGENTS.md), then read the current design charter and the relevant PR/runbook before changing implementation. Architecture changes require an explicit owner-approved proposal; experiment outcomes are recorded separately.

**First-boot setup decision (2026-11-18; revised for Method B):** the owner selected OpenWrt-style **unauthenticated root SSH only on a physically isolated wired LAN** at `192.168.1.1`. The first SSH login occurs in **Debian already installed on P44**, *not* in a P25/initramfs installer. The user then sets a device-specific root password or SSH public key, after which unauthenticated access must be disabled. If P44 is empty or invalid, Debian and its unauthenticated setup SSH **must not start**; use UART and authenticated recovery instead. This is a **design decision, not an implemented or hardware-validated release**. See [first-boot SSH decision (Japanese)](docs/architecture/decisions/CUNIT-FIRSTBOOT-SSH-OPENWRT-STYLE-20261118.ja.md).

**Debian paired-release preparation (2026-11-18; Method B, manual/Codex):** publish a compatible pair of a signed P25 boot image and `P44-install.zip`. **No dedicated external or initramfs installer will be built.** Before booting Debian slot A, the owner-authorized Codex agent or a human, using standard Linux commands in stock B or a verified recovery environment, writes the signed P25 to the confirmed `boot_a` partition (e.g. `dd`) and extracts the verified Debian rootfs tar plus matching modules into mounted P44 ext4 while preserving Linux metadata. The ZIP is only a transport container, **not a raw P44 image**. Follow a documented, checked sequence including PARTNAME, backups, hashes, and readback; never overwrite occupied P44 or host keys without explicit approval. This is a **design and work-process decision, not hardware-validated installation**, and signed-image redistribution/boot conditions remain independently gated. See [charter v1.4 §8A](docs/architecture/P25-FOUNDATION-POLICY.ja.md) and [Method B ADR](docs/architecture/decisions/CUNIT-EXTERNAL-P44-INSTALL-METHOD-B-20261118.ja.md).

## Status

**Live hardware research on one development unit.** Debian 13 with kernel `6.18.63-debian-t6-proto2` runs from P44 on the C-unit; Ethernet/SSH and ESP32-C3 UART queries have been measured. **eMMC CQE/write I/O errors and rootfs integrity remain unresolved.** This is not a validated general installer or complete hardware-support claim. See the [2026-11-14 hardware report, limitations and mitigation candidates](docs/hardware/README.md). Writing P44 can destroy existing data; preserve recovery before any separate firmware or filesystem work.

## Publication policy

Only publish independently redistributable code and documentation. Do not commit signing secrets, device-specific credentials or calibration data, or proprietary firmware dumps.

## Stock UART / P43-P44 onboarding evidence

Before working on partitions or stock SSH, start with [the shared OpenWrt/Debian initial preparation guide](https://github.com/Karin-Laboratory/openwrt-terminal-6/blob/main/START-HERE.ja.md) and [its publication boundaries](https://github.com/Karin-Laboratory/openwrt-terminal-6/blob/main/docs/COMMON-INITIAL-PREPARATION-PUBLICATION.ja.md). The [Debian-facing index of shared UART / LK / Emergency Shell evidence](docs/COMMON-STOCK-UART-P43P44-ENTRY.ja.md) provides the related field guide. New: [2026-11-17 one-unit stock SSH + host-side offline P43 shrink/P44 creation report](https://github.com/Karin-Laboratory/openwrt-terminal-6/blob/main/docs/P43-P44-STOCK-SSH-OFFLINE-SHRINK-20261118.ja.md); third-party partition writes remain BLOCKED pending safe unmount validation. It distinguishes demonstrated observations from unverified generic installation steps; it is **not** a completed installer.

## Wi-Fi 7 / 320 MHz test-mode policy

The C-unit retains 160 MHz as the ordinary 6 GHz EHT capability ceiling. A separate, future **SSH-selected anechoic-chamber test mode** is proposed to make 320 MHz driver capability available **without enabling RF transmission until independent legal and test-facility gates have passed**. This mode and its SSH commands are **not implemented**. See [C-unit 320 MHz chamber-mode policy (Japanese)](docs/wifi/CUNIT-320MHZ-CHAMBER-MODE-POLICY-20261116.ja.md).

## Related work

### Phase 7A generic kernel reproducibility

The host-only Phase 7A recipe fixes the release suffix and compares two clean generic ARM64 builds. See the [Phase 7A reproducibility report](docs/kernel/CUNIT-KERNEL-PHASE7A-REPRODUCIBILITY-20261208.ja.md). This kernel and metadata-only DTB cannot boot Terminal 6.

### Phase 6 kernel development baseline

The host-only Phase 6 work pins a public Linux v6.18.63 ARM64 source archive, adds a fixed build recipe, compiles generic `Image`/modules, and smoke-boots the image under QEMU `virt`. The MT6990 DTS output is a metadata-only, non-bootable skeleton because rights-cleared authoritative SoC and board descriptions are not available in the upstream source. This baseline has no CCCI/ECCCI implementation and is not a Terminal 6 boot image. The current signed P25/source lineage remains unresolved, P44 was not changed, and no device operation was performed. See the [Phase 6 kernel baseline report](docs/kernel/CUNIT-KERNEL-PHASE6-BASELINE-20261208.ja.md) and [kernel source manifest](kernel/SOURCE-MANIFEST.tsv).

Phase 7B resumes in the correct repository and builds two host-only MT6990 DTS candidates against the pinned Linux v6.18.63 Kbuild using blob-pinned SoC bindings. This proves DTS syntax only: upstream v6.18.63 still lacks the MT6990 NETSYS/CCCI drivers, and donor DTSI rights/board applicability remain under review. No device image is authorized. See the [Phase 7B kernel candidate report](docs/modem/CUNIT-PHASE7B-MT6990-KERNEL-20261208.ja.md).

Phase 7C starts from the successful Phase 7A config, adds a reduced MT6990 host candidate profile, and inventories all 98 donor ECCCI files without importing their source. The donor's missing MT6873/platform dependencies and one Kconfig with unresolved per-file license provenance remain unresolved; no stubs or device actions were used. The host build produced an ARM64 Image, two candidate DTBs, Module.symvers, and 18 modules for the Ethernet/DSA/PCS, PCIe, cfg80211/mac80211, and MT76/MT7996 candidates. These compile results are separate from MT6990 compatible-table, provider, and hardware compatibility. See the [Phase 7C report](docs/modem/CUNIT-PHASE7C-MT6990-MINIMAL-KERNEL-20261209.ja.md) and [ECCCI metadata inventory](docs/modem/CUNIT-PHASE7C-ECCCI-98-FILE-INVENTORY.tsv).

Phase 7D located downstream MT6990 clock, pinctrl, SCPSYS, MSDC, NETSYS/SGMII, and PCIe implementation patches in the pinned public OpenWrt donor. Those patches contain SDK-derived behavior and their original rights/relicensing chain is not independently established, so none were imported or built. The [provider matrix](docs/modem/CUNIT-PHASE7D-PROVIDER-MATRIX.tsv) identifies missing v6.18.63 matches and keeps unresolved consumers disabled; generic MT7996/DSA object builds are not MT6990 integration. See the [Phase 7D integration report](docs/modem/CUNIT-PHASE7D-MT6990-PROVIDER-INTEGRATION-20261209.ja.md).

Phase 8C continues the private MT6990 build with an eMMC-enabled P44 DTB candidate and `MMC_BLOCK_MINORS=64`. Host QEMU virt mounted the saved P44 image read-only with journal replay disabled, switched root, and reached systemd's emergency target; the P44 image hash remained unchanged. This does not test MT6990 eMMC. Donor ECCCI utility code resolved and normally linked 28 prior undefined symbols, while the consumer still fails normal modpost on five CCMNI/register-dump dependencies. No P25, signature, device operation, or private payload was published. See the [Phase 8C eMMC/ECCCI report](docs/modem/CUNIT-PHASE8C-EMMC-ECCCI-20261209.ja.md).

Phase 8D revalidated the Phase 8C private Image, P44 DTB, modules and QEMU handoff receipt without repeating QEMU. Phase 8E recovered a historical C-unit LK→Linux/initramfs→P44→Debian boot and eMMC HS400 measurements for the old signed P25, plus an unsigned boot-v2 packer and AOSP DT-table tooling. Phase 8F built a separate private Image with a bounded readonly/no-journal P44 initramfs, integrated 21 matching modules into a sanitized P44 clone, verified signed-regdb key matching, and reached Debian systemd PID1 under readonly QEMU generic virt. Phase 8G confirmed a 32 MiB arithmetic payload estimate but did not manufacture an unsigned P25 because the Air6/LK boot profile, DTB prefix permission, and load-layout approval are missing. Signing is SIGN_BLOCKED; past protected signing receipts are exact-SHA-specific and do not authorize this candidate. MT6990 eMMC and Ethernet remain untested, and SGMII source rights/board behavior remain unresolved. See the [Phase 8G signing-readiness report](docs/modem/CUNIT-PHASE8G-BOOT-SIGNING-READINESS-20261209.ja.md), [Phase 8F integration report](docs/modem/CUNIT-PHASE8F-INITRAMFS-P44-INTEGRATION-20261209.ja.md), [Phase 8E report](docs/modem/CUNIT-PHASE8E-BOOT-RECOVERY-20261209.ja.md), and [Phase 8D acceptance baseline](docs/modem/CUNIT-PHASE8D-BOOT-ACCEPTANCE-20261209.ja.md).

The host-only C-unit modem workstream tracks Stage10 runtime evidence, externally pinned Ed25519 attestations, and a fail-closed RAM-root packer. Rights, trust-anchor, kernel image/source provenance, and CCCI API gates remain BLOCKED; no C-specific bundle or device trial is authorized. Host-isolated QEMU loader smokes were replayed with private assets, but exit 255 indicates absent CCCI endpoints rather than daemon success. The RG620T SDK crosswalk found distinct FSD/RPC binaries, relevant source, proprietary license notices, and candidate CCCI ioctl/lifecycle mismatches. Phase 5 independently re-extracted the signed P25 Image/DTB and matched their hashes, while confirming the available proto2 build proof describes a different unsigned payload; the exact signed Image/DTS source join remains unresolved. See the [C-unit evidence inventory](docs/modem/CUNIT-MODEM-EVIDENCE-INVENTORY-20261208.ja.md), [RG620T SDK crosswalk](docs/modem/CUNIT-MODEM-RG620T-SDK-CROSSWALK-20261208.ja.md), [Phase 5 signed P25 and CCCI report](docs/modem/CUNIT-MODEM-PHASE5-P25-CCCI-20261208.ja.md), and [minimum READY/QEMU record](docs/modem/CUNIT-MODEM-MIN-READY-QEMU-20261208.ja.md).

[OpenWrt port for Terminal 6](https://github.com/Karin-Laboratory/openwrt-terminal-6)
