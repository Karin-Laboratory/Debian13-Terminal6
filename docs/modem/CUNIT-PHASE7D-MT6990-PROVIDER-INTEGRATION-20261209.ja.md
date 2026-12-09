# Phase 7D — MT6990 provider・Ethernet・Wi-Fi・ECCCI統合結果

## 実施範囲と保護

対象branch `codex/cunit-modem-debian13-20261208` の開始HEADは `edf9617f26099d86ad33856a5642632f1d1b2bf9`、開始時worktreeはcleanだった。Phase 7Cのrun-03成果物とconfig SHA-256 `68c72f5a85c1a4b56a2a2086484d5b846a11f9b44e77d699d813d8b277bacfa8` はprivate領域に保持し、本作業で変更していない。Phase 7A/7C成果物の再ビルド・上書きはしていない。

対象はhost source・既存ローカルsource checkout・文書のみ。C号機への接続、転送、device node操作、flash、再起動、CCCI、SIM、NV/EEPROM、modem、RF操作は実施していない。P25署名、initramfs、device用bundleも作成していない。

## 新たに特定したprovider実装候補

読み取り専用のlocal source checkout `/home/masataka/projects/sbat6d-test27-donor-source` は `13179415360/openwrt-mt6990-lg6851f` commit `a40df9a5afb46716dea799acea69f17480df4d82` だった。ここにはclock provider、MT69xx pinctrl/EINT、SCPSYS、MT6990 MSDC、NETSYS/Ethernet/SGMII/PCS、PCIeの複数patchがあり、Phase 7Cまでに認識していたDTSI/ECCCIだけでなく、MT6990周辺providerの具体的な移植候補を得た。

主な候補のpatch SHA-256:

| 領域 | donor path | SHA-256 | 判定 |
|---|---|---|---|
| Clock | `target/linux/mediatek/patches-6.18/970-clk-mediatek-mt6990-basic-clock-providers.patch` | `2d16e10de757150b4a135b30f7e98789e1ef17fae4547d3c8789a6d2728d438f` | RIGHTS_BLOCKED |
| Pinctrl/EINT | `.../0521-pinctrl-mediatek-add-mt69xx-provider.patch` | `19da4b9ff009760b2ff7b8200bdc8da0574979daa645e4f1a3650d6816dd5ab3` | RIGHTS_BLOCKED |
| SCPSYS | `.../999-956-mt6990-scpsys-always-on-provider.patch` | `5b423c97116e06744cfe269b6287b21678e3e54184842d076d64f5f643e38e61` | RIGHTS_BLOCKED |
| Ethernet MAC | `.../972-net-ethernet-mediatek-add-mt6990-support.patch` | `490c08494b0bdb6db7e3d2334b47e42c8c1ed1d433a8c734843bcfa8ee954f7c` | RIGHTS_BLOCKED |
| SGMII PHY | `.../973-phy-mediatek-add-mt6990-sgmii.patch` | `8cfc76f8aa776a3439622cac1ee4b41352eae95567359990171ffa4b444fc521` | RIGHTS_BLOCKED |
| PCIe host | `.../999-964-pci-mediatek-gen3-add-mt6990-support.patch` | `d01500a8b05842a8ea142013a74c749cfbd2bcf892dc0008d2614fc65c762ef0` | RIGHTS_BLOCKED |

これらはdonor内のdownstream patchであり、MT6990 SDK/vendor kernelの挙動・register値を移植する説明を含む。公開Git上に置かれていることや一部のGPL宣言だけでは原著作者の権利・再許諾権限、完全なkernel親sourceへの適用性、Air6/C号機への適合性を独立確認できない。したがってpatchを対象repositoryへコピー、適用、compileしていない。実装可能な技術資産を特定したが、rights clearanceを代替したものではない。

## pinned upstream v6.18.63とのDTS/provider照合

比較対象はPhase 7Cで署名確認したkernel.org Linux v6.18.63 source archive SHA-256 `81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`。Phase 7C private source treeにあったSoC DTSIのhashは `bb6f828fcde92e7b1ca4e3d9533536d315c1c55caa6e85fadd4bc75878a11750` で、これはdonor由来のbuild inputであり、upstream archiveそのものではない。board DTSのtracked SHA-256はconservative `48df0dd5235a0707321d9b1e91e51a91d2d83e79f326fcf23d74831d8db48a33`、Ethernet candidate `498e286711b023568bd99e854abf5b20cf89a5d7bc3924d6c027c59eff78e8af`。

