# C号機 Phase 8E：boot製造工程回収とexp3-base受入れ

更新日：2026-12-09  
基準：Phase 8D commit `aff825b9fe9bbf5704043f8b9e0d850b26dff182`  
対象：C号機向けPhase 8C private `exp3-base`。本作業はホスト内の記録・private複製ソースのみを扱い、C号機操作、署名生成、P25生成は行っていない。

## Executive summary

| 項目 | 判定 | 結果 |
|---|---|---|
| 過去の成功製造記録 | **FOUND** | 既存signed P25 `74c1…936e`とP44でLK→Linux/initramfs→P44→Debian 13の実機成功記録を回収 |
| 正式boot仕様 | **PARTIAL** | Android boot v2/AOSP単一DT tableの実バイト根拠と独立packerは見つかった。新candidateへのLK受入れ・メモリ配置は未証明 |
| 正規製造ツール | **AVAILABLE（unsigned構造用のみ）** | private research source内の独立unsigned packer/検証器。OEM/LK受入れ済み製造ツールではない |
| eMMC電源条件 | **PARTIAL** | 旧構成でHS400、8-bit、94,999,965 Hz、1.8 V、CQE offの実測。rail/PMIC設計根拠とexp3 probeは未確認 |
| exp3-base受入れ | **PARTIAL** | host Image/DTB/modulesと既存QEMU証跡は有効。製品用initramfs・管理LAN・P44 modulesを含む組合せは未完成 |
| 起動候補製造可否 | **BLOCKED** | 今回新P25を製造せず。exp3-baseはP25用initramfsを内蔵せず、QEMU専用initramfsを転用できない |
| 正規署名可否 | **SIGN_BLOCKED** | 過去に保護された署名経路が使われた証拠はあるが、今回の受入れ済みP25/hashがなく、今回の署名を実施・承認していない |
| ECCCI symbol解決 | **31/33** | ECCCI/Kconfig構成でCCMNI 3 symbolを追加解決。残る2 register-dump symbolはMT6980固定実装 |
| CCMNI通常modpost | **PASS（built-in only）** | `CONFIG_MTK_NET_CCMNI=y`でstrong definitionsをvmlinux.oに確認。module化は未export kernel APIで不可 |
| ECCCI最終link | **BLOCKED** | built-in final linkはSoC/vendor subsystem依存5関数で失敗。完成Imageは生成されていない |
| 実機試験 | **NOT_TESTED** | C号機への接続・転送・書込み・再起動なし |

## 1. 過去の製造・起動実績

`docs/CUNIT-P44-PROTO2-PORTABLE-RUNBOOK.ja.md`の2026-11-21実機受入記録を照合した。signed P25 SHA-256は`74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e`。P25書込み後、UARTでLK→ATF→Linux/initramfs→P44 `switch_root`→Debian 13の順に起動した記録がある。これは当時の`6.18.63-debian-t6-proto2`と対応P44に限る成功であり、exp3-baseの互換性を意味しない。

同記録のeMMC実測はHS400、8-bit、1.8 V、94,999,965 Hz、`cmdq_en=0`で、当該起動後のMMC/I/O/ext4エラーは記録されていない。Phase 8Cが保存DTから確認したMMC0は4 clock (source/hclk/axi/ahb IDs 24/25/27/26)、CQE propertyなし、vmmc/vqmmc phandleなし。過去の動作電圧は実測事実だが、電圧供給回路・PMIC設定の設計資料ではない。exp3候補の実機probe/voltage switchingはNOT_TESTED。

別の過去実機試験でLK/FDT ASSERTやP44/P25組合せ失敗もあり、成功記録だけから一般的なLK受入れを導けない。既存runbookを参照し、成功済みQEMU generic virt試験は再実行していない。

## 2. boot-container・packer

保存済みC号機P25はAndroid boot header v2、32 MiB、2048-byte page、kernel 9,299,877 bytes、external ramdisk 0、DT section 148,817 bytesを含む。private OpenWrt research source commit `86d875801e420ce970fdb62e5942b490dec21252`の`source/docs/P25-UNSIGNED-BOOT-V2-MANUFACTURE.md`は、公開AOSP仕様から再構成した64-byte single-entry DT tableが既存画像/LK内の比較資料とbyte-exactだった調査を記録し、独立unsigned packerと検証器を保持する。

- `pack_p25_unsigned_v2.py` SHA-256 `a567528c870f6ee5a801d5a66b67eac190d52710d15f5829b5a5c7e4fa69561e`
- `verify_p25_independent.py` SHA-256 `6a3ca2bef7281a226b3ceeb6ca304d28b138c3210542316413c8fd483defd6a7`

