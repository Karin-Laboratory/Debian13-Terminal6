# Phase 7C — MT6990最小カーネルとECCCI依存関係

## 作業開始状態

開始対象はbranch `codex/cunit-modem-debian13-20261208`、commit `76cdd6cda476271a57d06bd0e5eb6d243efd712a`、作業ツリーclean。Phase 7A artifact run-04/run-05は前工程のreceiptとhashを維持し、今回書き換えていない。

Phase 7Bの`/tmp/cunit-phase7b-dtb/full-build`は`defconfig`由来の途中objectを含み、Image/modules完成品ではなかった。config releaseは`6.18.63-cunit-mt6990-dev1`。Phase 7B途中objectを完成証拠に転用しない。Phase 7C run-02は非対象ARCH familyがコンパイル対象になることを発見し、手動停止exit 130。構成修正後のrun-03だけを完成buildとして記録する。

## Configとbuild

起点は成功済みPhase 7A run-04のresolved `kernel.config`。入力SHA-256 `68254b6a6ea64e606f7798254cb7bbc74f200b64d57667f5087234a88ae6bf8c`。そこへ専用 `kernel/cunit-mt6990-dev1.fragment` と新規 `kernel/cunit-mt6990-prune.fragment` をmergeして`olddefconfig`した。Phase 7A generic config fragment自体は変更していない。

不要なvendor Ethernet/WLAN families、DRM、media、sound、input/HID、Bluetoothを落とした。さらにPhase 7A configで有効になっていた94個の非MediaTek ARCH family選択をdisableし、SoC別Kconfig cascadeを減らした。`NET_VENDOR_MEDIATEK`と`WLAN_VENDOR_MEDIATEK`、MTK Ethernet/DSA/MT7530、MT76/MT7996、PCIe候補、USB host、KVM、ext4、MMC/eMMC block、8250 UART、cgroups、firmware loader、cfg80211 signed regdb設定を維持する。最初のresolve結果は`CONFIG=y` 2984 / `CONFIG=m` 788。ARCH family除外とmodule allowlist後の最終値は`CONFIG=y` 1671 / `CONFIG=m` 18。これはPhase 7A成功configを起点とした縮小候補であり、全機能・全依存に対する数学的な最小性は意味しない。

Resolved candidate config SHA-256 `36e66cdcb4c62a385d087a461eaceb47d2b63e29c7cfcd93d027af5e250b63f8`; kernelrelease `6.18.63-cunit-mt6990-dev1`。Phase 7A run-04の原本config SHA `68254b6a6ea64e606f7798254cb7bbc74f200b64d57667f5087234a88ae6bf8c`と最終configの差分はprivate `config-diff-from-phase7a.txt` に保存した。要求した`CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y`と`CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y`はolddefconfig後も有効。CFG80211自体はmodule `m`。

DTS入力はPhase 7Bの保守candidateとEthernet試験candidateのまま。両方ともKbuild/DTC対象で、Ethernet版のみMT7531/MAC1/SGMII1 topologyをopt-inにしている。これらのDTSに対応するMT6990 clock/SCPSYS/pinctrl/NETSYS/PCIe providersが選定kernel内に揃ったとは確認していない。upstream v6.18.63の`mtk_eth_soc.c` compatible tableはmt2701/mt7621/22/23/29/mt7981/86/88とrt5350、`mtk-sd.c`はmt2701/2712/6779/6795/7620/22/7986/88/8135/8173/8183/8196/8516で、いずれもMT6990を含まない。`pcie-mediatek-gen3.c`はairoha en7581およびMediaTek mt8192/8196をmatchしMT6990を含まない。generic MediaTek Ethernet/MT7531/MT76/MT7996 sourceのcompile成功は、MT6990-compatible table・MT6990 SGMII analog PHY・PCIe host match・eMMC controller matchの同義ではない。

