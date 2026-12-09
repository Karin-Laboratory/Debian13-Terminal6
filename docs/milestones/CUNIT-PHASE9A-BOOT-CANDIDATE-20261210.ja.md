# C号機 Phase 9A：Phase 8J起動候補の製造判定

> **Phase 9B追記（2026-12-10）:** 本報告時点で署名前P25が未作成だった事実は変わらないが、「DTB prefixの合法な利用根拠がないためunsigned構造物も製造できない」という判断は後続実装を反映しておらず訂正する。`openwrt-terminal-6` commit `86d875801e420ce970fdb62e5942b490dec21252` の公開AOSP DT table生成器は、今回のDTBから新しい64-byte tableを生成できる。Phase 9BでPhase 8J payloadを用いた32 MiB unsigned P25を製造し、独立readback検証した。これはboot-v2 containerのhost構造PASSであり、Air6 LK受入れ、実機適合、署名承認を示さない。詳細とhashは[Phase 9B報告](CUNIT-PHASE9B-UNSIGNED-P25-20261210.ja.md)を参照。

更新日: 2026-12-10
基準commit: `08116d97ec3f544f7c688ffad7f09cee88bce1d6`
対象kernel: `6.18.63-cunit-mt6990-exp3-sgmii8j`

## 結論

**署名前P25候補: NOT_CREATED。正規製造工程: BLOCKED。** Phase 8J kernel一式のホストartifact受入れはPASSしたが、Air6/LKの権威あるboot profile、load/memory layout、DTB prefixの合法な利用根拠、対象profileに対応する受入れ済みpack/verify工程がない。過去のC-unit P25や別個体RC16の成功から今回candidateの適合を推定せず、generic Android-v2 packerも実行しなかった。boot用署名・実機試験は行っていない。

| 項目 | 判定 | 根拠 |
|---|---|---|
| Phase 8J成果物受入れ | PASS | 46 artifact SHA entries一致。Image/DTB/initramfs/Module.symvers/System.map/configのreceipt hash一致。21 modulesのvermagic一致 |
| 過去の成功構成との互換性 | PARTIAL | 旧C P25/P44でLK→Debian実起動の記録あり。ただし別kernel/P44の成功で、新candidateへの結合証明ではない |
| eMMC起動条件 | PARTIAL | candidate DTSのMSDC clocks/pinctrl/8-bit/HS400 1.8V signaling/CQE offを静的確認。電源rail/GPIO極性/投入順と実機probeは未確認 |
| P44統合条件 | PARTIAL | readonly `rootfs_data`/partition 44 handoff証跡と21-module overlayはある。overlayは実P44にもPhase 9AのP44 cloneにも未適用。管理LAN service適合も未確認 |
| 正規製造工程 | BLOCKED | 既存のboot-v2 packerは`UNSIGNED_TEMPLATE_FREE_NOT_LK_VALIDATED`で、Air6/LK正規受入れ仕様ではない |
| 署名前起動候補 | NOT_CREATED | profile・DTB prefix・load layoutの根拠不足のためpackerを起動していない |
| 独立検証 | NOT_TESTED（container） | container未作成。構成artifactのhash/overlay/vermagic確認はPASS |
| 署名工程への引継ぎ | BLOCKED | 正式に受入れ可能なunsigned P25 SHAが存在しない |
| 実機試験 | NOT_TESTED | 本PhaseではC号機に接続していない |

## Phase 8J artifact受入れ

Phase 8J原本を読み取り専用で確認し、新kernelを再buildせず、過去QEMU試験も繰り返していない。

