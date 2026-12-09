# C号機 Phase 8I：eMMC・SGMII実装課題の対応

更新日：2026-12-10  
対象branch：`codex/cunit-modem-debian13-20261208`  
開始commit：`d693180a03eda0a5e075f0bf99c3d4271eb6c6f0`  
範囲：ホスト上の候補source/DTS変更とprivate複製でのcompile/link確認。実機接続、転送、書込み、再起動、起動署名、modem操作、SIM/NV操作、無線送信なし。

## 要約

- **eMMC電源制御：変更なし。** 候補MSDC driverは標準MMC regulator APIを既に使う。保存DTの独自`power-gpio`だけではrail、極性、投入順序を確定できず、誤った電源記述を加えるより供給情報待ちとした。
- **SGMII：標準generic-PHY接続を追加。** MediaTek Ethernet MACが各MAC nodeの`serdes` PHYを取得し、netdev open/stopでinit/power lifecycleを管理し、phylink `mac_prepare`からinterface modeを設定するpatchを作成した。試験用DTSではPHY consumerを`sgmiisys1`から`gmac1`へ移した。
- private複製で`mtk_eth.ko`のfull `make modules` linkとEthernet試験DTB compileに成功した。新規Imageは製造していない。権利・SoC/board適合性・実機動作は未確定。
- ECCCIは既知の31/33状態を保持し、依頼どおり追加調査・dummy導入・再linkを行っていない。

## 1. eMMC/MSDCの電源制御

Linux v6.18.63候補のMediaTek MSDC hostは`mmc_regulator_get_supply()`でMMC coreの`vmmc`/`vqmmc`供給を取得し、標準regulator helper経由でOCR/信号電圧を扱う。従ってhost driverに独自の`power-gpio`解釈を足す必要性は確認できなかった。一般的なboard実装では、電源スイッチGPIOを根拠のあるregulator provider（例：fixed regulator）として記述し、MMC consumerの`supply`へ接続する設計が適切である。GPIO descriptorやregulator frameworkを使う場合も、極性・rail・電源順序のboard事実は別途必要となる。

保存DTのMMC0にはvendor固有`power-gpio`がある一方、MMC0の`vmmc-supply`/`vqmmc-supply`結線は確認できない。GPIO番号だけから意味や極性を推定できず、保存された1.8 V signal情報も電源railの電圧を示さない。従ってDTS/driverの変更および擬似的な電源lifecycleテストは行わなかった。合成providerを作っても実際のrail・sequence契約を検証したことにならないためである。

**判定：PARTIAL。** 標準APIの適用先は確認できたが、board-level supply mappingは未解決。必要な根拠は対象revisionの回路図/PMIC rail表、power GPIO mapping、または当該board対応が示された正式MSDC実装。

