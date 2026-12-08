# C号機 Debian 13 カーネル開発基盤 Phase 6（2026-12-08）

## 判定要約

| 項目 | 判定 | 根拠・制限 |
|---|---|---|
| Kernel baseline選定 | PASS（開発基盤） | 公開 Linux v6.18.63、GPL-2.0-only。C用SoC対応kernelではない。 |
| source provenance | PARTIAL | upstream tag/commitとarchive SHAを固定。archive署名は公開鍵未入手で未検証。旧signed P25との系譜は未解決。 |
| DTS構築 | PARTIAL | 272-byte metadata-only non-bootable skeletonをdtcでcompile。正確なSoC includeとboard resourceは未統合。 |
| kernel build | PASS（generic ARM64） | Linux v6.18.63 Imageをcross-buildしQEMU virt generic initまで確認。MT6990 bootableではない。 |
| kernel modules | PASS（generic） | 1,419 modules compile/install。全vermagic `6.18.63-cunit-dev1-cunit-dev1`。 |
| CCCI API確定 | BLOCKED | 公開upstream v6.18.63にMTK ECCCI driverがなく、実機imageとのjoinもない。 |
| Ethernet回帰防止準備 | PARTIAL | DT resources disabled。候補config/buildのみで、MT7531/SGMII動作は検証しない。 |
| Wi-Fi回帰防止準備 | PARTIAL | MT76/MT7996 module optionを含む候補。board PCIe disabled、RF/実通信は未試験。 |
| vendor-free制御面 | PARTIAL | nodeを開かないsynthetic event/state consumerとunit test。kernel ABI確定後のread-only adapterは未実装。 |
| 再現可能性 | PARTIAL | recipe、tool versions、fixed build metadataを記録。独立2回build比較は未完了。 |
| P44統合準備 | PARTIAL | release分離とmodule ABI要件を設計。P44は変更なし。 |
| 実機試験準備 | BLOCKED | 正式なsigned P25/DTB/boot control recipeと回復条件が未確定。 |

本作業はホスト側のみ。C号機への接続・転送、書込み、再起動、slot操作、CCCI操作、SIM/NV操作、FSD/RPC起動、無線送信を実施していない。候補kernel/DTBは実機用ではない。

## 選定したbaselineとprovenance

| 候補 | 利用権・SoC適合 | Phase 6での扱い |
|---|---|---|
| 公開 Linux v6.18.63 upstream | GPL-2.0-only。MT6990 DTSI/CCCIなし。 | 固定sourceのgeneric ARM64 build起点として選定。 |
| 既存proto3/private 6.18.63 tree | CCCI/DTS downstream変更はあるが、signed P25系譜に結合せず、全patchの権利・製造recipeも未確定。 | 新baselineに混入せず、比較候補として記録。 |
| OpenWrt Terminal6/private source | GPL-marked public modificationsあり。board/SoC descriptionsはlive FDT・signed/official DTB decompile由来との記載があるものを含む。 | SPDXだけで派生情報の再配布権を判断せず、SoC/board DT sourceを取り込まなかった。 |
| MT6990 vendor SDK / RG620T | proprietary/confidential boundary, kernel source attribution and redistribution scope unresolved. | kernel sourceへ混入せず。 |

Upstream generic sourceのcompile成否はMT6990対応性を示さない。`CONFIG_ARCH_MEDIATEK`は選択されるが、このsource archiveには対象MT6990 board SoC description/CCCI driverがない。

選定は公開 Linux v6.18.63 upstream source。利用したホスト側archiveは `/home/masataka/private/debian13-proto3-build-20261112/source/linux-6.18.63.tar.xz`、SHA-256 `81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`。対応するローカルbare gitは shallow、tag `v6.18.63`、commit `1cdda838e8475edf89b73ff0cc952005dd0b1fa7`。archive署名ファイルは存在するがGPG公開鍵がなく検証結果は `Can't check signature: No public key`。したがってsource identityはhashで固定したが、archive signer provenanceは未検証。

