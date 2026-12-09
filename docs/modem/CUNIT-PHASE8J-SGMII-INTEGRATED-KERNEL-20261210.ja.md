# C号機 Phase 8J：SGMII修正版の統合製造

更新日：2026-12-10  
対象branch：`codex/cunit-modem-debian13-20261208`  
基準commit：`2397d6c93fe7c6634fba3431700099dfcd3c4ebc`  
範囲：Phase 8F private source/config/initramfs/P44環境を複製し、Phase 8I generic-PHY consumerを統合したホスト製造と合成検証。実機操作、起動署名なし。

## 結果

- **SGMII consumer統合：PASS（compile/static contract）。** 各MAC nodeから`serdes` generic PHYをoptional取得し、`ndo_open`で`phy_init()`→`phy_power_on()`、phylink `mac_prepare`から`phy_set_mode_ext()`、`ndo_stop`で`phy_power_off()`→`phy_exit()`を呼ぶ。取得・init・power・DMA start・mode設定のエラーは戻り値として伝播し、PHY init後のopen失敗ではcleanupする。netdev coreのopen/stop lifecycleの下でPHYを1回ずつ扱う設計であり、同一open経路内の二重呼出しはない。
- **実機SGMII動作：NOT_TESTED。** probe/remove、実PHY電源、PCS link/carrierはホストのcompile/static testでは実行していない。generic PHY providerはPhase 8F由来のMT6990 vendor sequenceを保持し、`.power_off()`はvalidatedなshutdown sequenceがないためno-op。source provenance/利用条件とboard適合性も未確定。従って本成果は非公開の実験候補で、起動署名提出可能・実機適合とは判定しない。
- **新release統合kernel製造：PASS（host build）。** ARM64 Image、対象DTB群、全21 modules、Module.symvers、System.map、config、initramfsをPhase 8J専用領域に生成。Phase 8F/8Iの既存artifactは上書きしていない。
- **P44 readonly handoff：PASS（QEMU generic virt）。** 新Image内蔵initramfsがGPT rootfs_data partition 44（virtio `/dev/vda44`）を`ro,noload` mountし、systemd PID1がemergency targetへ到達。P44 test imageはreadonly接続し、試験前後SHA-256は一致。QEMUは20秒timeoutで終了コード124（handoff後に想定どおり停止）。MT6990実機の起動検証ではない。
- **ECCCI：既知31/33を保持。** 追加provider情報がなく、新規linkは行っていない。

## 1. SGMII実装と試験

Phase 8I patchとEthernet試験DTSをPhase 8F由来のprivate build treeへ統合した。P44用Ethernet DTSも別のprivate build inputとしてMAC consumerに`phys = <&air6_sgmii_phy1>`、`phy-names = "serdes"`を設定し、`sgmiisys1` nodeにはgeneric PHY consumerを置かない形で生成した。

追加した`tests/test_phase8j_sgmii_lifecycle.py`は5件の静的契約試験で、次を検査する。

- optional PHY取得とprobe error propagation
- open時のinit/power順序、DMA start前の電源準備、失敗rollback
- stop時のpoweroff/exit、phylink mode設定とerror return
- MAC nodeとDTS consumerの結線
- generic glueにSoC固有register書込みが混入していないこと

5件すべてPASS。これはkernel runtimeのprobe/remove/open/stopをmock実行するKUnit試験ではなく、実機carrierや電気的動作も検証しない。全repository unittestも実行し、**53件PASS**（新規5件を含む）。

## 2. 統合製造条件と成果物

- kernel release：`6.18.63-cunit-mt6990-exp3-sgmii8j`
- build：`ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j2 Image modules dtbs`。CPU 2個に合わせて並列度2。toolchainはGCC 14.2.0 / GNU ld 2.44。
- full Kbuild link/modpostと`modules_install`成功。`.ko` 21個すべての`.modinfo` vermagicが新releaseに一致し、`modules.dep`の全21行・参照先を検証。
- `CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y`、`CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y`を維持。
- MMC core、MMC block、MTK MSDC、ext4はbuilt-inであり、early root handoffはinitramfs内moduleに依存しない。全21のloadable modulesは新release directoryとしてP44用module overlayに配置。
- QEMUはgeneric `virt` machine、virtio block、`-nic none`、host device/network passthroughなし。外部試験diskはreadonly。Phase 8F同様、候補Air6 DTBをQEMUへ渡していない。

