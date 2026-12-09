# C号機 Phase 8D：exp3-base起動候補の受入れ・署名判定

判定日：2026-12-09
対象：Phase 8C private `exp3-base`。本記録はホスト側の読み取り検証のみで、C号機への接続・転送・書込み・再起動・モデム操作を行っていない。

## Executive summary

| 項目 | 判定 | 根拠 |
| --- | --- | --- |
| 起動候補製造 | **BLOCKED** | 正式LK受入れ済みboot-container仕様・製造ツールがなく、既存packerはLK未検証。新candidateをP25として組み立てていない |
| ホスト受入試験 | **PARTIAL** | Image、DTB、modules、readonly P44 handoff/QEMU systemd証跡は確認。実機固有eMMC/rail、Ethernet管理経路、boot-container受入れは未確認 |
| 署名可否 | **SIGN_BLOCKED** | 署名入力となる受入済みunsigned P25がない。さらに個別SHAへの署名承認と、所有者に正当に付与された機器受入れ署名手段も確認できていない |
| C専用bundle | **作成しない** | Phase 8Cの記録どおり |
| C号機実機起動 | **NOT_TESTED** | 実機操作禁止を維持 |

次の必須条件は、(1) 正式なLK boot-container仕様と受入れ確認済みpacker、(2) 新candidate向けinitramfs/modules/管理LANを含む一体構成、(3) eMMC rail/root selectorとrollback条件の根拠、(4) private receiptとartifactの独立保全、(5) 正規署名権限・trust chainの提示、(6) その後に正確なunsigned P25 SHAを対象とする所有者の個別承認である。

## 1. Phase 8C成果の読み戻し

Build receipt：`/home/masataka/private/cunit-phase8c-20261209/receipts/exp3-base-build-receipt.json`、SHA-256 `0804d45e4135a983423dc2103cbf83b43a9ba17c6004c0a570b03a1e14101e7e`。artifact manifest SHA-256 `f7f06855192317b629ed00d37683d0b9514febf46fabf2e02d92ec28b330f853`。

| 成果 | private保存場所 | SHA-256 | ホスト確認 |
| --- | --- | --- | --- |
| ARM64 Image | `/home/masataka/private/cunit-phase8c-20261209/artifacts/exp3-base/Image` | `ed9d8cf21ca463d799964ffa683b0b0ee120c5458a903a164017949e4ef2876f` | PASS、receiptと一致 |
| P44 candidate DTB | `/home/masataka/private/cunit-phase8c-20261209/artifacts/exp3-base/mt6990-air-terminal-6-p44-candidate.dtb` | `bf246913d1d8031c8a3df3f71a655d43e6566818fd314e6c167635586e329b84` | PASS、対象MMC schema/DTCは成功 |
| readonly handoff QEMU initramfs | `.../p44-ro-handoff-qemu-test-r5/initramfs.cpio.gz` | `da4d52e88e742394c324611675ef2f2a80e28cd15b927874f3759c1df6aebd81` | QEMU virtでP44 ro,noload handoffとsystemd PID1/emergency.target到達済み |
| conservative DTB | `.../mt6990-air-terminal-6.dtb` | `1aded1ea9f68f16337cbc7d9570ed3402f838bd47d5376a95b5dca405ced9a8a` | receipt記録 |
| Ethernet試験DTB | `.../mt6990-air-terminal-6-ethernet-test.dtb` | `a1b255b2030623164b6d881f838c0d419971c36b68cbb740c2b1782d8a9386d5` | receipt記録 |
| kernel.config | `.../kernel.config` | `40e1ae1c4cde0af1c7cf03fa0229f9acdfbc87ae856ab06ab9e3c34f5483babc` | release `6.18.63-cunit-mt6990-exp3-base` |
| Module.symvers | `.../Module.symvers` | `9d04164379cc06e0b0841c4022ccb59f34ba2fadea829f93b9d91194597c5df7` | receipt記録 |
| System.map | `.../System.map` | `6e5c4e545f17453c21de10b6d9879505b3f6eba9ec67c386104a99be86f81b98` | receipt記録 |

ReceiptはImage/module build exit 0、18 modulesのvermagic一致、signed-regdb設定2項目`y`、ECCCI disabled、P25未作成・boot signing falseを記録する。QEMUはgeneric virt/virtioのみ。P44 image SHA `9c49552566dc882529142b37deadac2dd2603c8d032933f18a7c917808404bfe`は試験前後で不変。QEMU timeout exit 124はsystemd emergency targetに滞在した有限試験の終了であり失敗扱いではない。既存成功試験は再実行していない。

これらは個別のbuild/host受入証拠であって、LKが受け付けるP25容器やC号機起動の証拠ではない。handoff initramfsは試験用であり、P25へ同梱・容量評価されていない。QEMU試験initramfsから実機向けEthernet管理経路、SSH、対応modules一式を受け入れ済みのP25/P44 pairとして確認していない。

## 2. eMMCとroot handoff

比較資料は保存済みsigned P25 `/home/masataka/private/cunit-wifi-pair-test-20261120/assets/DEBIAN13-CUNIT-420FF1B8-SIGNED-UNTESTED-p25.img`。SHA-256 `74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e`。既知抽出FDT SHA-256 `a6bef90e18c0a16934e6c4196fea60408a1fed08b6ef9b62c7fbe5d7c5632d91`。これは過去個体の稼働資料であって、新candidateのImage/DTB結合や製造provenanceを証明しない。

