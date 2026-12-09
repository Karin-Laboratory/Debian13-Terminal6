# Phase 8B：MT6990実験カーネル統合・P44起動準備

## 結果概要

Phase 8Aのprivate exp1成果物を変更せず、別のprivate source copy・`O=.../exp2`で作業した。Linux 6.18.63 ARM64 Imageとmodulesをホストで製造し、NETSYS/Ethernetのobject・module link不整合を解消した。ECCCIはsyscore/DPMAIFの個別source不整合と全object compileを越えたが、外部platform/CCCI utility symbolが残るため最終module link・Image統合は未成立。eMMCのdriverはcompileされるが、候補DTSはMMC無効のままであり、P44 boot用initramfs・P25は作成していない。

実機操作、P25/P26/P43/P44書込み、slot変更、署名、再起動、CCCI start/stop、SIM/NV操作、無線送信は行っていない。

## 基準と製造条件

- Debian13-Terminal6 branch：`codex/cunit-modem-debian13-20261208`
- Phase 8A基準・作業開始commit：`273676d48da149e4e15cdb103c6cc514e70bb2be`
- Linux source commit：`1cdda838e8475edf89b73ff0cc952005dd0b1fa7`
- Linux source archive SHA-256：`81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`
- fixed donor：`13179415360/openwrt-mt6990-lg6851f` commit `a40df9a5afb46716dea799acea69f17480df4d82`
- cross compiler：`aarch64-linux-gnu-gcc 14.2.0`; GNU Make 4.4.1; ARM64; `-j2`
- release：`6.18.63-cunit-mt6990-exp2`
- 実行した主要build：`make O=<private exp2 build> ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j2 Image modules`（exit 0）
- conservative/Ethernet candidate DTB個別生成：exit 0
- private `modules_install`：exit 0
- build receipt、private patch、全binary/module/logはhostのprivate領域に保持し、repositoryには入れていない。

Phase 8Aのexp1 Image/config、source、receiptは変更していない。今回のlocal integration delta SHA-256はprivate receiptに保存した。donor patchの不適用hunkは出力sourceと照合して手動適用し、descriptorの意味を推測するstubは追加していない。

## 判定

| 項目 | 判定 | 根拠 |
|---|---|---|
| MT6990基本kernel | PASS（host build） | ARM64 Imageを生成。MT6990実機起動はNOT_TESTED。 |
| NETSYS/Ethernet | PASS（compile/link） | `mtk_eth_soc.o`、`mtk_eth_path.o`、LynxI PCS object、MediaTek Ethernet composite moduleがcompile/link。 |
| MT7531 / DSA | PASS（compile/link） | `mt7530.ko`、DSA core/tag moduleを生成。switch port / carrierの実動作は未確認。 |
| MT76 / MT7996 | PASS（compile/link） | `mt76`、`mt76-connac-lib`、`mt7996e.ko`、cfg80211、mac80211を生成。RF、firmware配置、calibration、実通信はNOT_TESTED。 |
| PCIe | PASS（compile/link） | MediaTek PCIe Gen3 host/PHY modulesを生成。MT7996の実機bindingは未確認。 |
| MMC/eMMC driver | PASS（compile） | MTK MSDC built-in configとdriverをbuild。Air6候補DTSではMMC controllerをdisabledのままとした。 |
| conservative DTB | PASS（DTCのみ） | compile成功。rootfs boot用board descriptionではない。 |
| Ethernet試験DTB | PASS（DTCのみ） | compile成功。provider、interrupt、clock、SGMIIの実機適合・起動は未検証。 |
| Wi-Fi signed-regdb config | PASS（config） | `CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y`、`CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y`を保持。無線実動作は未試験。 |
| ECCCI source object compile | PASS（対象object） | core/BM/modem/CCIF/ringbuf、FSM、platform、DPMAIF関連objectをcompile。 |
| ECCCI subsystem module link | BLOCKED | composite objectまでは作成したが、33個の外部symbolがkernel/ECCCI Module.symversに存在せず、通常modpostはexit 2。warn-onlyで生成されたdiagnostic `.ko` はprivate source treeから削除し、成果物として扱っていない。 |
| ECCCIの最終Image統合 | BLOCKED | treeにECCCI Kconfig接続がなく、未解決symbol/providerもある。最終`System.map`にCCCI symbolなし。 |
| P44起動準備 | BLOCKED | MMC nodeはdisabled、clock/pinctrl/rail設定が不完全。P44 initramfs、P25は作成していない。 |
| C号機実機試験 | NOT_TESTED | 接続・転送・書込み・起動・modem操作なし。 |

