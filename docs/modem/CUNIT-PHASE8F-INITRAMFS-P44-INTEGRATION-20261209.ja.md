# C号機 Phase 8F：initramfs・P44統合候補

更新日：2026-12-09  
対象branch：`codex/cunit-modem-debian13-20261208`  
開始commit：`2ead251f506f0c7ddd1530d77d01b8cbb1318078`  
作業範囲：ホスト側のprivate複製、ビルド、合成QEMU試験のみ。実機接続・転送・書込み・再起動・modem操作・無線送信なし。

## 判定概要

| 項目 | 判定 | 根拠・限界 |
|---|---|---|
| eMMC設定照合 | PARTIAL | 過去の稼働値とcandidate DTS/driverを照合。新kernelでの実機probeは未試験。 |
| 実機向けinitramfs | PASS（host build） | kernelに組込み、唯一の`PARTNAME=rootfs_data`かつ`PARTN=44`を待ち、ext4 `ro,noload`でswitch_root。generic virtでは動作確認。MT6990実機適合は未確認。 |
| P44 modules統合 | PASS（host candidate） | release `6.18.63-cunit-mt6990-exp3-base`の21 modules、全vermagic一致、dependency closure 0欠落。既存proto2 module treeは保持。 |
| Ethernet管理LAN | PARTIAL | NETSYS/DSA/SGMII candidate providerをbuilt-in configへ含め、moduleと既存networkd/SSH設定を統合。source provenance/board timing、carrier/通信、既存SGMII初期化との互換性は未受入れ。 |
| Wi-Fi回帰確認 | PARTIAL | signed-regdb config維持。upstream regdb CMS署名者証明書がkernelの`wens`内蔵証明書と一致。Wi-Fi実機・RFは未試験。 |
| 統合候補 | PARTIAL | private P44 cloneとkernel/DTB/initramfs/modulesを揃えた。LK形式・負荷配置・eMMC・管理LANが未検証。 |
| root handoff | PASS（QEMU generic virt） | rootfs_data/44をreadonlyで認識しjournal replayなしでmount、Debian 13 systemd PID1がemergency target到達。これはMT6990起動試験ではない。 |
| ECCCI symbol | 31/33（据置） | 残り2件はMT6980 register-dump実装依存。新規解決なし。 |
| ECCCI外部provider / final link | 5件残存 / BLOCKED | SPM、IRQ、SIM、MBIM providerがなく、dummy/stub不使用の通常linkは未成立。 |
| 正規起動image製造 | BLOCKED | LK受入れ済みの正規container仕様、candidateのload/size検証がない。P25を生成していない。 |
| 正規署名 | SIGN_BLOCKED | 起動image候補自体が未受入れ。今回hashに対する正式承認・署名もない。 |
| 実機試験 | NOT_TESTED | 今回実施していない。 |

## 1. Private作業領域と保護

Phase 8C成果を上書きせず、Phase 8F成果は`/home/masataka/private/cunit-phase8f-20261209/`以下へ保存した。kernel source/build、candidate artifacts、P44 sanitized clone、module install、QEMU rootfs image、logs、receiptsはprivate領域に限定した。公開repositoryにkernel binary、module、rootfs、vendor payload、個体情報は追加しない。

P44 rootfs source archive SHA-256はPhase 8Cと同じ`b138533382ebae504ebcf3fe5af02afa5fcbad2cabf9df7886f9d9f8028b04c7`。実機P44は変更していない。

## 2. eMMC設定

過去のC号機稼働構成の実測（HS400、8-bit、94,999,965 Hz、signal voltage 1.8 V、CQE off）を、candidate DTSとMSDC設定に照合した。DTSはsource/hclk/axi_cg/ahb_cgの4 clock providerとpinctrlを参照し、CQEを有効化するpropertyはない。過去の実測clockをDTS固定周波数に転記していない。signal voltageはrail/regulator供給条件と同義ではなく、candidateに未証明のvmmc/vqmmcや電圧値を追加していない。

