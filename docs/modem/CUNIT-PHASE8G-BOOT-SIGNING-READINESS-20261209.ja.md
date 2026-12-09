# C号機 Phase 8G：基本起動候補の最終受入れと署名可否

更新日：2026-12-09  
基準commit：`149cdef33518c5af52a10e1127a69256b45e0282`  
対象branch：`codex/cunit-modem-debian13-20261208`  
対象private成果物：`/home/masataka/private/cunit-phase8f-20261209/`

## 結論

**署名可否：SIGN_BLOCKED**。Phase 8FのImage/DTB hashは指定値に一致した。initramfsと21 modulesの整合およびgeneric virtのreadonly P44 handoffはPhase 8F証跡を受け継ぐ。しかし、署名器へ渡せる承認済みunsigned P25がない。Air6/LK用boot-v2のDTB prefix、load address、cmdline、受入れ仕様の権威ある承認がなく、規定のpackerは入力不足でfail-closedする。過去の署名実績は別々のP25 SHAを対象としており、今回候補への承認にはならない。

署名器は起動していない。P25 container、署名、C号機操作も実行していない。

| ゲート | 判定 | 根拠 |
|---|---|---|
| Phase 8F Image/DTB identity | PASS | Image `45659e74e4e3372c657c1535b0ebb9f5ab39ebb11370dcf14dad707f47bc0149`、DTB `01b7caba2431c8cb63cdc04b9e06ae8909eef4eb61f460f407e67e0ef6dcdd37` |
| initramfs / modules | PASS（host candidate） | Phase 8F証跡。initramfs埋込、21 modules、release/vermagic・dependency closure一致。再実行なし。 |
| root handoff | PASS（QEMU generic virt） | Phase 8FでP44をro,noload mountしsystemd PID1へhandoff。MT6990実機結果ではない。再実行なし。 |
| eMMC power/regulator | PARTIAL | 過去の動作値は回収済みだが、rail/PMIC供給条件とcandidateの実機電圧切替は未確定。 |
| SGMII | PARTIAL | private sourceにdriverとbuilt-in設定あり。利用権/provenance、board適合、carrier/通信は未確定。 |
| P25 size budget | PARTIAL | 32 MiB枠内に収まる算術見積もり。署名metadataとLK実受入れは未検証。 |
| 正式LK boot-container仕様 | BLOCKED | Android v2の一般仕様と観測MTK profileは区別できるが、Air6/LKの承認済みprofile・prefix semanticsがない。 |
| unsigned P25製造 | BLOCKED | prefix/config/reference auditとload layoutの承認なし。未署名P25を生成していない。 |
| 正規署名手段 | 過去実績あり / 今回未実行 | protected signerと独立RSA-PSS検証の別SHA実績あり。今回SHAに対する承認・入力・署名はない。 |
| 実機試験 | NOT_TESTED | 今回未実施。 |

## 1. 成果物identityとPhase 8F受入れの継承

指定されたprivate filesのSHA-256を照合した。

- Image（21,117,440 bytes）：`45659e74e4e3372c657c1535b0ebb9f5ab39ebb11370dcf14dad707f47bc0149`
- P44/Ethernet candidate DTB（10,462 bytes）：`01b7caba2431c8cb63cdc04b9e06ae8909eef4eb61f460f407e67e0ef6dcdd37`
- embedded gzip CPIO（328,678 bytes）：`550e12a748b9a257967d2fd0e2d9a3bd068675b844b5e97d6fd2b21c952ae37b`

Phase 8Fでは埋込initramfs sectionとgzip CPIOの一致、全21 modulesのrelease/vermagic、`modules.dep` closure、P44 cloneのreadonly QEMU handoffを記録済み。これらはhost-build/host-QEMUの受入れであり、LK boot、MT6990 eMMC、Ethernet、cold bootの受入れではない。Phase 8Gでは成功済みQEMUを再実行していない。

## 2. boot containerとサイズ