詳細は[provider matrix](CUNIT-PHASE7D-PROVIDER-MATRIX.tsv)に記録した。主要判定:

- Generic ARM64/PSCI/GIC/architected timerはupstream providerがある。MTK timerとUARTは既存SoC互換fallbackに一致するが、MT6990固有clock・pin設定との結合は未確認でPARTIAL。
- MT6990 topckgen、apmixedsys、VLP clock、reset、pinctrl/EINT、SCPSYS、MSDC、NETSYS/MAC、SGMII analog PHY、PCIe host/PHYのMT6990実装/matchはpinned v6.18.63にない。対応DTS nodeの実装はMISSING。
- conservative DTSはUARTだけを明示的に有効化し、eMMC、Ethernet、PCIe、USB等を無効に保つ。これは安全なcompile candidateだが、eMMCが無効かつclock/pinctrl provider未解決なのでP44を起動できるboard DTSではない。
- Ethernet test DTSはMAC1/NETSYS/SGMII1経路を有効にする一方、NETSYS MAC、PCS/analog PHY、SoC clock/reset/power providerは未実装。したがってDTC成功はbind/compile/runtime成功を意味しない。既知のcarrier待ち問題とSGMII init orderは回帰要件として維持。
- MT7531 DSA driverとMT76/MT7996 codeはPhase 7Cでcompile済みだが、MT6990 MACからPCIe hostへの接続は成立していない。Wi-Fi control/data path統合はPARTIAL。`CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y`および`CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y`を維持。
- USB host関連nodeは無効のまま。CCCI/ECCCIはupstream sourceに存在せず、donor 98-file treeのrights/dependency gatesも未解決。

## コンパイルと試験

本Phaseでは新たなMT6990 provider sourceを統合していないため、MT6990固有provider object、Ethernet NETSYS/SGMII object、ECCCI objectをcompile/linkしたとは報告しない。Phase 7CのMTK Ethernet/DSA/PCS、PCIe、MT76/MT7996一般driver build結果はupstream object compile evidenceとして維持するが、Phase 7Dでの再実行やMT6990対応の証拠には数えない。新規Image/modulesも生成していない。

追加guard 3件を含む`python3 -m unittest discover -s tests -v`は48/48 PASS、`python3 scripts/test_hardware_tools.py -v`は3/3 PASS、Phase 7A kernel reproducibility suiteは一時venvのpytest 9.2.0で9/9 PASS。合計60 checks PASS（従来57 + 新規3）。最初のpytest確認はsystem Pythonにpytestがなくexit 1 (`No module named pytest`)。pytestは`/tmp/cunit-phase7d-test-venv`だけに導入し、repository依存関係は変更していない。`git diff --check`と変更Pythonの`py_compile`も別途実施する。

## 判定と次に必要な資産

| 項目 | 判定 |
|---|---|
| MT6990 clock/reset | BLOCKED |
| power domain | BLOCKED |
| pinctrl | BLOCKED |
| UART/eMMC | PARTIAL / BLOCKED（UART fallback候補のみ、eMMC providerなし） |
| NETSYS/SGMII | BLOCKED |
| MT7531/DSA | PARTIAL |
| PCIe host | BLOCKED |
| MT7996統合 | PARTIAL |
| ECCCI権利確認 | BLOCKED |
| ECCCI依存closure | BLOCKED |
| ECCCI object build | BLOCKED |
| Image/modules build | Phase 7C baseline PASS維持、Phase 7D更新build NOT_TESTED |
| 自動テスト | PASS（60/60: unittest 48 + hardware-tools 3 + reproducibility 9） |
| P25署名 / 実機 | NOT_EXECUTED / NOT_TESTED |

次の技術ゲートは、MT6990 SDK-derived patchの権利者・元source/親kernel・再許諾可否を独立に確認したうえで、対象Linux v6.18.63へのpatch適用性と、各register/resourceの一次資料を照合すること。特にclock/reset/pinctrl/SCPSYS/MSDCを依存順に解決し、その後にNETSYS/SGMIIおよびPCIe/PHYをobject buildする。CCCIは独立して98-file originと不足依存closureを解決し、Air6 board resource/APIを結合するまで実装済み扱いしない。
