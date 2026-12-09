# Phase 8A：MT6990非公開実験カーネルのホスト製造

## 概要

Phase 7Cの解決済み・pruned configを起点に、Linux v6.18.63とMT6990 donorのGPL表示付きprovider sourceをprivate host treeへ取り込み、ARM64 Image、Air6候補DTB、modulesを製造した。生成物はホストのprivate領域に保存し、この公開repositoryにはsource payload、kernel binary、module、個体データを含めていない。

この成果はMT6990実機でのbootや機能確認を示さない。Ethernet MAC driverとECCCIは未完成で、P44用initramfsやP25 containerも作成していない。

## ソースとbuild条件

- Linux v6.18.63 source commit：`1cdda838e8475edf89b73ff0cc952005dd0b1fa7`
- source archive SHA-256：`81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`
- MT6990 donor：`13179415360/openwrt-mt6990-lg6851f` commit `a40df9a5afb46716dea799acea69f17480df4d82`
- kernel release：`6.18.63-cunit-mt6990-exp1`
- config SHA-256：`aeb4aa9e96f73a6595a49fd219316e5ebe9249b6a41ee48398bdda0ab3dee95f`
- toolchain：aarch64-linux-gnu-gcc 14.2.0、GNU Make 4.4.1、jobs=2
- ホストの `make Image modules`：exit 0
- Air6 conservative/Ethernet候補DTBの個別build：exit 0
- private stagingへの `modules_install`：exit 0
- 既存repository test suite：60 PASS。本Phaseでテスト追加なし。

最終成果物として扱うのはPhase 7C由来のpruned configを使ったbuildのみ。より広いconfigによる先行buildは中断し、成果物としていない。

## ホスト生成物

生成物はprivate領域に保存した。以下は実物を公開せず識別するSHA-256である。

| 生成物 | SHA-256 |
|---|---|
| ARM64 Image | `60cee69b2f8d6d32b2f0fe12326ff036a54939efb6576fdd457836d8c9dbe514` |
| conservative Air6 DTB | `3f4ea5d27404e2e0d5b4a5a10c09a13c6babef4d2fba24763afcb1218d0dd00c` |
| Ethernet候補DTB | `d16e08925bf025780fdae69471bd5f33453d7140100aed49822fdc2231f1482d` |
| Module.symvers | `d595d19acf15c1368018a325ddccd6e558a25070616a0de3ba1d424be90f760e` |
| vmlinux | `7769b05484247db959c12ec5db179dca9c1a92af443f8e17c784becd828ffeeb` |

Imageは4K pageのlittle-endian ARM64 raw Image、vmlinuxはAArch64 ELF64。両DTBはDTC compile済みだが、schema完全性・実機bootは未確認。conservative DTSでは未確認consumerを無効のままにしている。

release一致moduleは16個。全moduleのvermagicが `6.18.63-cunit-mt6990-exp1` と一致し、`modules.dep`生成も成功した。KVM、ext4、MTK MMC、署名済みregulatory DBの検証設定を保持している。

```
CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y
CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y
```

## 統合結果

| 領域 | 判定 | 根拠と制限 |
|---|---|---|
| MT6990 clocks | PASS | MT6990 clock provider 4 objectがcompileされ、System.mapにprovider symbolあり。 |
| Pinctrl/EINT | ホストbuild PASS | MT69xx pinctrl objectをlink。実機未確認。 |
| SCPSYS | ホストbuild PASS | MT6990 power-domain変更をcompile/link。電源制御sequenceは未確認。 |
| UART/eMMC | PARTIAL | UARTとMTK MMC configを保持。ただしAir6 DTSではMMCを無効にしているためP44 bootは未成立。 |
| PCIe | ホストbuild PASS | MediaTek PCIe Gen3 hostとPHY moduleをcompile。MT7996 binding/linkは未確認。 |
| MT7996/Wi-Fi | PARTIAL | upstream MT76/MT7996、cfg80211、mac80211 moduleをcompileし、signed-regdb設定を維持。firmware、個体校正値、interface、RFは未試験。 |
| USB MTU3 | ホストbuild PASS | MT6990対応platform driver object一式をcompile。実機未確認。 |
| Ethernet/NETSYS | BLOCKED | MT6990 Ethernet objectがv6.18.63 sourceに対してcompile失敗。donor codeが基底にないMT7987 backport構造を参照する。例：QDMA `page`、`tx.desc_shift`、`mtk_soc_data.num_tx_queues`、`DESC_SIZE`、capability/path定義。最終configでは `CONFIG_NET_MEDIATEK_SOC` を無効にした。dummy fieldやstubは追加していない。 |
| ECCCI | PARTIAL・Image未統合 | ccci_core、ccci_modem、ccci_bm、ccci_ccif、ccci_ringbuf、ccci_hif_ccifの6 objectは個別compileに成功。DPMAIFはHIF構造体の `h_bid` 欠落とLinux 6.18 syscore API/signature差で失敗。modem_sys1にもsyscore API不一致あり。ECCCIは最終Imageに含めていない。 |
| CCCI READY経路 | NOT_TESTED | daemon、device node、CCCI start/stop、modem、SIM、実機操作なし。 |
| initramfs/P25 | NOT_CREATED | board DTSとEthernet boot条件が未完了のため、initramfs・unsigned/signed P25は作成しなかった。 |

## 権利と公開範囲

base sourceと選定donor sourceにはGPL識別表示があり、著作権表示をprivate treeに保持した。この記録が示すのはローカル実験用A/B利用のみで、donor内全componentの再配布権を主張しない。vendor FSD/RPC/NVRAM runtimeは利用していない。private source、patch、binary、module payloadは公開repositoryに含めていない。

## 実機境界

C号機への接続・転送・書込み・slot変更・再起動、modem endpoint、SIM/NV/EEPROM、網登録、無線送信を行っていない。実機状態はNOT_TESTED。

## 次のゲート

1. donor Ethernet codeをLinux v6.18.63の実際のdata structureへ適合し、Ethernet moduleをcompile/linkする。
2. ECCCI HIF/syscore差分をsource上で解決する。stubや推測実装は追加しない。
3. resource根拠のあるAir6 DTSを完成し、eMMCを有効化する前にproviderとroot-device条件を検証する。
4. host artifactが整合してから、P44互換initramfs/root mount設計とrollback packageを準備する。
5. 署名済みP25製造と実機操作は既存のowner-controlled gateを維持する。
