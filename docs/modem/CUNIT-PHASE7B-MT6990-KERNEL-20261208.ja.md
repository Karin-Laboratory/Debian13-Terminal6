# C号機 Debian 13 モデム実用化 Phase 7B — MT6990 kernel候補

## 再開時の停止原因

前回は `/home/masataka/wr9500n`（別プロジェクト、branch `codex/wr9500n-station-record`、HEAD `7f62ef69226eb3425d501bebfdf5596e610ce0ed`）を作業場所として確認し、目的のPhase 7B repositoryではないため停止していた。対象cloneは既に `/tmp/Debian13-Terminal6-phase2` にあり、branch `codex/cunit-modem-debian13-20261208`、HEAD `88e7051aa84f80c27baf35625242dd87a79a3853` でPhase 7A基準commitと一致。作業開始時はcleanだった。正しいcloneへ移って継続した。

ホスト名は `agent-101-vm`。C号機への接続、転送、書込み、起動、再起動は行っていない。

## 取得・使用したkernel資料

| 資料 | 同一性 | 結果 |
|---|---|---|
| Linux source | tag `v6.18.63`, commit `1cdda838e8475edf89b73ff0cc952005dd0b1fa7`, archive SHA-256 `81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71` | Phase 7Aの固定入力を再利用 |
| upstream署名 | detached signature `linux-6.18.63.tar.sign`, SHA-256 `7104a9bf3c739b0fda00e70bb94ff262582c5d4304a96987d0bb2b78c0a33c66`; Greg Kroah-Hartman fingerprint `647F28654894E3BD457199BE38DBBDC86092693E` | kernel.org公式署名ページのfingerprintと照合。`xz -cd linux-6.18.63.tar.xz | gpg --verify linux-6.18.63.tar.sign -` はGood signature |
| MT6990 SoC DTSI | `13179415360/openwrt-mt6990-lg6851f`, commit `a40df9a5afb46716dea799acea69f17480df4d82`, patch Git blob `4f24ec8183c5495a312ec5f1109164d7b770a770`, SPDX `GPL-2.0-only OR MIT` | build時に一時抽出。LG6851F board DTS、firmware、EEPROMは利用・複製していない |
| MT6990 power binding | 同commit、Git blob `c221b322fb437683d052ec4241a33afaecb33979`, GPL-2.0 | build時に一時配置 |
| MT6990 clock binding | 同commit、Git blob `eea7fbe58a5d5b7357c5ddb83eff6ffb74b3801a` | build時に一時配置 |

SoC DTSIのヘッダーはSPDXを宣言するが、本文がLG6851F live FDTとboot DTBの再構成であると明記する。SPDX表示だけでは第三者資料の権利が確定しない。ファイル単位の権利審査・再配布承認は別途必要。GitHub raw/APIはHTTP 429を返したが、固定commitの検証済みローカルcloneから同じGit blobを使用できた。