source本体のライセンスはGPL-2.0-only。DTS `kernel/mt6990-air-terminal-6.dts`は本repoのGPL-2.0-only metadata-only skeleton。機器resourceの記述はない。以前見つけたローカル`mt6990.dtsi`候補は実機FDT/DTB由来との記載があり公開元・権利の独立確認もできないため利用・commitしなかった。追加patch `kernel/patches/0001-register-air6-source-only-dtb.patch` はDTS build target登録のみ。候補configは `kernel/cunit-dev1.fragment`。Stage10 SDK proprietary source/runtime、個体NV/EEPROM/校正値は混入していない。

過去の正確なproto2 source archive SHA `5ef5e2b440e73b0bea651e1a1bccf8d355c5758d715ff38b737d0109e5b9c211`、recipe commit `e1254a5cf45131c2200dd12656971e28a2895429`、config SHA `a96a7d4f563f828df8b81a1f305c24e37443c1c63be149cf6c894772aacdb9b9`は実物との結合を回収できていない。既知signed P25 (`74c1c98b…`) のImage/DTB hashesは維持するが、本候補と同一系譜とは主張しない。

## DTS crosswalk

upstream v6.18.63 archiveにはMT6990 SoC DTSIが存在しなかった。公開・権利が独立確認できないローカルSoC descriptionを混入させず、272-byte non-bootable skeletonをDTBへcompileした。CPU, RAM/reserved-memory, eMMC, UART, clock/reset, pinctrl, Ethernet/MT7531/SGMII, PCIe/MT7996, CCCI/CCIF/DPMAIF/CCMNI/MEDMCU, USB, GPIO/interrupt, power domainすべて未定義。DTB decompileを元sourceと同一視しない。compile successは構文確認だけで、resource overlap/boot correctnessの根拠ではない。

## CCCI API・READY境界

Clean public Linux v6.18.63 source lacks `drivers/misc/mediatek/eccci`; `CONFIG_MTK_ECCCI_DRIVER`、`/dev/ccci_fs`、`/dev/ccci_rpc`、`/dev/ccci_md1_sta`及びCCCI sysfs contractをこのkernelから提供しない。よってこのbaselineは現Stage10 runtimeと互換ではない。

Phase 4/5のsource candidate観察は実機Imageに結合していない。candidate ioctlは `CCCI_IOC_GET_MD_STATE = _IOR('C',1,unsigned int)` (AArch64 ioctl value `0x80044301`)、kernel handlerはargをuserspace pointerとして`put_user()`する一方、SDK FSD candidateはarg=0で呼びreturn valueをstate扱いする差異がある。結合した実機APIの結論ではなくcandidate mismatchのまま。candidate monitor nodeはsingle-openで、close pathに`force_md_stop()`があるため実機open/closeはしない。

Stage10 SDK source候補ではFS/RPCがECCCI stream mode時にread/write transportへ分岐し、他modeではlegacy GET_INDEX/SEND ioctlを利用する。mode/version byte、framingとC側kernel APIの対応はsource/image joinがなく未確定。CCCI init、HS1/HS2、READY state machine、DMA/shared memory、IRQ、event、NV semanticsは新kernelで未実装。MED DMA/DPMAIFはMD READYの必要条件が証明されるまでLTE data-path側の独立課題。

## vendor-free制御面

`scripts/modem/cunit-modem-control.py` は明示的に注入されたsynthetic eventのみを状態へ写像する。実nodeをopenせず、ioctl、write、START/STOPも行わない。状態・timeout・exception/unavailableの処理をunit testする。これはkernel API/実機状態の証明ではない。kernel側ABIが確定した後も、read-only event adapter、error mapping、lifecycle/close safetyを先に契約化する。FSD/RPC/MIPC/NVRAMを推測実装しない。

