# C号機 Phase 8C：eMMC/P44起動経路とECCCI依存closure

更新日：2026-12-09 14:05 JST  
対象branch：`codex/cunit-modem-debian13-20261208`  
開始commit：`a710d479f80366181f5e6f80945366fc833ac430`

## Executive summary

- Phase 8Bのprivate MT6990 kernel source/buildを継承し、`6.18.63-cunit-mt6990-exp3-base`をARM64 host buildした。初回buildと`CONFIG_MMC_BLOCK_MINORS=64`を反映した差分buildはいずれもImage/modulesまでexit 0。
- 保存済みsigned P25のSHA-256と、抽出したboard FDTのSHA-256を再確認した。FDTから再構成したP44向けDTBでMMC nodeを有効化し、DTCと対象MMC schemaの直接検証に成功した。これは新しいDTS候補であり元DTSの回収ではない。
- P44は専用initramfsでQEMU virt上に読み取り専用`ro,noload` mountし、root handoff後にsystemd PID1が`emergency.target`へ到達した。P44 imageの前後SHAは同じ。これはgeneric virt/virtio試験であり、MT6990 eMMC上の起動を証明しない。
- ECCCI utilityの実sourceをstubなしでcompileし、通常modpostでutility moduleを生成した。33 unresolvedのうち28はこのmoduleが定義・exportし、通常module linkまで確認できた。CCMNI 3件もobject compileしたが通常modpostはkernel未export API 2件で失敗。register-dump 2件のsourceはMT6980用固定register mapで、MT6990への流用根拠がないため除外した。ECCCI全体のnormal modpostは残5件でBLOCKED。
- C専用bundle、P25、boot signatureは作成していない。実機操作は行っていない。

## 1. 基本カーネル製造

### Source・toolchain

- Kernel source：Linux 6.18.63、Phase 8B source receipt記載のcommit `1cdda838e8475edf89b73ff0cc952005dd0b1fa7`、source archive SHA-256 `81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`。
- MT6990 donor：`13179415360/openwrt-mt6990-lg6851f` commit `a40df9a5afb46716dea799acea69f17480df4d82`。
- Toolchain：`aarch64-linux-gnu-gcc 14.2.0`, GNU Make 4.4.1、ARM64、`-j2`。Build hostは2 CPU、RAM 15 GiB、build開始時available 12 GiB。
- Kernel release：`6.18.63-cunit-mt6990-exp3-base`。ECCCIは無効。
- Build command：`make O=<private exp3-base> ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j2 Image modules`。
- Config差分はPhase 8Bから`LOCALVERSION=-cunit-mt6990-exp3-base`と`CONFIG_MMC_BLOCK_MINORS=64`。後者はP44を含むpartition番号に必要。Phase 8B値32では高番partitionを表現できない。

### Private artifacts

Binary、modules、source、logs、receiptはすべて`/home/masataka/private/cunit-phase8c-20261209/`以下に保存。公開repoには追加していない。

| Artifact | SHA-256 | 判定 |
|---|---|---|
| Image | `ed9d8cf21ca463d799964ffa683b0b0ee120c5458a903a164017949e4ef2876f` | ARM64 Image形式、build/link PASS |
| `vmlinux` | `8e2af7c215d984bb920b23f10bf29c421a435a197d3a78c6eb360f8ad68ddccf` | final link PASS |
| `System.map` | `6e5c4e545f17453c21de10b6d9879505b3f6eba9ec67c386104a99be86f81b98` | 生成 PASS |
| `Module.symvers` | `9d04164379cc06e0b0841c4022ccb59f34ba2fadea829f93b9d91194597c5df7` | normal modpost PASS |
| kernel config | `40e1ae1c4cde0af1c7cf03fa0229f9acdfbc87ae856ab06ab9e3c34f5483babc` | minors=64、ECCCI off |
| conservative DTB | `1aded1ea9f68f16337cbc7d9570ed3402f838bd47d5376a95b5dca405ced9a8a` | DTC PASS |
| Ethernet test DTB | `a1b255b2030623164b6d881f838c0d419971c36b68cbb740c2b1782d8a9386d5` | DTC PASS |
| P44 candidate DTB | `bf246913d1d8031c8a3df3f71a655d43e6566818fd314e6c167635586e329b84` | DTC・MMC schema PASS |
| Diagnostic initramfs | `d7ec551660652d46e359b73d27ec182d856820330f84080e67565ea2581380a1` | QEMU readonly mount PASS、handoff未実装 |
| Handoff test initramfs | `da4d52e88e742394c324611675ef2f2a80e28cd15b927874f3759c1df6aebd81` | QEMUでP44 switch-rootとsystemd emergency.target PASS |