| 項目 | ホスト側根拠と結論 |
| --- | --- |
| MSDC driver | Phase 8C source/configでは`CONFIG_MMC_MTK=y`。source/providerを確認。対象個体でprobe成功するかはNOT_TESTED |
| clocks | 保存DTのMMC0 `0x11230000`は4 clock specifier（source/hclk/axi/ahb、IDs 24/25/27/26）。providerのsource対応は候補source上で確認。signed running kernelとのsource結合は未証明 |
| pinctrl | 保存DTの既存pin設定をcandidateへ保持。実配線/電気状態は実機のみ確認可能 |
| rail/regulator | FDTにvmmc/vqmmc regulator phandleなし。実際の電源供給電圧・PMIC経路を裏付ける製造資料なし。値を追加しない。**BLOCKED** |
| CQE | 保存DTに`supports-cqe`なし。candidateもCQE有効化を追加せず |
| root device | 過去boot cmdlineは`root=PARTLABEL=rootfs_data`、Phase 8C QEMU handoffはP44 imageをvirtio試験ディスクとしてreadonly指定。C号機の新kernelでeMMC列挙後にPARTLABELを一意選択する実測はない |
| UART | 既知console候補は`ttyS0,115200n8`。candidateのboard UART番号・earlycon出力は実機未確認 |
| readonly mount | QEMUでext4 `ro,noload,nosuid,nodev`を確認。これは実機eMMC上のP44 handoffを証明しない |

## 3. 起動イメージ製造可否

既存host tool `/home/masataka/private/kvm-baseline-archive-20261120/staging/p25-assembly/lg6851f_mkbootimg_v2.py`（SHA-256 `e2ea6f2824d6068a823847ec4d6e29178c2d1d6f28028025d611c24945679007`）はAndroid `ANDROID!` boot image v2、header 1660、page 2048の汎用packerである。コードはramdiskを空固定し、32 MiB出力を作るが、対象LKでの受入れ検証をしない。

その既存receipt `p25-receipt.json` は `UNSIGNED_TEMPLATE_FREE_NOT_LK_VALIDATED` と明記し、過去unsigned artifact SHA `9e4008e11759c463a6db1b20d923f0967fe5d463aed89ef47afb83ec166d67cd`、注記「AOSP DT table v0 + FDT、private template/vendor64なし、LK boot未証明」を記録する。このtool/receiptはPhase 8D candidateの製造証明ではないため再利用してP25を生成しなかった。

比較した既存signed P25は32 MiB、`ANDROID!`、kernel size 9,299,877、ramdisk size 0、page size 2048、header version 2、name `mt6990`。cmdlineは`root=PARTLABEL=rootfs_data ... rw`。形式上の類似は観測事実だが、署名方式、LK検証条件、署名対象範囲、DT table許容条件、ramdisk付き新candidateの受理、必要metadataを確定しない。よって新Image/DTB/initramfsに対する正式boot image作成・サイズ合格・対象機種適合をPASSとしない。

**起動候補製造はBLOCKED。** 未署名P25を作らず、既存boot imageおよびPhase 8C artifactsを変更していない。

## 4. 署名可否

既存設計憲章 [P25 Foundation Policy §7](../architecture/P25-FOUNDATION-POLICY.ja.md#7-実測製造署名受入を分離する)では、ホスト製造（署名なしP25、構造/サイズ/hash、同一build modules）、非公開保全、所有者署名（そのunsigned P25全長SHAへの個別承認）、実機起動を別ゲートにする。設計憲章自体は候補合格や署名承認ではない。

署名権限者が所有者へ正規に提供した署名手段、その許諾範囲、対象機種のtrust chain、署名済み結果の検証仕様を確認できなかった。既存signed P25があることは、この新候補を署名する権限や鍵を証明しない。製造証跡への署名・attestationもLK起動署名の代替ではない。秘密鍵探索・利用や署名生成は行っていない。

結論は **SIGN_BLOCKED**。技術的理由は受入れ済みunsigned P25がなく、公式container/packer/LK validation条件が不足していること。署名権限/trust-chainも別途未確認である。これらが解消してunsigned P25の全長SHAが確定した後、所有者の個別SHA一致承認を得て、正規権限者の署名、署名後ファイルの独立検証とreceipt照合へ進む。署名回避・他用途鍵流用はしない。

## 5. 受入マトリクスと次ゲート

| ゲート | 判定 |
| --- | --- |
| Image build/hash | PASS（ホスト） |
| P44 candidate DTB構文・対象MMC schema | PASS（ホスト、実機適合ではない） |
| modules/vermagic | PASS（18 modules） |
| initramfs readonly handoff/systemd | PASS（QEMU virtのみ） |
| signed regdb kernel config | PASS（設定値のみ） |
| ECCCI disabled / 残存5 symbols分離 | PASS（基本boot候補の範囲） |
| eMMC provider/4 clocks/CQE設定 | PARTIAL（sourceとDT記述、実機probe未確認） |
| rail/電圧根拠 | BLOCKED |
| C号機のP44 selector、UART、readonly root | NOT_TESTED |
| Ethernet管理経路を含むP25/P44 pair | BLOCKED |
| 正式P25 container/LK適合、サイズ/metadata受入れ | BLOCKED |
| owner-authorized signing tool/trust chain | BLOCKED |
| C号機起動・rollback | NOT_TESTED |

次の最短作業は、権限者から正式なLK image format/signature specification・許諾済みhost signing/build toolの取得、P25とP44の正式なpartition/cmdline仕様の確定、実機eMMC rail資料の回収、candidate initramfsに必要modulesと管理LANを加えたhost pairの受入れ、private artifact/receiptの独立読み戻しである。そこまでPASS後に、正確なunsigned P25 hashに対する所有者の個別署名承認を別途取得する。実機投入はさらに別ゲートであり、本作業では行わない。
