# C号機 Phase 9B：Phase 8J unsigned P25製造

更新日: 2026-12-10
開始branch: `codex/cunit-modem-debian13-20261208`
開始HEAD: `6fdf417307e00e17bc6a88d5c574a043d34c4383`

## 結論

Phase 8JのImage、P44 Ethernet candidate DTBと組込みinitramfsから、32 MiBの未署名boot-v2形式P25をprivate領域に作成した。packer receiptと別実装の全量readback verifierが同じSHA-256を返し、container構造検証はPASS。

**この結果はAir6 LK受入れ、C号機での起動、署名権限・承認を証明しない。** 署名器の起動・署名生成、C号機への接続・書込み・再起動は実施していない。

| 項目 | 判定 | 根拠 |
|---|---|---|
| unsigned P25製造 | PASS | 33,554,432 bytes。SHA-256 `9934ba387c14e8d5f033cee7cdef15afd536498cc3c8556c968950f04e49f9b1` |
| container構造・独立readback | PASS | Android boot-v2 header v2、2,048-byte page、section境界/padding/boot ID/32 MiB全量を独立検証 |
| Image/DTB結合 | PASS（構造） | gzip展開後Image、DTB、fresh 64-byte AOSP tableを全量比較 |
| embedded initramfs結合 | PASS（host静的検証） | `usr/initramfs_data.o` section、vmlinux symbols/section、Image内一意payload、展開後CPIOが一致 |
| P44 modules/service統合 | PARTIAL | Phase 8Jの35-file module overlayと21 modulesは既存receiptで一致。P44複製へ実適用・service起動確認はしていない |
| eMMC/SGMII実機適合 | NOT_TESTED | hardware probe、carrier、実機P44 handoffなし |
| 署名承認 | NOT_DONE | 署名工程は今回対象外。exact SHAへの別承認が必要 |
| 実機試験 | NOT_TESTED | 実機操作なし |

## 再現した公開製造手順