モデム段階は以下を独立に扱う: (1) CCCI init (2) modem start (3) MD READY (4) SIM認識 (5) registration (6) PDN (7) CCMNI (8) IPv4 (9) IPv6 (10) 5G NSA/SA。Stage10 proprietary runtimeの権利はBLOCKEDのまま。

## Host受入チェック

- Image: `file`でARM64 boot executable/little-endian/4K pagesを確認。ARM64 Image magic at offset `0x38` = `ARM\x64` bytes `41524d64`。
- DTS: kernel build systemのDTC compile PASS。272-byte metadata-only DTB。resource overlap検査は対象resource未定義のため非該当で、実機DTSの安全性を示さない。
- Config: `ARCH_MEDIATEK=y`, `KVM=y`, `CFG80211_REQUIRE_SIGNED_REGDB=y`, `CFG80211_USE_KERNEL_REGDB_KEYS=y`, `MT76_CORE=m`, `MT7996E=m`。trust keyの存在・署名検証やhardware functionalityの証明ではない。
- Module vermagic: 全1,419 `.ko`に同一 `6.18.63-cunit-dev1-cunit-dev1 SMP preempt mod_unload aarch64`。
- Module.symvers: artifact保存。generic KVM/mt76 symbol availabilityはcompile metadataでありMT6990/API適合性ではない。
- CCCI: public baselineにECCCI source/node/APIなし、したがってCCCI symbol/device ABI acceptanceはBLOCKED。
- Signed regdb: config policy enabled; keyring contents and regulatory.db integration not verified。
- QEMU: generic virt INIT marker PASS; MT6990実機相当ではない。

## 再現build recipe

`scripts/kernel/build-cunit-dev-kernel.sh` は3つの引数（source archive, 新規empty workdir, 新規empty artifact dir）を取り、既存directoryを拒否する。ARM64 defconfigへfragment mergeし、固定timestamp/user/host/versionで `Image modules` と source-only board DTBを生成する。releaseは `6.18.63-cunit-dev1-cunit-dev1` で現行 `6.18.63-debian-t6-proto2` と分離（fragmentとmake LOCALVERSION指定が重複しsuffixも重複。次版で一本化する）。使用host toolchain: Debian `aarch64-linux-gnu-gcc 14.2.0-19` (GCC 14.2.0)、binutils 2.44、GNU make 4.4.1、flex 2.6.4、bison 3.8.2、dtc available。build jobs=2。BTF pahole未導入、BTFを要求しない。

生成物はImage, metadata-only DTB, `.config`, Module.symvers, System.map, vmlinux, modules tree, per-module hashesと総合SHA receipt。候補artifact保存先は `/home/masataka/private/cunit-phase6-development-20261208/artifacts4/`。全1,419 moduleのvermagicは同一。private build outputsは公開repoに追加しない。Image SHA-256 `d96164d1dbab0bdcbadfc351fcc1a305486f5b33b51dd8079c18dd1b688f4628`; DTB `c3a904aa8834ca6ed8642d41d1b9b70230cc9fdbc9c09f19397e8b43458d13e3`; config `68254b6a6ea64e606f7798254cb7bbc74f200b64d57667f5087234a88ae6bf8c`; Module.symvers `1ff8ff5370da46a402318a992db365dc219cbeb6707580fed4c8dac4a863a0c3`; modules hash-list `ffef71519aa4770d417bfe036452b3fd9a5b1c6b9365f3cf5f1f710c9f212d38`.

独立二回目buildは未実施。初回recipeはDTS target pathとmodule release suffix重複の2点を修正した。最終Image/modulesは修正前のbuild config（重複suffix）に基づき、後続でDTB compileとmodule exportを完了したため、次回はclean workdirで修正版recipeの一貫実行が必要。Build logはrecipeが将来保存するよう変更したが初回compile全出力は保存されず、現在のartifactにはcommand/environment receiptのみを置く。fixed metadataは再現性向上だが、同一hash再現済みとはみなさない。archive signature key未確認も含めprovenanceをPARTIALに留める。