参照：Linux [`mtk-sd.c` v6.18.63](https://github.com/gregkh/linux/blob/v6.18.63/drivers/mmc/host/mtk-sd.c)、[MMC regulator helpers](https://docs.kernel.org/6.18/driver-api/mmc/mmc-tools.html)、[GPIO descriptor consumer interface](https://docs.kernel.org/6.18/driver-api/gpio/consumer.html)、[regulator framework](https://docs.kernel.org/6.18/power/regulator/overview.html)。

## 2. SGMII generic PHY接続

既存候補ではPHY providerの`phys`を`sgmiisys1`に置いていたが、MTK Ethernet MAC driverはそのnodeからgeneric PHYを取得しない。MAC側にPHY consumerもなかったため、providerのinit/power/mode callbacksを起動する経路が欠けていた。

追加patch `kernel/patches/0003-mtk-ethernet-generic-serdes-phy.patch` は、MACの各port nodeから`devm_of_phy_optional_get(..., "serdes")`で任意PHYを取得し、次を実装する。

- netdev open時に`phy_init()`、`phy_power_on()`を実施し、失敗時は取得済み段階を逆順で解放
- phylink `mac_prepare`でSGMII/1000BASE-X/2500BASE-Xのinterface modeを`phy_set_mode_ext(..., PHY_MODE_ETHERNET, ...)`へ渡す
- stop時に`phy_power_off()`、`phy_exit()`を行う
- optional PHYがない既存構成の動作は維持

Ethernet試験DTSでは`phys`と`phy-names = "serdes"`を`&gmac1`に置いた。MT6990固有register操作は追加していない。PHY自身の供給元・利用条件・Air6 boardへの適合性は別途未確認であり、このgeneric glueだけでPHYのclock/reset/PLL順序やlink成立を保証するものではない。

参照：Linux v6.18.63 [phylink API](https://docs.kernel.org/6.18/networking/kapi.html)、[Generic PHY framework](https://docs.kernel.org/6.18/driver-api/phy/phy.html)、[MediaTek Ethernet driver](https://github.com/gregkh/linux/blob/v6.18.63/drivers/net/ethernet/mediatek/)。

## 3. ビルド・検証結果

| 検証 | 結果 | 詳細 |
|---|---|---|
| patch適用性 | PASS | pristine v6.18.63 `mtk_eth_soc.c/.h`に対する`patch --dry-run`成功。patch SHA-256 `6f36c86054eb00a1d0a9d0ec3f5df2c29f6c17626cfd647f72d1aab50625d5e5` |
| downstream Ethernet object | PASS | Phase8F sourceの独立複製でcompile。`mtk_eth_soc.o` SHA-256 `41b568b716758608c4b7373c633c8705ef7e821016c5457e27b0cf88534b8a2f` |
| module compile/link | PASS | 複製build treeでfull `make modules -j2`成功、`mtk_eth.ko` SHA-256 `e5313fc96c6751ecadf175b54c4cf64af35f854b6a919fa0645744f156ca0671`、1,430,304 bytes。Kbuild modpostを含む |
| DTS compile | PASS | Ethernet試験DTB SHA-256 `8f44c3c3d1786689727e80923043214d5d18c7d1f82075050e9194db0633ae70` |
| pristine upstream単体object | PASS | v6.18.63の素のEthernet C/Hにpatchを適用したobject compileは成功 |
| pristine upstream全module link | NOT_TESTED | downstream vendor treeへupstream C/Hだけを混ぜた検証では別の既存vendor構造体差異が出たため、これは一貫したupstream treeのfull link証拠ではない。正式なclean upstream tree一式でのmodule linkは未実施 |
| runtime lifecycle / hardware link | NOT_TESTED | 実PHY/provider・MAC・boardでのprobe/open/close/link/carrier試験なし |
| 新規kernel Image | NOT_BUILT | 署名・hardware受入れへ進める条件が揃っていないため製造せず |

ビルドは`/home/masataka/private/cunit-phase8i-20261210/`内のPhase8F source/build複製で実施し、Phase8F原本を変更していない。`modinfo`は環境に存在せず使用できなかった。full Kbuild module linkは成功している。ここでのcompile/link成功は実機互換性の証明ではない。

## 4. ECCCI

31/33 symbol解決済みという既存状態を保持。残存providerの実装元に新しい証拠がないため、今回の作業は保留した。既知dummyの再調査・導入、ECCCI再linkは行っていない。

## 5. 変更ファイル

- `kernel/mt6990-air-terminal-6-ethernet-test.dts`
- `kernel/patches/0003-mtk-ethernet-generic-serdes-phy.patch`
- `docs/modem/CUNIT-PHASE8I-MMC-SGMII-IMPLEMENTATION-20261210.ja.md`

## 6. 次に必要なhardware固有条件

1. MMC0 eMMC railとGPIO mapping、active polarity、sequencingを示すAir6 board資料または正式driver。
2. SGMII PHY sourceの利用権と対象board適合性を確認できる資料、MAC/PCS/PHYの正式bindingとclock/reset契約。
3. MT6990実機上でのPHY lifecycle、PCS mode、carrierとEthernet管理経路の検証。今回の禁止境界内では未実施。

この結果だけをもって起動候補、boot image、署名準備完了とは扱わない。