正本は[`openwrt-terminal-6`固定commit `86d875801e420ce970fdb62e5942b490dec21252`](https://github.com/Karin-Laboratory/openwrt-terminal-6/tree/86d875801e420ce970fdb62e5942b490dec21252)。確認した資料・実装は `docs/P25-UNSIGNED-BOOT-V2-MANUFACTURE.md`、`scripts/manufacture-public-openwrt-p25-from-debian14.sh`、`tools/boot/make_p25_dtb_table.py`、`tools/boot/pack_p25_unsigned_v2.py`、`tools/boot/verify_p25_independent.py`、`tools/boot/verify_kernel_initramfs.py`。profileは[`Debian13-Terminal6` commit `e05811f8d4d3ee2606f44f27218ef59132a39a5f`](https://github.com/Karin-Laboratory/Debian13-Terminal6/tree/e05811f8d4d3ee2606f44f27218ef59132a39a5f)の`configs/public-air6-boot-v2-profile.json`。

製造スクリプト全体は実行していない。これはP26製造とkernel buildを含むためである。今回の範囲では既存Phase 8J kernel payloadを再buildせず、同スクリプト内で確認できるP25工程だけを実行した。

1. Phase 8J原本のImage、DTB、initramfsと既存SHA256SUMSを照合。46項目すべて一致。
2. Imageを`gzip -n -9`で包み、展開結果が原本Imageと一致することをpackerと独立検証器で確認。
3. `kernel_embedded`形式に従い空の外部ramdiskを作成。
4. 今回の10,462-byte DTBからAOSP形式の64-byte tableを新規生成。古いDTB用prefixは流用していない。
5. Debian固定profileのheader version/page size/name/OS version/load addressesを、過去C号機signed P25の実headerと照合。すべて一致。cmdlineは過去C号機P25の観測値`console=ttyS0,115200n8 earlycon keep_bootcon ignore_loglevel loglevel=8 root=PARTLABEL=rootfs_data rootfstype=ext4 rootwait rw`を採用した。固定OpenWrt製造スクリプトのP26/OpenWrt initramfs向けcmdlineとは異なるため、その差をprofile比較receiptに記録した。Phase 8J initramfsは`/init`でP44を`ro,noload` mountする設計であり、これもhost QEMU証跡の範囲である。
6. 既存packerでP25を作り、独立readback verifierで全量検証。

### initramfs verifierの圧縮方式差

Phase 8Jの`.config`は`CONFIG_INITRAMFS_COMPRESSION_GZIP=y`。固定commitの`verify_kernel_initramfs.py`は`xz`と`none`だけを受け付ける。既定`xz`を指定した未変更版は`INITRAMFS_LINK_VERIFY_FAIL_XZ_DECODE`で停止した。これは実payloadの不一致ではなく、検証器がPhase 8Jのgzip圧縮を扱えないことを示す。

そこでprivate作業領域に限り、固定版検証器をコピーして圧縮decode分岐とCLI choiceにgzipを追加した。ELF section検査、vmlinux内symbols/section検査、CPIO一致、ARM64 Image確認、Image内payload一意性、外部gzip Image一致など他のfail-closed検査は維持した。gzip対応版は`usr/initramfs_data.o`の`.init.ramfs`を展開し、Phase 8JのCPIO bytesとSHA-256が一致し、vmlinux/imageへリンクされたpayloadも同一と判定した。ソース用検証器を無条件PASSへ変更していない。このprivate helperとそのhashはprivate receiptに保存した。

## 入力・出力hash

| 対象 | bytes | SHA-256 |
|---|---:|---|
| Phase 8J Image | 21,117,440 | `cf21cc54c1250e336fa9ee196e3a09fa0518effb868b7403f247c61204e7df78` |
| Phase 8J P44 Ethernet candidate DTB | 10,462 | `56f6dda296c33749fc7307515912252752d102d63f09aefda40337c7e59ddffc` |
| Phase 8J compressed initramfs archive | 330,187 | `181e6f2b1635db2d378a696b9764647568b7ae40d7054cacf2641b21c2c87e2d` |
| unpacked CPIO | 778,752 | `054ed849025237a2f8e9dc0c1f914441b2727db14a4badfe5e2b7e3ed489e079` |
| P25 kernel section `Image.gz` | 9,223,051 | `36d7e670b1fd31e372e988a430fa81f58816eb0c6ae61ce6756506bff41d673c` |
| fresh AOSP DT table | 64 | `fbac258144b39b1ada335a1f88278b32b711fd3dc50ae8e5a406e9eca6a43906` |
| P25 DTB section (table + FDT) | 10,526 | `16744302f448702373c39a3fe46d1e9096b6e0303dbb2e1d3bedf3f19ce7adda` |
| unsigned P25 | 33,554,432 | `9934ba387c14e8d5f033cee7cdef15afd536498cc3c8556c968950f04e49f9b1` |

Packer receiptは`UNSIGNED_P25_PRE_SIGNING_ONLY`、independent verifierは`UNSIGNED_V2_BYTE_LAYOUT_ONLY`を示す。両方ともAir6 boot/signingを明示的に未証明としている。

## 試験と既存成果との関係

- `tests.test_make_p25_dtb_table`と`tests.test_pack_p25_unsigned_v2`: 24 tests PASS（固定OpenWrt commit、合成fixture）。
- Phase 8Jの`SHA256SUMS`: 46/46 PASS。
- 21 modulesの`.modinfo`を`readelf`で確認し、全moduleのvermagic releaseが`6.18.63-cunit-mt6990-exp3-sgmii8j`であることをPASS。`modinfo` commandはhostに未導入だが、別のELF検査で確認した。35-file P44 overlayとの一致は既存Phase 8J receiptを継承。今回、P44複製へ書込みしていない。
- QEMU root handoffは既存Phase 8J証跡を参照し、再実行していない。
- `modinfo`はこのhostに未導入（`xargs: modinfo: No such file or directory`）。代わりに`readelf -p .modinfo`で21 modulesのreleaseを確認した。

## 保存・製造実行環境

全生成物、profile、public toolsのコピー、producer receipt、独立readback log、source/input hash、検証記録をアクセス制限された`/home/masataka/private/cunit-phase9b-20261210/`に保存した。private rootはmode `0700`。Phase 8J原本と永久archiveは変更していない。公開Gitにはbinary、private P25、P44複製、個体データ、鍵を含めない。

製造host: `agent-101-vm` / Debian x86_64、Python 3.13.5、gzip 1.13。kernel Imageは再buildしていない。

## 未解決ゲート

- P25が対象Air6 LKに受理されるか、実機起動するかは未確認。公開AOSP table構造を生成できたことはLK parser互換性の証明ではない。
- eMMC rail/GPIO/投入順、SGMII carrier/DMA、管理LAN、P44実環境のservice適合は未確認。
- P44 modules overlayは実P44にもPhase 9B host cloneにも適用していない。
- このunsigned P25の完全SHAに対する所有者の個別署名承認、正規署名工程、署名後readback/検証、実機投入は別ゲート。
- 初回実機試験・rollbackは別途署名済み正確なartifact、個別書込み承認、保護された復旧条件が揃ってから実施する。

## 実施していない操作

C号機接続・転送・partition書込み・slot変更・再起動、署名器起動・署名生成、CCCI/modem/SIM/NV/EEPROM操作、無線送信、P26製造は行っていない。