Linux archive署名鍵は一時GNUPGHOMEにHKPS `keyserver.ubuntu.com` から取得し、fingerprint `647F28654894E3BD457199BE38DBBDC86092693E` が[公式kernel.org署名説明](https://www.kernel.org/signature.html)上のGreg Kroah-Hartman fingerprintと一致することを別経路で照合した。GnuPGの署名検証は成功したが、GPGのownertrustは設定せず、公式サイトとのfingerprint一致を検証根拠として記録する。圧縮archiveそのものに対する直接検証は誤った対象でBADとなるため、公式手順どおり展開したtar streamを検証した。

## DTS構築とcompile

既存 `openwrt-terminal-6` の独立作成Air6 board candidateを出典記録付きでLinux tree向けに適用した。保守DTSはSoC DTSIをincludeし、UART alias/consoleのみ候補として指定し、MMC、NETSYS、GMAC、switch、SGMII PHYはdisabledのまま。Ethernet candidateは別DTSとして扱い、Test24由来のNETSYS/SGMII1/MT7531 topologyをopt-inに限定した。どちらも完全なboard DTS、dt-schema適合、起動可能性を主張しない。

Linux v6.18.63 Kbuildへ2つのDTB targetを登録し、次を実行した。

```text
make -C /tmp/cunit-phase7b-dtb/source O=/tmp/cunit-phase7b-dtb/build \\
  ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
make -C /tmp/cunit-phase7b-dtb/source O=/tmp/cunit-phase7b-dtb/build \\
  ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \\
  mediatek/mt6990-air-terminal-6.dtb \\
  mediatek/mt6990-air-terminal-6-ethernet-test.dtb
```

最初のKbuild試行は`/dts-v1/;`不足により保守DTSでexit 2となった。base DTSに宣言を追加して再実行し、exit 0。Ethernet test DTSはbase `.dts`をincludeするため、宣言を重複追加していない。最終結果:

| DTB | サイズ | SHA-256 | 判定 |
|---|---:|---|---|
| `mt6990-air-terminal-6.dtb` | 8,593 bytes | `2b4326952de279e54373adc89073de9eaa543aa0781b494c3d114e93b99e40ba` | Kbuild/DTC syntax PASS; boot candidateではない |
| `mt6990-air-terminal-6-ethernet-test.dtb` | 9,085 bytes | `f01766047f4872c93b31c6b594ae6a4b705fe7bb04f5a8d3fdd45e9fe0fd379b` | Kbuild/DTC syntax PASS; hardware/provider検証なし |

OpenWrt donorの同じ固定commitには`target/linux/mediatek/files-6.18/drivers/misc/mediatek/eccci/`以下98ファイルがある。CCCI core/modem/FSM/port、CCIF、DPMAIF、CCMNI連携を含む。確認したソースの大半はGPL-2.0 SPDXとMediaTek著作権表記を持つが、98ファイル中9ファイルには先頭800 bytes以内のSPDX宣言がない。さらにMakefile/Kconfigは`mt6873`専用include pathやMT6873 power/clock/SCPSYS依存を含み、近傍のplatform codeにはLG6851F向けSIP ABIの変更記録がある。従って「CCCI sourceがない」という判定は誤りであり、正しくは「公開donor sourceを回収したが、C号機への機種適合性、全ファイル由来/権利、依存driverの適用可能性は未確定」。今回はこのtreeをkernel sourceへコピーせず、Kconfig/buildにも混ぜていない。個別のrights reviewとMT6990 resource/API crosswalkを次段で行う。

Phase 7A run-04/run-05はread-onlyで再検証し、両SHA256SUMSの全entryがOK。Imageは両方`4587dd49c674990a843f9e1738feec28abfddd70ef61cc7acaeac393d15c3fa6`、旧metadata DTBは両方`c3a904aa8834ca6ed8642d41d1b9b70230cc9fdbc9c09f19397e8b43458d13e3`、configも同一。`modules.sha256`と`modules.manifest`はbyte-identical。Phase 7A artifactsは変更していない。

`openwrt-terminal-6/scripts/verify-air6-board-dtc.sh`を再実行し、exit 0。結果は `AIR6_INDEPENDENT_BOARD_DTS_SYNTAX_PASS`, `AIR6_NETSYS_SGMII1_DTC_PASS`, `AIR6_COMPILED_SCOPE_PASS`, `AIR6_SGMII_PHY_RESET_SOURCE_PATCH_PASS`。HTTP 429後もscriptのpinned fallbackは成功。最後の表示はdonor PHY source上のpatch applicabilityであり、Linux kernel buildではない。

## Kernel configとドライバ互換性

`kernel/cunit-mt6990-dev1.fragment` に専用release `-cunit-mt6990-dev1` を設定し、upstream Kconfigにある標準MediaTek Ethernet、MT7530 DSA、PCIe、MT7996候補symbolを加えた。Phase 7Aの`kernel/cunit-dev1.fragment`はcommitの内容に復元し変更しない。これはMT6990対応の証明ではない。upstream v6.18.63 sourceにはMT6990 NETSYS MAC/FE DMA/SGMII providerやCCCI/ECCCI/CCIF/DPMAIF実装はない。`CONFIG_NET_MEDIATEK_SOC` はupstream driverをbuild可能にするだけで、同driverのcompatible tableはMT6990の適合を示さない。MT7996 driverの存在も、Air6のPCIe/reset/firmware/calibration構成が接続できる証拠ではない。config fragmentのsymbolの一部は依存関係により`olddefconfig`で落ちる可能性があり、最終`.config`照合を要する。

upstreamには別の`drivers/net/wwan/t7xx` modem driverがあるが、そのPCI ID tableはMediaTek `14c0:4d75` / Dell DW5933e等の外付けPCIe modemを示す。C号機のSoC-integrated MT6990 CCCI APIとは異なるtransportなので、CCCI代替と数えない。

Phase 7Aのgeneric ARM64 profileと同じLinux archiveに候補DTBを足しているため、現時点の成果は“upstream generic ARM64 baseline + source-only MT6990 DTS candidate”である。MT6990対応kernel/boot imageではない。C号機の機能回帰やhardware bootは未試験。

## Host kernel build試行

Phase 7B再開作業では `defconfig` と一時kernel fragmentのmerge後、次を実行した。

```text
make -C /tmp/cunit-phase7b-dtb/source O=/tmp/cunit-phase7b-dtb/full-build \\
  ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j2 Image modules
```

この`defconfig`は多数の無関係な組込み/モジュールドライバを選択する。開始後約10分を経てもgeneric GPU、Ethernet、USB等をコンパイル中で、MT6990固有kernel image/modules検証へ進まなかったため停止した（exit 130、SIGINT）。次に同じbuild directoryで`-j4 Image`と2つのDTBを指定したが、Image targetの依存として同じ広範なbuilt-in object群を初回コンパイル中、USB/I2C/一般ネットワークobjectの段階で停止した（exit 130）。両試行はcompiler errorではなく長時間のgeneric defconfig範囲による中断で、完成Image、Module.symvers、modulesは得られていない。toolchainはPhase 7A候補のGCC 14.2.0 / GNU binutils 2.44。生成途中objectは`/tmp`にのみ残り、artifact build/reproducibilityはNOT_PASSED。

MT6990に必要な公開driver sourceがdonorで見つかったため、次の有効なbuild工程は、per-file SPDX/provenance整理の後、upstream treeにdonor driver dependency closureを限定適用し、非ターゲットdefconfigを避けた最小configでkernel/image/modulesを構築すること。今回の汎用build試行をMT6990 kernel成功として数えない。

自動テスト: `python3 -m unittest discover -s tests -v` 41 tests PASS（5件の新規MT6990 candidate guardを含む）、`python3 scripts/test_hardware_tools.py -v` 3 tests PASS。`pytest`は未導入（`pytest -q` exit 127、command not found）。pytest専用kernel build-contract test 9件は一時directory fixtureを用いたdirect invocationで9/9 PASS。全53 checks PASS。最初のrelease-contract checkでgeneric Phase 7A fragmentを上書きした後退を検出したため、Phase 7A fragmentをcommit内容に戻してMT6990用fragmentを分離し、再実行で解消した。

## 判定と次ゲート

### P44統合・P25候補

P44用module archive、initramfs、bootargs、systemd service変更、P25 containerは作成していない。将来P44を扱う際は、候補moduleを新しい`/lib/modules/6.18.63-cunit-mt6990-dev1/`に隔離し、現行`6.18.63-debian-t6-proto2`のmodule treeを上書きしない。root device/PID1、Ethernetのcarrier-independent SGMII init、Wi-Fi firmwareと個体EEPROM経路、署名済み`regulatory.db`の保持を個別に受け入れてから統合する。現在のP44、signed P25、純正slot B、UART復旧経路は未変更。DTSのmemory/storage/power/IRQとMT6990主要driverが欠けるため、署名前P25候補は作成しない。P25起動署名はNOT_EXECUTED。

| 項目 | 判定 |
|---|---|
| 停止原因特定・解消 | PASS |
| MT6990 SoC DTS source取得 | PARTIAL — fixed blob recovered; rights/reconstruction caveat remains |
| Air6 DTS candidate | PARTIAL — DTC/Kbuild syntax only |
| Linux v6.18.63 build | BLOCKED — generic defconfig Image/modules build manually stopped at unrelated built-ins; no completed kernel artifact |
| Ethernet | PARTIAL — opt-in DTS topology compiles; NETSYS/SGMII1 providers absent upstream |
| Wi-Fi | BLOCKED — MT7996 common driver exists, Air6 PCIe/reset/firmware/calibration integration unproven |
| CCCI/CCIF/DPMAIF | PARTIAL — 98-file GPL-marked OpenWrt donor ECCCI tree found at fixed commit; 9 files lack nearby SPDX header, MT6873 dependencies and LG6851F SIP deltas present; no files imported or built, C-unit compatibility unproven |
| Signed P25 provenance | BLOCKED — no source/DTS/recipe/image payload join |
| C-device test / write / reboot | NOT_TESTED / NOT_PERFORMED |

次の実装ゲートは、MT6990 upstream/downstream driver seriesの正確なcommit・per-file licenseとLinux 6.18.63への適用/buildを確認し、C号機基準でEthernet/Wi-Fi/CCCIのsource/API crosswalkを作ること。実機候補化の前に全DTS resource/interrupt/clock/genpd/reserved-memory/DMAをレビューし、既存signed P25・P44・slot B・UART recoveryを保持する承認済み試験計画が必要。実機操作禁止の境界は変えない。