| 必要領域 | upstream候補/状態 | MT6990接続判定 |
|---|---|---|
| GICv3 / ARM64 / KVM | generic ARM64 source | compile可。対象機bootは未確認 |
| eMMC / ext4 | MMC core、ext4有効。MTK MSDC MT6990 matchはupstreamで未確認 | BLOCKED — donor 823 patchの由来/権利とcontroller DTS要確認 |
| UART | 8250 console保持 | provider/clock/pinはcandidate DTSから未確定 |
| clocks / reset / pinctrl / power domain | SoC DTSI bindingは外部blob由来。MT6990 provider implementationsはupstreamに不足 | BLOCKED — donor patch rights/API review必要 |
| Ethernet MAC / MT7531 / SGMII1 | generic mtk_eth, DSA/MT7530 object候補 | PARTIAL — NETSYS MAC/FE DMA compatibleとSGMII provider不足。vendor patchは未導入 |
| PCIe / MT7996 | generic PCIe Gen3/MT76/MT7996候補 | PARTIAL — MT6990 host setup、board reset、firmware/EEPROM経路不足 |
| CCCI/CCIF/DPMAIF/CCMNI | upstream v6.18.63にはなし。donor ECCCI tree候補あり | BLOCKED — rights/provenance、外部依存、board resources/API未結合 |

EthernetのNETSYS/SGMII1問題とStage10 MED DMA/DPMAIF data pathは別課題とする。MT6990 MD READYがDPMAIFを必要とする証拠は得ていない。既存C号機のcarrier待ち/SGMII初期化順序はregression checklistに保持し、実機で再確認していない。

## ECCCI source/license inventory

Donor `13179415360/openwrt-mt6990-lg6851f`をcommit `a40df9a5afb46716dea799acea69f17480df4d82`に固定し、ECCCI directory tree `b46f7ca23fadf9343e8de60cc226e0855e1db33a`の98 filesを個別記録した。per-file Git blob SHA-1、raw SHA-256、first-touch commit、SPDX、copyright、inline GPL text、include dependencies、platform markersは[98-file inventory](CUNIT-PHASE7C-ECCCI-98-FILE-INVENTORY.tsv)にある。inventoryはsource metadataのみで、vendor source code自体はこのrepositoryへコピーしていない。

- 89 files: file header declares `GPL-2.0`, normally with MediaTek copyright. This records each file's declared license, not independent proof that the donor committer had authority to relicence it.
- 8 files lack SPDX, but contain MediaTek copyright and explicit GPLv2 licensing text: root/fsm/hif/platform/port/udc Makefiles and `platform/ap_md_reg_dump_v1.c/.h`.
- 1 file, `Kconfig`, has no file-level SPDX/license/copyright notice. Repository `COPYING` says contributions are GPL-2.0-only but also says other licenses may apply. The whole 98-file introduction is in donor commit `91bc40f5fed1d393b35255c1bad351ce9766d0d3` (author `13179415360`); the commit does not preserve per-file upstream history or rights-holder approval. Kconfig remains UNKNOWN pending maintainer/source-origin evidence.
- Upper-level license evidence: donor `COPYING` SHA-256 `d7bcdf97912effaa40a12a4f7a7ac4038e247e405679ab4e5f0aa0e5dc3789ef`; `LICENSES/GPL-2.0` SHA-256 `4a4d5c03ac503d809243f9d8de5517601e345990a85b6a59666c3f1caca02474`. The repo-level notice applies to contributions but also explicitly allows other licenses; it does not supply the missing Kconfig author/rights-holder chain.
- 98/98 first-touch at that commit. Code snippets include LG6851F-specific branches; 14 files contain LG6851F/Stage5 markers, 6 mention MT6873 in Makefiles/platform code, and only two contain MT6990 string markers. These counts are static textual markers, not compatibility proof.
- `platform/ccci_config.h` sets MD generation 6297, platform string 6297/AP MT6880 and `MT6297`, while DATA_PLANE_TYPE=3 selects DPMAIF gen98-v2 and CTRL_PLANE_GEN98. Thus the donor's MT6990 label is mixed with other platform defaults and needs hardware/API review.
- `port/port_rpc.c` contains a FiberHome LG6851F `qraw` read for DRDI. This per-unit path is a concrete reason not to import the file unchanged; no C-unit NV/EEPROM access was performed.