Image/modules build logs：`logs/exp3-base-build.log` SHA `6740275dce77d58a6c9f154ab29bca4f6cb58acff97e5595a0c1c79d632e1836`、minors=64差分build log SHA `466273dc5c14f830d9ad7afaa10108749d03b145d449efc1e36632ed31bb0dff`。52 filesの`artifacts/exp3-base/SHA256SUMS` SHA `f7f06855192317b629ed00d37683d0b9514febf46fabf2e02d92ec28b330f853`はprivate保存。

18 modulesをinstallし、全18 moduleのvermagicが`6.18.63-cunit-mt6990-exp3-base SMP preempt mod_unload aarch64`と一致。`modules.dep`を生成した。Ethernet/DSA/PCS、PCIe、MT76/MT7996、cfg80211/mac80211 modulesが含まれる。これはcompile/link検証であり、実機のEthernet/Wi-Fi動作確認ではない。signed regulatory.db必須設定2項目は`y`を維持。

## 2. eMMC・DTB crosswalk

### Evidence

- 保存済みC号機signed P25：`/home/masataka/private/cunit-wifi-pair-test-20261120/assets/DEBIAN13-CUNIT-420FF1B8-SIGNED-UNTESTED-p25.img`、SHA-256 `74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e`。
- FDT offset `9302080`、size `148753`で抽出したDTB SHA-256 `a6bef90e18c0a16934e6c4196fea60408a1fed08b6ef9b62c7fbe5d7c5632d91`。同hashの保存済みDTBも確認。
- P25 FDTのMMC0 `0x11230000` はsource/hclk/axi/ahbの4 clock、power domain 6、8-bit、100 MHz、DDR/HS200/HS400、DS delay `0x12814`を保持。`supports-cqe`なし。専用regulator phandleはFDTにない。

### Source/provider match

- Linux 6.18.63 `drivers/mmc/host/mtk-sd.c` は必須`source`/`hclk`とoptional bulk clock群を取得する。候補ではdriver側nameに合わせ`axi_cg`/`ahb_cg`を使った。
- `include/dt-bindings/clock/mt6990-clk.h`のID 24/25/27/26と`drivers/clk/mediatek/clk-mt6990-peri.c`のMSDC gate providerを照合した。
- SoC DTSIの`pericfg_ao` provider、`scpsys` domain 6、`mediatek,mt6990-mmc` driver matchを確認。MT6990 pinctrl provider/driverと`CONFIG_PINCTRL_MT69XX=y`も確認。driverはoptional supplyを受け付けるが、実railと電圧はFDTから確定しない。
- `mt6990-air-terminal-6-p44-candidate.dts`はP25 FDTを比較資料として再構成したcandidateで、元DTSではない。CQEは有効化propertyを追加せずdisabledのまま。0x11240000の別controllerはdisabledのまま。
- `dtc` compileはcandidate成功。全MediaTek `dtbs_check`は走査中に別boardの既存schema違反（MT6795 MMC pinctrl、MT8173 property等）を出したため中断（exit 130）。処理済みschemaに対しcandidate MMC DTBへ直接`dt-validate -l .../mmc/mtk-sd.yaml`を実行し、違反なしexit 0。
- Resource overlapの包括的な検査は未実施。実機probe、voltage switching、DMA、interrupt、clock/reset順序はNOT_TESTED。

判定：4-clock/providerとpinctrl参照はsource-level PASS。rail/regulatorの実体、実機probe、安定性はPARTIAL/BLOCKED。CQE omissionはcandidate設定上PASSだが、write安定性を保証しない。

## 3. P44 rootfs診断