### 成果物とSHA-256

すべて `/home/masataka/private/cunit-phase8j-20261210/artifacts/exp3-sgmii8j/` に保存。module install overlayは`/home/masataka/private/cunit-phase8j-20261210/p44-modules-overlay/lib/modules/6.18.63-cunit-mt6990-exp3-sgmii8j/`。

| 成果物 | bytes | SHA-256 |
|---|---:|---|
| Image | 21,117,440 | `cf21cc54c1250e336fa9ee196e3a09fa0518effb868b7403f247c61204e7df78` |
| P44 Ethernet candidate DTB | 10,462 | `56f6dda296c33749fc7307515912252752d102d63f09aefda40337c7e59ddffc` |
| P44 candidate DTB | 9,443 | `8ab0d63433ad70277751219fb7cc9bcd36332a77b1271836bd3519081fc1a535` |
| conservative Air6 DTB | 8,716 | `3f4ea5d27404e2e0d5b4a5a10c09a13c6babef4d2fba24763afcb1218d0dd00c` |
| Ethernet test DTB | 9,336 | `8f44c3c3d1786689727e80923043214d5d18c7d1f82075050e9194db0633ae70` |
| initramfs cpio.gz (reproducible gzip wrapper) | 330,187 | `181e6f2b1635db2d378a696b9764647568b7ae40d7054cacf2641b21c2c87e2d` |
| Module.symvers | 669,757 | `f9f941ecaa3a467c16d633a53586b30f9ce234b98049b1f7b6fc00f61b1b2d72` |
| System.map | 3,507,498 | `124f8d272cc4c78821c73b702005e8d6b59d3eb2fafa406146ba3eed6f85329c` |
| kernel.config | 166,570 | `a0b2e50a9d2cb89b58aa2215a9e1adb21b2b80fdade0acc3667fdb49981e09fb` |

P44 Ethernet DTBは10,462 bytes。initramfs raw cpio SHA-256は`054ed849025237a2f8e9dc0c1f914441b2727db14a4badfe5e2b7e3ed489e079`。module treeは21 `.ko`、35 regular files、16 MiB。個別hashは`SHA256SUMS`と`artifact-manifest.json`、P44 module overlay hash一覧は`/home/masataka/private/cunit-phase8j-20261210/p44-modules-overlay.SHA256SUMS`に記録した。

QEMU log：`/home/masataka/private/cunit-phase8j-20261210/logs/qemu-embedded-p44-ro.log`。exit 124は有限timeoutによる停止であり、試験のhandoff失敗ではない。P44 test imageのSHA-256は試験前後とも`3148a980ac36aee94729284ffc117f3c4024b356984c3e4b12d18c8c08ec643f`。

## 3. 残存条件と判定境界

1. **SGMII:** PHY providerの再利用・改変権、board revision適合性、shared PLL/genpd/PCS順序の正式根拠が残る。generic callbackの静的統合・link成功だけではこれらを解消しない。
2. **eMMC:** rail、power GPIOの意味/極性/投入順序に新しい根拠はなく、設定を追加していない。
3. **P44:** 21 modulesのinstall-ready overlayを製造したが、実P44へは適用していない。Wi-Fi firmware/regulatory payloadを別途このoverlayへ複製していない。署名済みregdb検証configは維持。
4. **ECCCI:** 31/33のまま。
5. **boot/実機:** 新Image/DTBは未署名・未投入。OEM boot仕様、権利確認、実機保護ゲートを維持。C号機試験は未実施。

## 4. 変更ファイル

- `tests/test_phase8j_sgmii_lifecycle.py`
- `docs/modem/CUNIT-PHASE8J-SGMII-INTEGRATED-KERNEL-20261210.ja.md`

Phase 8Iのkernel patch/DTSは前commitから継承し、Phase 8Jでは変更していない。生成kernel、DTB、modules、P44 test imageはprivate領域のみ。