License disposition: GPL declarations are individually recorded as declared-open-source candidates; none of these files was added to the public source tree or kernel build. Eight files have explicit GPL boilerplate without SPDX. Kconfig is unresolved. No donor component is currently classified as fully rights-cleared for C-unit redistribution/integration; no file was classified “unusable” solely for lack of SPDX.

## ECCCI dependency closure and candidate boundaries

Donor Kconfig defines `MTK_ECCCI_DRIVER` depending on `MTK_CCCI_DEVICES` and selecting `MTK_NET_CCMNI`; it separately gates CCIF, CLDMA and DPMAIF/data-plane mode. The donor MT6990 config enables `MTK_CCCI_DEVICES`, `MTK_ECCCI_DRIVER`, `MTK_ECCCI_CCIF`, `MTK_ECCCI_DATA_PLANE_TYPE=3`, `MTK_NET_CCMNI`, `MTK_MD1_SUPPORT=12`, and the donor MT6990 platform label. This is evidence of donor maintainer intent, not a C-unit kernel/image join.

Makefile and include closure reaches sibling `ccci_util/`, `ccmni/`, `include/mt-plat/mtk_ccci_common.h`, `mt-plat/hw_watchpoint.h`, `scp/mt6873`, `base/power/mt6873`, `emi_bwl/mt6873`, `pmic`, clkbuf, MediaTek SCPSYS/clock/EMI/secure services, reserved-memory and platform-specific DT resources. ECCCI itself is separated into generic core/FSM/port, platform code, CCIF HIF and DPMAIF HIF. `MTK_ECCCI_DATA_PLANE_TYPE=3` makes DPMAIF and CTRL_PLANE_GEN98 active; exact MD READY critical path versus post-READY CCMNI data path is not proven by config alone.

固定donor commitの6.18 files treeでは`ccci_util`(20 files)、`ccmni`(4)、`include/mt-plat`(2)はある一方、Makefile参照先`base/power/mt6873`、`base/power/include`、`base/power/clkbuf_v1`、`scp/mt6873`、`emi_bwl/mt6873`、`pmic`、`conn_md/include`は見つからない。include chain中の`mtk_ccci_common.h`と`mrdump.h`は存在するが、`mt-plat/hw_watchpoint.h`、`mt-plat/aee.h`、`mt-plat/mtk_lpae.h`、`scp.h`はこのfiles treeにない。これはdriver codeがコンパイル可能な依存closureとして配布されていないことを示す。別のvendor source archive/patchで補う場合も、そのファイルごとに由来・権利・MT6990適合性の確認が要る。

No Kconfig/Makefile was copied into upstream Linux and no ECCCI object was compiled. The rights-unknown Kconfig, missing SoC providers, unresolved external API/resource set, and LG6851F code paths prevent a valid dependency-complete build. Do not replace missing dependencies with stubs. Next technical gate is file-level origin/authorization plus an MT6990 device/resource comparison for `mtk_ccci_common`, modem state machine, CCIF IRQs, DPMAIF DMA, reserved memory and clocks, followed by a non-device build in an isolated source tree.

## Runtime safety, tests, and remaining gates

No C号機 connection, file transfer, flash, P25/P44 change, reboot, CCCI runtime operation, SIM/NV operation or RF transmission occurred. No signing, P25 container, initramfs or device bundle was produced. P44, signed P25 and recovery path are unchanged.

The Phase 7B test set is retained. The MT6990 suite now has 9 tests, including architecture pruning and metadata-only inventory. Combined results: unittest 45 PASS, hardware-tools 3 PASS, kernel-reproducibility 9 PASS (57 checks total). `git diff --check` and Python syntax compilation passed.

QEMU generic machine results, compile-only MT6990 object results, kernel Image production, and physical MT6990 boot are distinct gates. No Phase 7C completion claim transfers to C hardware.


## Phase 7C host build outcome

run-03 completed with exit code 0 on `agent-101-vm` using Debian GCC 14.2.0-19, GNU Make 4.4.1, `ARCH=arm64`, and `-j2`. The source was kernel.org Linux v6.18.63 archive SHA-256 `81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`; no second full build was performed. A separate config replay from the Phase 7A run-04 `.config` using the tracked profile, prune fragment and module allowlist reproduced the final `.config` byte-for-byte with SHA-256 `68c72f5a85c1a4b56a2a2086484d5b846a11f9b44e77d699d813d8b277bacfa8`.