## QEMU generic ARM64 smoke

QEMU `virt` generic machine、`-cpu max -m 1024 -nodefaults -serial stdio`でImageと合成initramfsを起動し、`CUNIT_GENERIC_ARM64_INIT_PASS`を観測した。timeoutは18秒、QEMU exit 124（timeoutによる停止）。initramfsは4 entry、test用arm64 static initのみ。これはgeneric ARM64 Image/init経路のhost smokeであり、MT6990、P44、CCCI、DTB適合性を検証しない。ログ保存場所 `/home/masataka/private/cunit-phase6-development-20261208/qemu-smoke/qemu.log`。

## 機能回帰とP44統合

現行P44、P25、slot、rootfs、serviceを変更していない。回帰基準は次のように過去成功・現起動観測・未試験を分ける。

| 機能 | 既存証拠/現状 | Phase 6 candidate |
|---|---|---|
| Debian 13 native boot, systemd PID1, P44 ext4, eMMC, UART, SSH/SCP | owner作業指示の2026-12-08現起動baseline。 | 未変更、candidateで未検証。 |
| Ethernet管理経路 / SGMII1 | 現起動でEthernet管理経路あり。SGMII serviceはcarrier-independent init設計だが、全port/cold boot/hotplug acceptanceは未完了。 | board nodes absent、回帰PASSではない。 |
| MT7531, 2500base-x, PHY configuration | 現起動の具体的link/各port速度証拠が不足。docsのserviceもphysical combinations未検証と記載。 | 未構成。 |
| MT7996 PHY | 過去にRAM-staged firmwareでPHY registration観測。 | upstream MT76/MT7996 modules compile済みのみ。board PCIe/電源/reset absent。 |
| Wi-Fi 2.4/5/6GHz traffic, persistence, MLO, effective 6GHz bandwidth | 実通信・reboot persistence・MLO・実効帯域はNOT_TESTED。AP/RFは有効化していない。 | 未試験。 |
| signed regulatory.db / JP | current P44 notes: signed data mismatch/validation remains blocked. | signature policy config enabled only; trust keys/regdb not provisioned. |
| KVM | existing P44 runbook documents historical pass on old P44/kernel only. | config/build compile only; QEMU virt smoke is not KVM feature testing. |

Current P44 acceptance notes: [persistence status](../CUNIT-P44-PERSISTENCE-20261208.md), [portable runbook](../CUNIT-P44-PROTO2-PORTABLE-RUNBOOK.ja.md).

統合時はcandidate専用 `/lib/modules/6.18.63-cunit-dev1-cunit-dev1/`を新規配置し、`uname -r`と一致する全module set、依存firmware、initramfs/module load、root device、bootargs、SGMII service、Wi-Fi service、署名済みregulatory.db/JP domainを確認する。現行6.18.63-proto2 modulesはABI一致と仮定せず再利用しない。現P44への変更は行っていない。

## 実機投入・rollback gate

実機候補へ進む前に、(1) source/archive signerまたは管理trustを確認、(2) 2回buildのImage/DTB/modules再現性を説明、(3) exact board DTSとresource overlapを権威資料で照合、(4) CCCI driver sourceとrights-cleared licenseを固定、(5) synthetic ABI契約およびhost tests、(6) Image/DTB/kernel config/modules/Symvers全体をreview、(7) P25 signingとboot-controlは既存の正規製造担当が別管理、(8) recovery/rollbackを維持した明示承認が必要。今回はP25 signing/write、P44 write、slot切替、再起動をしない。rollbackは現signed P25・stock slot B・P44・UARTを保全し、新しいboot candidate失敗時にowner承認済み製造手順で既知goodへ戻す計画に限る。未検証bootctrl/misc書込みは使用しない。