## NETSYS/Ethernet修正

Phase 8Aで失敗した原因をdonor patch seriesに遡り、generic 6.18 NETSYS前提機能とMT6990差分をprivate source copyへ反映した。主な修正は次のとおり。

- QDMA register mapのpage selectorとper-SoC queue count/paging処理を対応させた。
- Phase 8A由来のdescriptor shiftに合わせてfree-queue DMA ring offsetをshift計算へ統一した。
- TX map refactor後に残ったdescriptor参照をstate保有pointerへ揃えた。
- MT7987/XGMAC capabilityとGMAC23 path定義を前提patchに沿って補った。
- MT6990向けregister map、compatible、SGMII/NETSYS差分は既存donor patchを維持した。

対象objectと`mtk_eth.ko`のcompile/linkが成功。MT6990実機のqueue register、descriptor DMA、SGMII、carrier、MT7531 CPU portは未試験であり、host buildをhardware PASSとしない。

## DTS・eMMC・P44

conservative DTBには実測記録のあるcontroller address `0x11230000`とMT6990 compatibleがある一方、nodeはdisabled。SoC DTSIのnodeは`source`/`hclk`の2 clock参照だが、保存済み稼働DT記録は`source`/`hclk`/`axi_clk`/`ahb_clk`の4 clockを示す。clock provider・pinctrl・voltage/rail・CQE policyのsource-level対応が揃っていない。別の`0x11240000` controllerもprobe logではvqmmc supplier未解決と記録されているためdisabledを維持した。

過去のC号機記録にはCQE write timeout、block I/O error、ext4 write failureがある。Phase 8Bでは有効なeMMC nodeやP44 root mount経路を捏造せず、no-CQE candidateのboot成否も推定しなかった。このDTSとImageからP44を起動できるとは主張しない。

## ECCCI/DPMAIF API適合とmodule closure

Linux 6.18.63の`struct syscore`/`syscore_ops`は`void *data`付きcallbackと`register_syscore()`/`unregister_syscore()`を使う。ECCCI旧callbackをcastせずwrapperへ移し、modem probe/removeとDPMAIF probe/removeに対応する登録解除経路を置いた。CCCI modem suspend関数は現source上でHIF suspend/resumeを呼ぶが、`ccci_hif_suspend()`/`ccci_hif_resume()`の実装は現在no-op。DPMAIF suspend/resumeは既存の状態確認・MMIO backup/restoreを維持し、callback context内でのsleep追加はしていない。

`ccci_config.h`が定義するDATA_PLANE_TYPE=3（MT6990 CPE）でcompileすると、`_DPMAIF_GEN98_CODA_` conditionalにより対象PITの`h_bid`が存在し、RX descriptor参照と一致する。構造体へfieldを付け足したり、異世代descriptorを混ぜたりしていない。これはcompile-time構成の根拠であり、実機DPMAIF世代の証明ではない。

強制した既存Makefile module buildは全選択objectと`ccci_md_all.o`/`ccci_ccif.o`/`ccci_dpmaif.o`までcompile/linkした。modpostで未解決だった外部symbol 33個は以下。kernel built-in/module exportにもECCCI module exportにも存在しないため、weak stubで補わず停止した。