packerは32 MiBのunsigned構造物を作るツールで、署名・書込み・LK受入れを行わない。従って「unsigned構造用packerはAVAILABLE」「OEM正式製造ツール/LK受入れ仕様は未確定」を区別する。private reportの既存profileにはkernel_embedded initramfsとzero external ramdiskがあるが、Phase 8C exp3-baseの`CONFIG_INITRAMFS_SOURCE=""`であり、QEMU handoff initramfs (`da4d52…ebd81`) はテスト専用。新Image/DTBのアドレス・initramfs・P44 module ABI/管理LANを含む適合検証がないため、このpackerでP25を製造していない。

過去のprivate runbookとChappie-Memoryには、owner-controlled protected CI/MediaTek SDK署名手段が以前の別SHAに使用された記録がある。これは現在の鍵/権限の有効性、今回の対象sha承認、または署名実施許可を与えない。署名は生成していない。

## 3. ECCCI/CCMNI compile experiment

変更をPhase 8Cから分離するため、private source/buildを`/home/masataka/private/cunit-phase8e-20261209/`へ複製した。Phase 8C原本と公開repoのkernel source/config/artifactsは変更していない。private copyでdonor Kconfig/Kbuildを接続し、stubs/dummyを追加せず、`CONFIG_MTK_ECCCI_DRIVER`、`CONFIG_MTK_ECCCI_DATA_PLANE_TYPE=3`、`CONFIG_MTK_NET_CCMNI=y`で段階buildした。

- Module構成の通常compile/modpostはECCCI composite objectまで進んだが、`md_io_remap_internal_dump_register`と`md_dump_register_6980`の2件でMODPOST失敗。両者は`ap_md_reg_dump_v1.c`のMT6980固定register map依存で、MT6990へ流用せず。
- CCMNIはbuilt-in構成で`ccmni_ops`、`get_eth_pdu_info`、`ccmni_clr_flush_timer`のstrong definitionsを生成し、`vmlinux.o`上で確認。これでPhase 8C残存5 symbol中3件を追加解決。
- ECCCIをbuilt-inにした通常final linkは、`spm_is_md1_sleep`、`mt_irq_get_pending`、`get_sim_switch_type`、`switch_sim_mode`、`mbim_start_xmit`の未解決参照で失敗。これらの正規MT6990 provider/APIを特定できず、donor dummy/weak実装で埋めていない。
- module化CCMNIはkernel側未export API (`netif_receive_skb_list_internal`, `eth_header_ops`)が障害となる。built-in依存構成ではCCMNI symbolを解決するがECCCI全体のlinkは未成立。

Log: module compile/modpost `/home/masataka/private/cunit-phase8e-20261209/logs/eccci-kconfig-image-modules.log` SHA-256 `ed002beb8042f4e6a0d32eecac9d76f7a8b62796a70ed77ce6dd91c17bb72324`; built-in final link `/home/masataka/private/cunit-phase8e-20261209/logs/eccci-builtin-final-link.log` SHA-256 `053ba06d5c12ac78546902d3fb7af0ad594951f1e6b0a91a2fa9c43f79a19130`。後者はexit failure。Phase 8Cから複製した既存Imageがcopy内にあるが、新build成果とは扱わない。新Imageは存在しない。

## 4. exp3-baseと次ゲート

Phase 8C Image SHA `ed9d8cf21ca463d799964ffa683b0b0ee120c5458a903a164017949e4ef2876f`、P44 candidate DTB SHA `bf246913d1d8031c8a3df3f71a655d43e6566818fd314e6c167635586e329b84`および既存QEMU handoff結果は変わらず、今回再生成・再検査していない。eMMC候補は4-clock/provider、pinctrl参照、CQE無効設定を維持するが、実機電源条件との結合は未確認。管理LAN起動とP44用一致module treeを含む製品pairも未完成。

次の技術ゲート： (1) exp3用initramfsをkernelへ組込み、P44の同一release modules/必要firmwareと管理LANを合わせたprivate pairを作る、(2) Image/DTB load layoutと32 MiB制限を独立検証、(3) host-onlyの製品用handoff検証を完了、(4) 正規署名権限者の現行経路と対象SHAごとの承認を別途確認する。ECCCIは (5) SPM/IRQ/SIM/MBIMの正規MT6990実装元を特定し、(6) 6980 register dumpを有効化しない正式KconfigまたはMT6990実装根拠を得て、(7) normal modpost/final linkを再実行する。C号機実機操作は別の明示的ゲートのまま。

## 5. 実施範囲

過去記録とprivate source/logをread-only調査し、private copyでcompile/link試験を行った。P25生成、署名、Phase 8C成果の上書き、device access/write/reboot、CCCI/SIM/NV/RF操作は行っていない。公開repoにはこの非機密報告のみを追加する。