`receipts/p44-readonly-diag-init.c`とbuilderでprivate diagnostic initramfsを作成。static AArch64 PID1は`/dev/mmcblk0p44`またはQEMU専用`/dev/vda`だけを受け入れ、ext4を`MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC`, `noload`でmountする。`/sbin/init`の存在を確認するが実行しない。別の`p44-readonly-handoff-init.c` candidateは、systemdを実行できるよう`noexec`を外し、rootを`ro,noload,nosuid,nodev`のままmountし、`/dev`・`/proc`・`/sys`を移動、`/run`はRAM tmpfsとした後、root切替する。

2026-12-09 QEMU virt試験：saved P44 raw imageを`readonly=on` virtio blockとして接続、`-nodefaults`、host network/device passthroughなし、timeout 90 s。最初の試行はhost QEMUの`efi-virtio.rom`不足でexit 1。diagnostic retryではP44 ext4 readonly mountと`/sbin/init`確認後、PID1停止によるtimeout exit 124。続くhandoff candidateは最初の`pivot_root`でEINVAL、次の試行は`noexec`によりinit exec失敗となった。`noexec`を除いた最終candidateでは`P44_SWITCH_ROOT_PASS`、systemd 257.13 PID1起動、`emergency.target`到達を確認し、root account lockedのemergency shell待ちでtimeout exit 124。最終log SHA-256 `894951aff15221545ac6da9465a490c8ab06ea215cb104a41467946a0460d0f7`、size 18140 bytes。diagnostic retry log SHA-256 `3dab4b97cb7a40e3346077cb54cd08fbf71ba6350ff37052de8232dfe52a1e72`、size 16085 bytes。P44 imageは各試験で`readonly=on`、root mountは`ro,noload`。観測したSHA before/afterは同じ`9c49552566dc882529142b37deadac2dd2603c8d032933f18a7c917808404bfe`。

QEMU generic virt/virtioでのP44 readonly mount、handoff、systemd emergency target到達はPASS。これはMT6990 eMMC probe、`/dev/mmcblk0p44`での実機root選択、Air6 DTSの実機適合性を証明しない。Handoff initramfsはprivate QEMU試験candidateで、P25への組込み・容量/boot-container受入れをしていない。従ってP25候補製造条件は満たさず、P25は作成していない。詳細なexp3-base受入れと署名判定は[Phase 8D report](CUNIT-PHASE8D-BOOT-ACCEPTANCE-20261209.ja.md)を参照。

## 4. ECCCI 33 symbols

Donor commit `a40df9a5afb46716dea799acea69f17480df4d82`のGPL表示付きsourceをprivate source copyだけで検証。weak/dummy `ccci_util_dummy.c`および`ccci_vendor_compat_stubs.c`は使わない。source inventory（33 names）の原本はprivate `receipts/ccci-symbol-inventory.tsv` SHA-256 `c191fa0bc99c5c41a6450a34f63e676cc985ccc117bcd152df1f9813780f884d`。

### 実施したcompile/link

- `ccci_util_lib.o`（9 utility/security/log + 18 metadata/reserved-memory + event/time function）はstub除外Kbuildでcompile。`ccci_util_lib.ko`まで通常modpost/link成功し、donor Module.symversにexportが生成された。object SHA `ddadf33b9c66d07563739e6637578ee3ca3982fc16a60457f4ac70c3879b6d95`、module SHA `e13c56279cfc71a84fb08977bf084b36f9d0fdc3d51c79a8a4f8266d93f53dd7`。ここでconsumer側の28/33を提供する。
- `ccmni.o` compile成功、SHA `569449d44af8627872275f577fefb3fc405fe9c356511681d9159edf1d60d7f8`。3 exportの定義は存在する。一方、moduleとしてのnormal modpostは`netif_receive_skb_list_internal`と`eth_header_ops`が未exportのためexit 2。CCMNIはbuilt-in配置なら解ける可能性があるが、正式Kconfig/Kbuild closureと最終vmlinux linkは今回未成立。
- `ap_md_reg_dump_v1.o`はcompileでき、2 symbol定義を含む。しかしsourceは自らのgenerated mapを`20220930_MT6980_MDReg_remap.xlsx`由来と記載し、固定register addressを使用する。MT6990適合の根拠がないため採用しない。
- ECCCI normal module buildは`-DCONFIG_MTK_ECCCI_DATA_PLANE_TYPE=3`でcore/CCIF/DPMAIF composite compile/linkまで到達。Module.symversでutilityの28は解消。normal modpostは以下の5件でexit 2：`md_io_remap_internal_dump_register`, `md_dump_register_6980`, `ccmni_ops`, `get_eth_pdu_info`, `ccmni_clr_flush_timer`。warn-onlyは使用していない。
- 最初のECCCI build attemptはDATA_PLANE_TYPE defineなしで`dpmaif_rx_start`の`h_bid` compile error（exit 2）。Phase8Bの正しいdefineで再実行し、compile closureまでは改善した。