- Kernel release: `6.18.63-cunit-mt6990-exp3-sgmii8j`
- Image: 21,117,440 bytes, SHA-256 `cf21cc54c1250e336fa9ee196e3a09fa0518effb868b7403f247c61204e7df78`
- P44 Ethernet candidate DTB: 10,462 bytes, SHA-256 `56f6dda296c33749fc7307515912252752d102d63f09aefda40337c7e59ddffc`
- embedded initramfs gzip: 330,187 bytes, SHA-256 `181e6f2b1635db2d378a696b9764647568b7ae40d7054cacf2641b21c2c87e2d`
- `Module.symvers`: 669,757 bytes, SHA-256 `f9f941ecaa3a467c16d633a53586b30f9ce234b98049b1f7b6fc00f61b1b2d72`
- `System.map`: 3,507,498 bytes, SHA-256 `124f8d272cc4c78821c73b702005e8d6b59d3eb2fafa406146ba3eed6f85329c`
- `kernel.config`: SHA-256 `a0b2e50a9d2cb89b58aa2215a9e1adb21b2b80fdade0acc3667fdb49981e09fb`

Artifact `SHA256SUMS`全46項目が一致した。全21 `.ko`の`.modinfo vermagic`はreleaseと一致。P44 overlayは35ファイルあり、artifact側同release module treeと全ファイル一致、overlay file hash 35件を確認した。これはhost上のoverlay同一性で、実P44への導入完了ではない。

保存済み完成initramfs cpioには`/dev/console`、`/dev/null`、`/init`が存在し、Imageへ組込み済みである。永久保存時にコピーされなかったdevice nodeは再製造用`source-root`材料の不足であり、完成済みinitramfsに欠落があることを意味しない。ただしkernel configの`CONFIG_INITRAMFS_SOURCE`はPhase 8F原本の絶対pathを指すため、別hostでの再製造材料は未完備。

Phase 8Jの既存QEMU logは`CUNIT_P44_HANDOFF_PASS`、`ro,noload`、systemd emergency target到達を記録する。試験機はgeneric virtio、readonly test disk、network/device passthroughなしであり、Air6 eMMCやLKの起動結果ではない。同じQEMU試験は再実行していない。

Signed regdb要件は`CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y`および`CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y`で維持されている。

## 過去の製造・起動記録との照合

2026-11-21のC-unit記録には既存signed P25（SHA-256 `74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e`）と対応P44でLK→Linux/initramfs→Debian 13起動の成功がある。実測はHS400、8-bit、約94,999,965 Hz、1.8 V、CQE off。これは旧`6.18.63-debian-t6-proto2`の履歴で、Phase 8J image/DTB/P44と同一製造物ではない。

RC16の製造・private readback記録は、別のSBA6D/Nora2 pairに署名済み32 MiB P25とP26を作成・照合し、B号機でLinux 6.18.44の起動などを確認したもの。そこでは監査289項目のrights statusがPASS 0 / PENDING 241 / BLOCKED 48と明記され、実機LAN追加修正もP25/P26に含まれていない。別個体の公開許可、署名、起動結果をC号機Phase 8J候補の利用許諾・LK受入れ・適合証明へ流用できない。

## eMMC・UART・root・Ethernet照合

| 項目 | Phase 8J host evidence | 未確定点 |
|---|---|---|
| UART | DTS `stdout-path = "serial0:115200n8"` | 実機の物理UART/bootloader consoleとの対応、初期bootargsは未試験 |
| eMMC controller | `CONFIG_MMC_MTK=y`、MMC0 enabled、4 clocks source/hclk/axi/ahb、candidate DTSに対応clock IDs/provider | 実機probe・clock switching・resource適合 |
| pinctrl | candidate DTSにobserved P25-derived default/UHS pin states | 実配線と電気動作 |
| signaling | bus-width 8、max-frequency 100 MHz、HS200/HS400 1.8V capability | signal voltage指定は電源railの証明ではない。PMIC/rail、GPIO意味/極性、投入順は不明 |
| CQE | `supports-cqe`なし。無効のまま | 実機driverが無効状態で動くかは未試験 |
| P44 root | initramfsは`PARTNAME=rootfs_data`かつpartition 44の一意一致を要求。ext4 `ro,noload` mount後に`/sbin/init`へhandoff | QEMU virtioでのみ成功。C号機eMMC enumeration/label/root switchは未試験 |
| systemd | QEMU generic virtでPID1/emergency target到達 | LK bootargsと実P44での通常service起動、root read-only維持 |
| Ethernet/SGMII | MAC1にgeneric `serdes` PHY consumer。kernel compile/linkと静的contract PASS | provider rights/board適合、clock/reset/PCS/carrier、DMA、P44 networkd/SSH適合は未確認 |