- CCCI utility/security/logging: `ccci_dump_write`, `ccci_event_log`, `ccci_get_md_check_hdr_inf`, `ccci_get_md_info_str`, `ccci_init_security`, `ccci_map_phy_addr`, `ccci_sysfs_add_modem`, `ccci_util_mem_dump`, `inject_md_status_event`
- SoC/modem metadata, reserved memory, AMMS: `check_md_type`, `get_legacy_md_type`, `get_md1_md3_resv_smem_info`, `get_md_cache_region_info`, `get_md_drdi_ver_from_lk`, `get_md_img_type`, `get_md_resv_csmem_info`, `get_md_resv_mem_info`, `get_md_resv_phy_cap_size`, `get_md_resv_sib_size`, `get_md_sib_mem_info`, `get_md_smem_cachable_offset`, `get_md_type_from_lk`, `get_modem_is_enabled`, `get_nc_smem_region_info`, `get_smem_amms_pos_size`, `get_wm_bitmap_for_ubin`, `set_modem_support_cap`
- CCMNI / event notification: `ccmni_clr_flush_timer`, `ccmni_ops`, `get_eth_pdu_info`, `wait_time_update_notify`
- register dump / debug integration: `md_dump_register_6980`, `md_io_remap_internal_dump_register`

DonorのGPL表示付き`include/soc/mediatek/emi.h`は関数宣言としてprivate copyに置いたが、実providerは見つからない。donorにあるweak compatibility stubsは採用していない。donorのoptional boot profiler headerはno-opを提供するため取り込まず、`CONFIG_MTPROF`有効時だけinclude/callする形にした。

## Artifact receipt

private artifact hashes（binary payloadは非公開）：

| Artifact | SHA-256 |
|---|---|
| ARM64 `Image` | `efecfc5898a5231918ee734354d9cfaceda791dd777362a948b8425bd8d601ca` |
| conservative DTB | `3f4ea5d27404e2e0d5b4a5a10c09a13c6babef4d2fba24763afcb1218d0dd00c` |
| Ethernet trial DTB | `d16e08925bf025780fdae69471bd5f33453d7140100aed49822fdc2231f1482d` |
| `System.map` | `47d9d92e7c3a3a58011452912d4c23c6a1352c3db49bf92b27ff7ba4bbf651cd` |
| `Module.symvers` | `9d04164379cc06e0b0841c4022ccb59f34ba2fadea829f93b9d91194597c5df7` |
| kernel config | `3d83adeb18d87278dae7297f8f0dfc9ac692ce49d009bb4d5fc068aca1ca5a9d` |

18 kernel modules were installed to the private artifact area; all 18 `.modinfo` vermagic values equal `6.18.63-cunit-mt6990-exp2`. `mtk_eth.ko`, `mt7530.ko`, and `mt7996e.ko` are AArch64 ELF64 modules. ECCCI modules are not among these 18.

## 品質確認

- `Image modules`: PASS、exit 0
- conservative / Ethernet DTB: PASS、DTC compile
- modules_install: PASS、exit 0
- 18 module vermagic: PASS
- `CONFIG_NET_MEDIATEK_SOC=m`, `CONFIG_NET_DSA_MT7530=m`, `CONFIG_MMC_MTK=y`, `CONFIG_EXT4_FS=y`, `CONFIG_KVM=y`: PASS
- signed regdb設定2項目: PASS
- repository test suite: **60 passed** (`python3 -m pytest -q`)
- `pytest -q`単独はcollectionで`ModuleNotFoundError: scripts`、exit 2。project標準の`python3 -m pytest -q`で全件PASS。
- ECCCI normal modpost: FAIL/ BLOCKED（上記33 unresolved）；warn-only outputは診断目的のみで削除済み。
- 新規テスト追加なし。

## 次の実装ゲート

1. unresolved 33 symbolの実装元を持つ互換性確認済みCCCI utility、CCMNI、reserved-memory/AMMS/EMI MPU、register dump providerを確保し、stubなしでECCCI module closureを作る。
2. C号機P25で使われた4 clockとpinctrl/rail設定の再利用可能なsource evidenceを確保し、MT6990 MSDC providerと対応するno-CQE board DTBをhost検証する。
3. ECCCI Kconfig/Kbuild integrationとfinal Image symbol closureを成立させる。
4. root device、P44 initramfs handoff、rollback条件を既存の保護済みP25/P44/slot状態から独立したhost artifactで検証する。
5. 実機投入は以上のhost gate完了後もowner-managedな別承認工程とし、今回の安全境界を緩和しない。

**P44起動可能な完成物、ECCCI統合済みkernel、署名済みboot artifactは今回成立していない。**