従って定義・object compileは33/33、utility normal module linkは28 symbol分、ECCCI consumer normal modpost/final Image integrationはBLOCKED（残5）。register dumpのMT6980固有性とCCMNI built-in dependencyを解決せずにMT6990対応とは扱わない。

Kconfig/Kbuildを公開/完成形に統合していない。ECCCI、FSM、CCIF、DPMAIF、CCMNIはexp3-baseの`vmlinux`/`System.map`へ入っていない。`DATA_PLANE_TYPE=3` object compileはAPI・hardware動作の証明ではない。suspend/resume no-op、reserved-memory/LK metadata semanticsも引き続き未検証。

## 5. 判定

| 項目 | 判定 | 根拠 |
|---|---|---|
| eMMC 4-clock source/provider | PASS | clock ID/provider/driver lookup照合、candidate DTS |
| pinctrl / regulator / rail | PARTIAL | pinctrl providerあり。実rail/電圧未確定 |
| CQE無効構成 | PASS（candidate） | `supports-cqe`なし。実安定性はNOT_TESTED |
| MSDC driver統合 | PASS（build） | kernel built-in source、host build |
| eMMC有効Air6 DTB | PARTIAL | DTC・対象MMC schema PASS、元DTSではなく実機probe未確認 |
| P44 root-device条件 | PARTIAL | minors=64、QEMU `/dev/vda`判定。実MMC順序未確認 |
| P44 initramfs / readonly mount / handoff | PASS（QEMU generic virt） | ext4 ro,noload、systemd PID1 emergency.target到達、P44 hash不変。MT6990 eMMC未検証 |
| exp3-base Image/modules | PASS（host build） | Image、normal modpost、18 vermagic一致 |
| unsigned P25候補 | BLOCKED / NOT_CREATED | MT6990 eMMC/root-device未確認、P25 container/容量受入れ未実施 |
| ECCCI 33 symbol definitions | 33/33 compile | utility 28、CCMNI 3、MT6980 dump candidate 2 |
| ECCCI consumer link | BLOCKED | normal modpost残5 |
| ECCCI formal Kconfig/Kbuild/final Image | BLOCKED | closure未成立、base configで無効 |
| Ethernet/Wi-Fi compile/link | PASS（host） | 8B機能を継承した18 modules中の対象moduleをbuild |
| regdb signed settings | PASS（config） | signed-regdb/key config両方`y` |
| 全tree dtbs_check | BLOCKED | 他board既存schema違反を含みexit 130で中断 |
| P44 generic QEMU readonly mount | PASS | marker確認、disk hash不変、timeout 124 |
| C号機起動・modem試験 | NOT_TESTED | 禁止境界を維持 |
| P25署名 / C専用bundle | NOT_EXECUTED / NOT_CREATED | 今回未実施 |

## 6. 次のゲート

1. P44向けinitramfsで`switch_root`を実装し、QEMU上のsystemd PID1到達をreadonly rootで検証する。実機試験とは分離する。
2. signed P25 FDTとMT6990 clock/pinctrl providerの対応、実rail供給、resource overlapを製造資料で補強する。
3. CCMNIをbuilt-inにする正式Kconfig依存をprivate kernelでlink試験し、CCMNI internal API依存を解消する。
4. MT6990 register dump providerを確保するか、正規Kconfigで任意診断機能を無効化できるsource contractを確認する。MT6980 register mapの流用は禁止。
5. ECCCIのnormal modpost、最終vmlinux symbol/Module.symvers、suspend/resume、reserved-memory semanticsが成立するまでmodem kernel candidateを作らない。
6. P25 container構造、initramfs/module ABI、Ethernet管理経路、rollbackをhost側で検証してから、別承認の実機試験計画へ進む。今回の実機操作禁止は維持。