initramfsはblock device sysfsの`PARTNAME=rootfs_data`かつ`PARTN=44`が一意の場合だけrootに選ぶ。タイムアウト、0件、複数件、mount失敗ではUARTへ診断を出し停止する。別partitionへのfallbackや書込みはない。ext4は`MS_RDONLY`と`noload`でmountしjournal replayを避ける。実機でのrail、電圧切替、eMMC認識と読み取り専用診断は未実施。

## 3. 実機向けinitramfs

static ARM64 PID1 `/init`を`CONFIG_INITRAMFS_SOURCE`でkernel Imageへ組み込んだ。内容はprivate `/dev`のdevtmpfs、`/proc`、`/sys`をmountし、上記のPARTNAME/PARTNを有限時間待機、readonly/no-journal ext4 mount、`/sbin/init`存在確認、`/dev` `/proc` `/sys`移動、`switch_root`してsystemdをexecする処理である。ネットワーク救済、shell fallback、任意root指定は持たない。

- kernel release: `6.18.63-cunit-mt6990-exp3-base`
- Image: 21,117,440 bytes, SHA-256 `45659e74e4e3372c657c1535b0ebb9f5ab39ebb11370dcf14dad707f47bc0149`
- combined P44/Ethernet candidate DTB: 10,462 bytes, SHA-256 `01b7caba2431c8cb63cdc04b9e06ae8909eef4eb61f460f407e67e0ef6dcdd37`
- embedded gzip cpio: 328,678 bytes, SHA-256 `550e12a748b9a257967d2fd0e2d9a3bd068675b844b5e97d6fd2b21c952ae37b`
- uncompressed cpio SHA-256 `e8b6dee9286adb58b788a0ffb8d66f953eda162c9a313c51b24352c5a32f0ed2`
- section-to-gzip byte equality and single embedded occurrence were verified; receipt: private `receipts/initramfs-embedding-verification.json`.

Imageには組込みinitramfsを含む。別ramdiskを使うLK boot containerを製造したわけではなく、DTB hashとの組合せもLK上で検証していない。

Image build (including final MDIO frontend config) and modules build both exited 0. This is a host build result, not a device boot guarantee.

## 4. P44 modules統合

P44 sanitized cloneに新release directoryを追加し、古い`6.18.63-debian-t6-proto2` module treeは保持した。新releaseには21 modulesを置いた。元の18 moduleに、upstream Kconfig dependencyにより`mtk-ge.ko`、`mtk-phy-lib.ko`、`mt7530-mdio.ko`を加えた。全21本のvermagicは同一releaseと一致し、`modules.dep`は21 entryで参照欠落0。`modules.alias`にもMT6990 Ethernet/MT7531のaliasがある。kernel build treeへのsymlinkはP44 candidateへ含めていない。

module payload合計は16,013,720 bytes。private per-module hash/vermagic一覧`receipts/modules-6.18.63-cunit-mt6990-exp3-base.sha256.tsv`のSHA-256は`f2a1e041612db4413c69d66e521498d4e794b744563635240600a1382c580b92`。

P44 cloneはQEMU用にreadonly ext4 GPT imageへ複製した。test imageは2,685,388,800 bytes、SHA-256 `8b49c6302671396e74a22cd9fd3f791e4a2dc551f5e8c3cf993c9bd87931b56a`。QEMUはdriveをreadonlyで接続し、image hashは試験前後で同一。これは実機P44ではない。

## 5. Ethernet管理LAN

P44 cloneの既存`systemd-networkd`と`ssh`はenabled。`systemd-analyze verify`で両unitの構文検査が成功した。既存`10-terminal6-lan2.network`の`lan2`と`192.168.3.1/24`設定を保持し、新release moduleを配置した。既存管理serviceは旧proto2向けの実験module/register操作に依存するため、新kernel候補へ移植・起動していない。

private source treeには`drivers/phy/mediatek/phy-mtk-mt6990-sgmii.c`（SHA-256 `04f5f91f1690e560c37fbeac1865628d2ce385aae71d33cb97f9464a3f4dd055`）と`mediatek,mt6990-sgmii-phy` match tableがあり、`CONFIG_PHY_MTK_MT6990_SGMII=y`でcandidate Imageへbuilt-in対象として構成した。これは既存private downstream sourceの存在とcompile configurationの確認であり、当該コードの利用権/provenance、board timing、carrier、SGMII初期化順、MT7531接続、SSH/SCP到達性を検証したものではない。実機管理LANの合否は未確認である。