P25は32 MiB（33,554,432 bytes）。Android Open Source Projectのgeneric boot header v2資料はkernel、ramdisk、DTBのheader sectionを規定する一方、Phase 8Eで回収された端末P25はexternal ramdiskが0のvendor/LK profileである。AOSP一般仕様の一致だけではAir6のLK parser、DTBの64-byte前置領域、load address、memory collision、signature envelopeの受入れを証明しない。[AOSP boot image header v2](https://source.android.com/docs/core/architecture/bootloader/boot-image-header)

観測profile（page 2048、kernel embedded initramfs、ramdisk size 0、DTB前置領域64 bytes）を仮定した新規算術確認では、Imageのgzip -9出力は9,225,515 bytes、headerを含むaligned kernel sectionは9,226,240 bytes、prefix 64 bytesとDTBを一体にしたaligned DTB sectionは12,288 bytes。unsigned container payload見積もりは9,240,576 bytes、32 MiB枠の残りは24,313,856 bytesとなる。これはcontainerを製造した結果ではなく、signing metadata領域、許可されたprefix、LK load behavior、対象Image/DTBの物理適合性を含まないサイズ見積もりである。

確認できた独立packerはAndroid-v2形状の32 MiB unsigned P25を作るもので、OEM/LK正式packerではない。source `openwrt-terminal-6` commit `3023a1034df744d3eebbebf6d7c1a5d85bc633bc`のpackerは、kernel-embedded profileに64-byte DTB prefix、prefix SHA、owner-held reference audit、明示boot configを要求し、これらが不足すればP25を生成しない。READMEもprefixの利用権・LK semanticsと新kernel向けload addressを未確認とし、P25生成を停止する。[packer source](https://github.com/Karin-Laboratory/openwrt-terminal-6/blob/3023a1034df744d3eebbebf6d7c1a5d85bc633bc/tools/boot/pack_p25_unsigned_v2.py) [manufacture gate](https://github.com/Karin-Laboratory/openwrt-terminal-6/blob/3023a1034df744d3eebbebf6d7c1a5d85bc633bc/docs/P25-UNSIGNED-BOOT-V2-MANUFACTURE.md)

したがってサイズ上の概算は通るが、boot containerの正式製造受入れはBLOCKED。未知のprefixやload addressを推測して補わず、packerを実行せず、unsigned P25 SHAを作っていない。

## 3. eMMC電源・regulator条件

Phase 8E/8Fで照合済みの旧稼働値はHS400、8-bit、94,999,965 Hz、signal voltage 1.8 V、CQE off。candidate DTSはsource/hclk/axi_cg/ahb_cg providerを参照し、pinctrlを指定、CQEを有効化せず、過去の実測周波数を固定値に転記していない。signal voltageは電源rail供給条件ではない。candidateには未確認の`vmmc`/`vqmmc` railを追加していない。

未解消点は、Air6 board PMIC/schematicまたは正規board DTSによるeMMC railとvoltage-switch条件、4 clock ID/providerとMSDC driverとの実機対応、candidateでのreadonly eMMC probeである。必要資料は対象boardの権威ある回路/電源仕様または出所の確かな稼働DTS/sourceと、別途承認された有限の実機読み取り試験。現在の過去実測だけでは新kernelの電源適合をPASSにしない。

## 4. SGMII sourceとboard適合性

Phase 8F private sourceに`drivers/phy/mediatek/phy-mtk-mt6990-sgmii.c`があり、source SHA-256 `04f5f91f1690e560c37fbeac1865628d2ce385aae71d33cb97f9464a3f4dd055`、SPDX表記`GPL-2.0-only`、kernel config `CONFIG_PHY_MTK_MT6990_SGMII=y`である。ファイルのコメントはSDK由来のMTCMOS順序を記述するが、SPDX文字列とprivate tree内の存在だけでは元の権利者、派生元、適用範囲、再配布/署名対象へ含める権利を確定できない。

技術的にはDT compatible/matchが存在しcandidate Imageへbuilt-in構成された。board-specific power-domain/clock/reset、MAC1/PCS/PHY/MT7531接続、2500base-x carrier、管理LANとSSH/SCPは実測されていない。次に必要なのは、個別fileのprovenance/license chainまたは権利者許諾と、正式board資料によるresource照合。実機carrier/通信は別の物理試験ゲートとする。

## 5. 署名手段・trust chain・権限

Chappie-Memoryの過去receiptには、MediaTek protected signing SDKをself-hosted runner内で使用し、RSA-PSS署名、別プロセスの独立検証、証明書chain確認を行った成功記録がある。例はunsigned P25 SHA `f112d3eaafc20c983ceed5c750196e9ede7f8e9aaeb49d0676f0746fb09dee58`からsigned SHA `886614eddaa4e9bddcd6e98914e17509876274daaa1b70639e7c6e95202341ca`への処理。別のMMC0 candidateにもownerがunsigned SHAを個別承認した署名記録がある。

これは署名経路とtrust-chain検証が過去に存在した証拠であり、現在runnerの可用性、今回のboot-container入力、今回のunsigned SHAに対するowner承認を意味しない。保護workflowはbranch/commit/approval SHAに紐付いており、別hashの承認は流用できない。今回unsigned P25が未製造のため、署名器への正規入力もない。署名を起動せず、鍵・署名秘密を調査出力へ表示せず、過去signed artifactを再利用しない。

## 6. ECCCI分離

基本起動版の署名提出判断とは独立する。ECCCIはPhase 8F時点の31/33、残りregister-dump 2 symbolと外部provider 5 symbolのままで、通常final linkはBLOCKED。今回再調査・再buildしていない。この未完成は基本initramfsのhost QEMU handoff合格を取り消さない。

## 7. 残存条件

### 正規製造・署名前に必須

1. Air6対象LKのboot-v2/profile parser、DTB section format/prefix、header field、memory/load address、initramfs方式、container signing envelopeの公式または権威ある適合資料。
2. DTB prefixの合法な出所・使用許諾（または独立作成を許諾された形式仕様）と、owner-controlled reference audit/config。これが揃わない間、既存packerはP25を生成しない。
3. Image/DTB/load rangeの対象board適合性と署名前candidateの独立受入れ。サイズ概算は代替にならない。
4. SGMII source個別provenance/license chain、board power/clock/reset対応根拠。公開/署名対象へ取り込む場合は利用許諾も確定。
5. eMMC rail/PMIC voltage switchを示す正規board資料と、readonly実機確認の承認済み計画。
6. 正常なunsigned P25が成立した後、その完全SHAに対する所有者の明示承認、protected signer workflowの現行可用性確認、署名後の独立RSA-PSS/trust-chain/full-image検証。

### 正規署名後・実機試験前後に必要

- 実機書込み・slot操作・再起動は本報告では許可されていない。署名済みP25のexact SHA承認、復旧経路・readback・rollback計画と実機試験への別個の明示承認が必要。
- MT6990 eMMC、SGMII carrier/実通信、起動後のP44/systemd/SSHの有限試験とUART証跡が必要。QEMU generic virtはこれらを証明しない。

## 8. 実施範囲

既存private artifactのhashとPhase 8F receipts、P25 foundation policy、unsigned packerのfail-closed要件、過去の署名receiptを確認した。新規のサイズ計算のみ実施。ビルド、QEMU、署名、P25生成、実機操作は実施していない。公開repoには本報告とREADMEの非機密追記のみを保存する。
