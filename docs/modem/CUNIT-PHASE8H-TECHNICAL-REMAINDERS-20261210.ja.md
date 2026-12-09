# C号機 Phase 8H：残存技術課題の照合結果

更新日：2026-12-10
対象branch：`codex/cunit-modem-debian13-20261208`
基準commit：`e8f93a7c77be439c21956f700ec29141ddb54f50`
範囲：既存private成果物・保存資料・既存source checkoutのホスト側静的照合。実機接続、転送、書込み、再起動、署名実行、CCCI/device node操作、SIM/NV操作、RF送信なし。

## 要約

新たに確定した技術事項は、(1) eMMC候補DTに供給railの根拠がなく、保存FDTのベンダー独自`power-gpio`をLinux候補driverが解釈しないこと、(2) Phase 8F SGMII providerがdonor commit内のファイルとbyte-identicalである一方、既存Ethernet候補DT/driverの接続ではproviderのPHY callbacksをMAC経路から起動する契約を確認できないこと、(3) ECCCIの5不足providerについてdonorにある定義は`[ccci/dummy]`を返すunsupported dummyであり実装として採用できないこと。

既存のprivate成果物には手を加えていない。根拠・権利・SoC結合が不足する実装は公開repoへ追加せず、再ビルドや既成功QEMU試験も行っていない。新規Image/DTB/moduleは製造していない。

## 1. eMMC電源・clock条件

### 確認できた対応

- 公開repoの保存記録[`CUNIT-EMMC-MITIGATION-20261114.ja.md`](../hardware/CUNIT-EMMC-MITIGATION-20261114.ja.md)は、稼働MMC0についてHS400、8-bit、実測clock **189,999,931 Hz**、runtime `cmdq_en=1`を記録している。これはPhase 8E/8F文書の94,999,965 Hz・CQE offという記述と一致しない。元の起動サイクル記録を再確認するまで、Phase 8Fの94,999,965 Hzを確定値として扱わない。
- 保存FDTのMMC0には`source/hclk/axi_clk/ahb_clk`の4 clock、`power-domains`、8-bit/HS400設定、`power-gpio=<... 0x66 ...>`がある。一方、MMC0に`vmmc-supply`/`vqmmc-supply`はない。
- 手元のMTK MSDC候補driverは標準`vmmc`/`vqmmc`を扱うが、`power-gpio`を参照しない。固定regulator `/regulator-falcon-1v8`は保存されたDT inventoryにも現れるがMMC0へ接続されていない。したがって名前や「1v8」だけからeMMC railと結び付ける根拠はない。
- Phase 8F candidateは4 clocks、clock provider、pinctrl、power domain、100 MHz上限、CQE無効（`supports-cqe`なし）を維持する。`vqmmc`/`vmmc`/電圧値は追加しない。過去の1.8 V signal voltageは、電源rail/PMIC出力電圧の証拠ではない。

### 判定と次に必要な資料

**PARTIAL。** 4 clock名/provider・CQE無効の静的構成は照合できるが、供給rail、GPIO 0x66の意味・極性・sequencing、実機candidateのvoltage switchは未確定。必要なのは、該当board revisionの回路図/PMIC rail表、GPIO-to-eMMC power mapping、または`power-gpio`を実装する正規MSDC driver sourceと、それが当該P25/boardに対応する証跡。これを得るまでDTSを変更しない。

## 2. SGMII sourceとMAC/PCS結線

- Phase 8F private sourceの`drivers/phy/mediatek/phy-mtk-mt6990-sgmii.c`は、donor `13179415360/openwrt-mt6990-lg6851f` commit `a40df9a5afb46716dea799acea69f17480df4d82`の同一pathとbyte-identical。両者のSHA-256は`04f5f91f1690e560c37fbeac1865628d2ce385aae71d33cb97f9464a3f4dd055`、長さ10,558 bytes。ファイル先頭は`GPL-2.0-only`だが、Phase 7Dで記録済みのdownstream provenance/権利ゲートは未解除であり、この表示だけで再配布許可・原作者の権利を確定しない。
- driverはSGMII TOP power domain/runtime PM、PLL/SPM syscon、SGMII idに依存し、`.power_on`でPLLを有効化し、`.reset`でTOP power cycle、`.set_mode(PHY_MODE_ETHERNET)`でanalog Gen2 tableを適用する。通常clock/reset controller APIを直接取得する実装ではない。source内のregister sequenceはSDK由来を明記しているため、Air6 board適合・権利確認済みの一次根拠が必要。
- private Ethernet candidateではMAC1が`2500base-x`、Ethernet driverは`mediatek,sgmiisys` syscon phandleからLynxI PCSを作る。一方、SGMII analog PHY providerを`&sgmiisys1`の`phys` propertyに置いている。調査対象のMTK Ethernet driverはこの`phys`を取得せず、`mtk_sgmii_init()`はsyscon regmapをPCSへ渡す。MAC1 nodeにもgeneric PHY consumerの`phys`/`phy-names`はない。従って現候補source同士ではPHY providerの`power_on/reset/set_mode`がPCS/MAC経路から呼ばれる接続を確認できない。DTコンパイルや過去のImage build成功ではこの結合を証明しない。
- `sgmiisys1`側の`phys`をMAC側へ移すだけでは解決と断定できない。Ethernet driverにconsumer APIがなく、vendor MAC/PCS統合の期待契約も未確認である。必要なのは権利確認済みのMT6990 SDK/board-matched MAC+PCS+PHY sourceとDTS binding、またはupstream相当の正式binding/driver実装。ここでは候補コードを改変・公開せず、hardware compile/linkは再実行していない。