## 6. Wi-Fi/regulatory database

kernel configの`CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y`と`CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y`を維持した。P44 cloneのregdb alternativeはupstream署名済みvariantへ向けた。regdb bytesのSHA-256は`2fb33ca0074db573e05ef7dd50bb45b63c0ff98b7e852e1105ebad536fae8e6b`。CMS署名は検証成功し、署名者`CN=wens`の証明書SHA-256は`eeb049594eb3a83e50bfb6782e7fdf9e96fbd5c2954a0bbb0931cd55321d0bcf`で、kernel source `net/wireless/certs/wens.hex`をDER化した証明書と一致した。Debian署名者証明書はcandidate kernel内蔵鍵と一致しないため選択していない。

MT76/MT7996とPCIe module群は配置したが、firmware、個体EEPROM/MAC/校正値を含めず、無線機能・JP runtime動作・送信は未試験。

## 7. Host統合試験

QEMU generic virtで最終Imageとreadonly P44 test imageを起動した。試験用imageはGPT partition 44を明示し、label `rootfs_data`に設定（2,685,388,800 bytes、SHA-256 `3148a980ac36aee94729284ffc117f3c4024b356984c3e4b12d18c8c08ec643f`）。QEMU専用cmdlineは`systemd.unit=emergency.target`とhardware-specific service maskを指定し、実機向けサービスが開始しない状態で検証した。QEMU機器はvirtio block、networkは`-nic none`、host device/network passthroughなし。

観測:

- initramfsが`/dev/vda44`をPARTLABEL/PARTNで選択
- ext4が`ro without journal`でmount
- `CUNIT_P44_HANDOFF_PASS ... mount=ro,noload init=/sbin/init`
- Debian 13 systemd 257.13 PID1が起動し`emergency.target`到達
- 20秒timeoutのSIGINTで停止（QEMU exit 124）。emergency targetには約7秒で到達しており、kernel/init/systemd失敗によるexitではない。
- readonly test image SHAは試験前後で同じ

QEMUはgeneric `virt` machineを使い、candidate MT6990 DTBは適用していない。eMMC/MT6990/driver/carrier/Wi-Fi/実機LK適合の検証ではない。log SHA-256 `e738d309f128b50cae58bc0d9b4992862a6580ccaf09aada403f1e4ab27099a0`、private log `logs/qemu-final-r2.log`。

## 8. ECCCI残存依存

Phase 8Eの31/33解決状態を維持。残りは`md_dump_register_6980`と`md_io_remap_internal_dump_register`で、MT6980固定register mapをMT6990に適用しない。built-in final linkに残る5 provider symbolは`spm_is_md1_sleep`、`mt_irq_get_pending`、`get_sim_switch_type`、`switch_sim_mode`、`mbim_start_xmit`。正規MT6990 implementation/providerは未確保。dummy、weak stub、warn-onlyで成功扱いせず、追加link試験は行っていない。

## 9. 次の必須ゲート

1. candidate SGMII provider sourceの利用権とkernel integrationを確定し、DTS compatible、clock/reset、MAC/PCS/PHY接続を同一sourceで検証する。
2. 正規・承認済み復旧環境で、readonly first-bootを含むeMMC電源条件と管理LANを別途試験する。今回は実施しない。
3. OEM/LKの正規boot-container適合仕様でImage/DTB/initramfs配置・サイズ・load addressを検証し、exact candidate hash受入れを得る。
4. 署名対象と正規署名権限・承認を対象hash単位で確定する。今回署名なし。
5. ECCCIの5外部providerと2 register dump依存は、正規MT6990 source/APIを得た後に別工程で解決する。

今回のprivate artifactsは、公開報告から別途管理する。P25/P26/P43/P44実機書込み、boot image pack、署名、C号機操作は行っていない。