DTSにはvmmc/vqmmc regulator phandleも`power-gpios`もない。値を推測追加していない。既存P44 modules overlayには同releaseの35ファイルが揃うが、実P44に適用されていない。管理LANは現P44の既存kernel-specific serviceをそのまま新kernelに対応すると見なせないため、ホスト上のP44 service/module統合確認が別途必要。

## boot-container製造の判定

過去のC P25からAndroid boot v2、32 MiB、2048-byte pageなどの実物形式を観測している。既存generic packerのhashはPhase 8D記録どおり `e2ea6f2824d6068a823847ec4d6e29178c2d1d6f28028025d611c24945679007`。そのreceiptは`UNSIGNED_TEMPLATE_FREE_NOT_LK_VALIDATED`と明記し、LK受入れを保証しない。正式なAir6/LK製造ツールとして扱わず、今回実行していない。

参考のサイズ計算では、Phase 8J Imageをgzip -9圧縮した9,223,051 bytesと、過去に観測した2048-byte alignment・64-byte DTB prefixを仮定すると、header/kernel/DTB section合計は約9,238,528 bytesで歴史上の32 MiB P25より小さい。ただしこれは推定container sizeに過ぎず、署名metadata、正式な容量定義、memory/load collision、LK parser受入れを検証しない。サイズ上限への合格とは判定しない。

unsigned containerの作成に必要な未解決事項:

1. 対象C号機hardware revision/LK buildに対する正式boot profile、header/DTB table/prefix semantics、kernel/initramfs placement、alignment、load addresses、許容cmdline、最大サイズ。
2. DTB prefixの合法な入手元・利用条件、または権威ある仕様に基づく独立生成許可。
3. 当該profile向けに利用を許可されたpack/verify toolと、署名前container受入れの公式検査方法。
4. Phase 8J initramfs、Air6 DTB、P44 module release/管理LAN構成を結合したcandidateのhost-side受入receipt。

従ってcandidate containerを作らず、hash/independent verify対象も作成していない。ECCCIの31/33状態はこの基本boot blockerではない。資料の照会先はSoftBank Air Terminal 6の法人/技術サポートから製品開発元・LK/OEM engineering窓口への取次ぎを想定する。今回は問い合わせを送っていない。

## 初回実機試験計画

計画のみをprivate Phase 9A workspaceに保存した。開始条件は正規profile/toolによるunsigned candidate完成、exact hashとhost受入れ、別途の署名・書込み承認、既知good P25/stock B/UART復旧状態の個別確認。将来の順序はUART capture、kernel/RAM、eMMC/partition、readonly P44/systemd、Ethernet/SGMII、最後に送信を伴わないPCIe function列挙とする。実機probe、誤partition、rootのRW化、systemd未到達、LK assertion/watchdog、SGMII異常、予期しないradio autoloadのいずれかで最初の異常時に停止し、再試行・成功mark・bootctrl書込みはしない。SIM/modem/NV、無線送信は対象外。

## 保存先・実施範囲

Phase 8J原本と永久保存archiveは変更していない。Phase 9Aのhost受入ログ、module vermagic一覧、initramfs entry一覧、製造判定、試験計画はprivate `/home/masataka/private/cunit-phase9a-20261210/` に保存した。今回kernel再build、container pack、署名、QEMU再実行、C号機アクセス・転送・書込み・slot切替・再起動は行っていない。