### 判定

**PARTIAL / integration BLOCKED。** donor source identityと候補のpower/PLL sequencingは特定できた。source provenance/利用条件、MACからPHY opsへの結線、MAC/PCS/PHYの実機順序・carrierは未解決。実機Ethernet結果はNOT_TESTED。

## 3. ECCCIの残存symbol/provider

Phase 8F記録の31/33解決状態とprivate link logを維持。新たなlinkは行っていない。

### 2 register-dump symbol

- `md_sys1_platform.c`は`_CTRL_PLANE_GEN98_`のelseで`.md_dump_reg = &md_dump_register_6980`を選ぶ。
- `md_cd_io_remap_md_side_register()`は同macro時に`md_io_remap_internal_dump_register(md)`を呼ぶ。
- donorの定義は`platform/ap_md_reg_dump_v1.c`にあり、6980向けregister mapを含む。MT6990向け根拠がなく、MT6990へ流用しない。
- 確認した該当dispatch/call siteに、これらを無効にする独立の正規Kconfig選択肢は見つからなかった。debug symbolをlinkから除くpatchは作成していない。

### 5 external providers

| Symbol | donor内で見つかった候補 | 判定 |
|---|---|---|
| `spm_is_md1_sleep` | `modem_sys1.c`/`ccci_util_dummy.c`の`[ccci/dummy]` unsupported implementation | 実SPM状態取得ではないため不採用 |
| `mt_irq_get_pending` | `ccci_util_dummy.c`のdummyが常に0を返す | IRQ状態APIとして不適格、不採用 |
| `get_sim_switch_type` | `ccci_fsm_ioctl.c`および`ccci_util_dummy.c`のdummyが0を返す | SIM providerの実装根拠なし、不採用 |
| `switch_sim_mode` | 同上、success相当の0を返すdummy | SIM切替動作なし、不採用 |
| `mbim_start_xmit` | `port_net.c`/`ccci_util_dummy.c`の`[ccci/dummy]` implementation | packet transmitを行わず不採用 |

これらの有効定義は`CCCI_KMODULE_ENABLE`下のunsupported dummy、またはweak dummyであり、正常実装と同等ではない。従ってPhase 8E/8Fの5 unresolved providerを解消したものとは数えない。実動作provider（SPM/IRQ/SIM/MBIM）を持つ権利確認済み・MT6990対応source/APIが必要。weak/stubやwarning-only、未解決symbol無視によるlink成功は行わない。

**判定：31/33維持、追加解決0。外部provider 5件残存、ECCCI final link BLOCKED。**

## 4. 正式Air6/LK boot仕様の回収先

SoftBankの公開Air Terminal 6製品情報と発売資料は製品/通信仕様を示すが、LK boot containerのload layout、initramfs配置、容量上限、署名 profile、承認済みpackerや開発資格を示す資料ではない。[製品仕様](https://www.softbank.jp/internet/air/air6/)・[発売資料](https://www.softbank.jp/corp/news/press/sbkk/2024/20240912_01/?sbpr=info)。公開資料だけでAir6のAndroid boot v2適合性や新候補受入れを推定しない。

次の照会先はSoftBank Air Terminal 6の法人/技術サポート窓口（製品開発元/OEMへ転送可能な窓口）。所有者・保有個体・目的を明示し、以下の正式資料と権限を依頼する。

1. Air6対象HW revision/LK buildのboot image format/profile、kernel/DTB/initramfsの格納方式、alignment/load address、最大サイズ。
2. 当該profileに対応する正規pack/verifyツールと利用資格・配布条件、受入れ用検査手順。
3. 起動署名scheme、署名対象範囲、trust chain/certificate、対象機器向け署名権限、hash単位の提出・承認手続き。
4. 開発・復旧用機器/手順、rollback条件、および当該候補の機種適合審査を行う窓口。

今回は照会を送信していない。署名可否の再判定も行わない。正規資料と権限を取得できるまでboot仕様/製造適合はBLOCKEDのまま。

## 5. 実施結果と次ゲート

| 課題 | 結果 |
|---|---|
| eMMC clock/provider/CQE | 静的照合済み。rail/GPIO・1.8 Vの供給元はBLOCKED。DTS変更なし |
| SGMII provenance | donor commitとbyte identity/hashを特定。利用条件/board適合性BLOCKED |
| SGMII MAC/PCS/PHY | PHY callback consumer結線を候補から確認できず。統合BLOCKED |
| ECCCI register dumps | 2件ともMT6980固定実装依存。新規解決0 |
| ECCCI providers | 5件とも実動作providerなし。新規解決0、final link BLOCKED |
| Air6/LK仕様 | 公開製品資料はboot profileを含まず。正式照会資料を列挙 |
| 新規build/test | なし。Phase 8Fの既存build/QEMU証跡は再利用し、再実行なし |
| 実機操作 | NOT_TESTED、実施なし |

次の実装を可能にする最小ゲートは、(a) MMC0電源GPIO/railを示すboard schematicまたは正規driver、(b) MT6990 SGMIIの再利用・改変権とMAC/PCS/PHY bindingを含む権利確認済みsource、(c) ECCCI 5 providerの実実装とMT6990 API source、(d) Air6/LK正式boot profile・承認済みtool/署名権限である。これらなしにコードやDT値を推測追加しない。
