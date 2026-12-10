# C号機 Phase 9D：LK入力DT修正の実験用unsigned P25とP44複製

更新日: 2026-12-10。実機操作・起動署名は実施していない。全生成物は `/home/masataka/private/cunit-phase9d-20261210/` に保存。

## 判定

| 項目 | 判定 |
|---|---|
| 成功時のP25/P44実体照合 | PASS。ただし成功P25は**署名済み**であり、unsignedとした前回報告を訂正 |
| private P44複製とPhase 8Jの21 modules統合 | PASS（host filesystem検査） |
| 実験用unsigned P25の構造製造と独立readback | PASS（host構造のみ） |
| LK/MedMCU受入れ、eMMC/P44起動、Ethernet | NOT_TESTED |
| 署名・実機投入の受入れ | BLOCKED。今回の新SHAへの承認とLK起動検証がない |

## 成功実績との対応

2026-11-19の実機起動成功記録 `terminal6/c-unit-kvm-p25-p44-restore-test-2026-11-19.md` はP25 `d8005468d4cb0b854d1b25e4abc9543bb5fb2348b7020eb70fe1febaea82a3a4` とP44 `9c49552566dc882529142b37deadac2dd2603c8d032933f18a7c917808404bfe` を記録する。保存済み `/home/masataka/private/cunit-kvm-restored-pVRNE6H9/p25.img` と `p44.img` の全量SHA-256は一致。保存記録 `recovery.md` はP25を署名済みと明記する。実機ではLinux `6.18.63-debian-t6-proto2`、P44 ext4 root、管理LAN、SSHを確認。Phase 8Jは別release `6.18.63-cunit-mt6990-exp3-sgmii8j` なので同じkernel成果物とは扱わない。

## LK入力DTの最小差分

Phase 9C UART（370,554 bytes、SHA-256 `76f9dae16a397b8755b7322a138bf85d3bb2df790bef40fae3f8c15e6cf9ce13`）のslot Aで、`/mddriver`と`/soc/mddriver`の探索失敗後、modem image loadを経て `medmcu_loader.c:48` assert。BはMedMCU loadとFDT descriptor追加後にLinuxへ移行した。直接のassert条件は未確認。

Phase 9B DTB `56f6dda296c33749fc7307515912252752d102d63f09aefda40337c7e59ddffc`（10,462 bytes）には両nodeがない。成功P25由来のreference DTB `a6bef90e18c0a16934e6c4196fea60408a1fed08b6ef9b62c7fbe5d7c5632d91`（148,753 bytes）には `/mddriver` と `/medmcu@15f00000` がある。独立保存されたGPL-2.0表記MT6990 DTSI `/home/masataka/projects/SBA6D-OSS-readonly-20261029/dts/mediatek/mt6990.dtsi`（SHA-256 `304b9d2c116b36776f2d8c222cd70c36891ebf82dfe13f2f880ff025ab97c8c1`）にも対応する定義がある。

private candidateはPhase 9BのEthernet/P44 DTBを起点に、成功referenceからこの2 nodeのresource情報のみを追加し、既存candidateのscpsys/topckgen/infracfg providerへphandleを付け直した。旧DT全体は移植していない。DTC出力は11,620 bytes、SHA-256 `35a485f5bd3b84cf7440d89961a044eee657b591fd603b1c6169d3d306b17498`。DTCは生成に成功し、`mddriver`のunit-address警告と、逆コンパイル後の数値phandleを参照として認識できない警告を出した。target phandle値の存在は`fdtget`で確認した。DTC成功はLKのresource契約や物理動作を証明しない。保存済みDTSIと旧DTの個別property完全一致、resource overlap、LK sourceのassert式は未確定。

## 製造物

| private artifact | サイズ | SHA-256 |
|---|---:|---|
| `pair/unsigned-p25-experimental.img` | 33,554,432 | `d26a98411780e17641af5281009be2a68801b0ab3b2d095c7f2a35d13c2c6454` |
| `pair/p44-phase8j-modules-candidate.img` | 2,684,321,792 | `f5413594101f2091db4c53ad59621a10e810b39805c6c71b11a605245a015a6d` |
| `mt6990-p44-lk-medmcu-experimental.dtb` | 11,620 | `35a485f5bd3b84cf7440d89961a044eee657b591fd603b1c6169d3d306b17498` |
| `pair/aosp-dt-table64.bin` | 64 | `699066af7f7297da5a3454250408992bf835189746206fa2639925c401d2f362` |

P25はPhase 9Bと同じImage.gz（Phase 8J Image SHA `cf21cc54c1250e336fa9ee196e3a09fa0518effb868b7403f247c61204e7df78`）、空external ramdisk、kernel内蔵initramfs（入力gzip SHA `181e6f2b1635db2d378a696b9764647568b7ae40d7054cacf2641b21c2c87e2d`）を使用。固定の既存packer `pack_p25_unsigned_v2.py` と新DTBのサイズから生成したAOSP DT tableを使用。独立検証器 `verify_p25_independent.py` は全量readbackとboot v2のsection、header、prefix、paddingをPASSと報告した。これはホスト構造判定で、LK受入れ判定ではない。

P44は成功時P44原本を保存し、既存のjournal再生・fsck修正済み派生物 `p44-replay.img`（SHA `94be431a8d23c3c41487673ee40bd24e5db4ec568c67dbde9cdfc50d11017424`）からprivate複製した。Phase 8Jの21 `.ko` と`modules.dep`等を `/lib/modules/6.18.63-cunit-mt6990-exp3-sgmii8j/`へ配置し、旧release用directoryを残した。複製の`e2fsck -fn`は5 pass完了・指摘なし。元P44と同じファイルシステムラベル`DEBIAN13P44`。このP44は旧成功rootfsを基礎とする実験用候補で、Phase 9B実機で追加された35ファイルや現行P44の完全な再現は未確認。

## 次のゲート

LKの `medmcu_loader.c:48` の正確な条件、MedMCU image/DT pairingと予約メモリ契約を正規資料・許諾済みsourceで確認する。private candidateのphandle/resource重複とkernel device probeへの影響をさらに検証する。P44のrelease、module依存、管理service、root選択を独立したホスト試験で確認する。現行のslot Bを復旧基準に保ち、新P25/P44の実機試験と署名は完全SHAを対象とする別工程で扱う。