- ARM64 Image: SHA-256 `00da8c7b12bc078375fa6a113e55497f36fed20b22ecc5575ba2459fe2affd09`, 20,634,112 bytes; `file` recognizes a little-endian ARM64 4K-page boot Image.
- Conservative DTB: SHA-256 `2b4326952de279e54373adc89073de9eaa543aa0781b494c3d114e93b99e40ba`, 8,593 bytes; explicit DTC build passed.
- Ethernet-test DTB: SHA-256 `f01766047f4872c93b31c6b594ae6a4b705fe7bb04f5a8d3fdd45e9fe0fd379b`, 9,085 bytes; explicit DTC build passed.
- `Module.symvers` was generated (11,441 lines; SHA-256 `0906afe3584158fa430df603a2f3640baa1f2b5eff6145297894546504e2e2d5`) and module modpost/link passed. `System.map` SHA-256 is `95ed101663f685ecaa00fe605ee5c26101743fdf6f129a484f30003435a6b31c`.
- All 18 generated `.ko` modules have vermagic `6.18.63-cunit-mt6990-dev1 SMP preempt mod_unload aarch64`; their manifest hash checks pass.
- Build log, explicit DTC log, `.config`, Phase 7A config diff, Image, both DTBs, `vmlinux`, `System.map`, `Module.symvers`, modules, and receipts are stored privately under `/home/masataka/private/cunit-phase7c-20261209/artifacts-run-03`. `SHA256SUMS` validation passed. Source file hashes and build command/environment are in `source-files.sha256` and `BUILD-RECEIPT.txt`.

Ethernet/DSA/PCS, PCIe, cfg80211/mac80211, MT76/MT7996 objects and modules all compiled. That proves upstream v6.18.63 source compiles under this config; it does not establish MT6990 compatible-table support, board provider completeness, hardware behavior, or compatibility with C-unit hardware. The upstream MT6990 driver-match gaps listed above remain. Module vermagic and `Module.symvers` agree on the distinct release.

The MT6990 DTSI and clock/power binding files used for DTC originated from the pinned donor candidate and their rights are not independently cleared. No donor Ethernet/Wi-Fi/kernel driver patch or ECCCI code was imported. Build artifacts are host-only, remain private, and are not signed boot/P25 or deployable bundle artifacts. No C-unit or other device operation occurred.

## Phase 7C判定

| 工程 | 判定 | 根拠 |
|---|---|---|
| MT6990 config resolve | PASS | run-03 `.config`, `y=1671/m=18`, signed-regdb/ext4/MMC/UART/KVM gates verified |
| conservative / Ethernet-test DTB | PASS (DTCのみ) | both explicit DTC targets exit 0; runtime/bootability untested |
| ARM64 Image | PASS (host build) | `Image` linked and architecture identified; no board boot |
| modules / Module.symvers | PASS (compile/link) | 18 modules, modpost success, matching vermagic |
| Ethernet driver build | PASS (compile only) | mtk_eth, mt7530, PCS Lynxi; MT6990 compatible/provider support BLOCKED |
| Wi-Fi / PCIe driver build | PASS (compile only) | cfg80211/mac80211/MT76/MT7996/PCIe; MT6990 integration and signed firmware/calibration path BLOCKED |
| ECCCI inventory | PARTIAL | all 98 metadata rows; 89 SPDX, 8 inline GPL, 1 Kconfig unknown |
| ECCCI rights/dependency/object build | BLOCKED | rights chain unresolved, dependencies missing; no source imported or stubs used |
| CCCI / MD READY compatibility | BLOCKED | no integrated MT6990 kernel implementation or exact C-unit Image join |
| config replay | PASS | Phase 7A config + tracked fragments/allowlist recreated final config byte-for-byte; second full kernel build NOT_TESTED |
| C号機実機 | NOT_TESTED | no connection, transfer, write, reboot, or modem action |

Image and DTB hashes are private receipt evidence only; proprietary/uncleared source inputs and the non-bootable status prevent publication as ready-to-use artifacts. No boot signing, P25, initramfs, bundle, or device signing was done.
