# B–C 6 GHz 単独リンク追試（作業中）

## 到達点

対象は B Debian slot A（Linux 6.18.63-debian-t6-proto2 の mt7996e）と C 純正 slot B（Linux 5.4.238）である。A 純正 slot B は参照機として周波数と帯域幅を読み取り確認した。試験中の B は一つの PHY の `#channels <= 1` 制約により、2.4 GHz 管理 STA と 6 GHz STA を同時維持できない。各通常試験前に 180 秒の自動復旧を設定し、試験後に 2.4 GHz の逆 SSH と C の一時資格情報削除を確認した。

A 純正機の6 GHz APは320 MHz、5 GHz APは80 MHz。A 純正機は2.4/5/6 GHzを別々のwiphyとして列挙する。C 純正機の今回の6 GHz APは160 MHzで、Bの関連付けはSAE/PMF/EHTで成立した。約4 m配置でBの受信信号は約−50 dBm、PHY表示は最大約3.8 Gbps。これらは実効スループットの証明ではない。Bの2.4 GHz切断は現ドライバが一wiphy・一チャネルとして露出することから説明できるが、ハードウェア自体が同時動作不能と確定したわけではない。

B には公式 Debian `wireless-regdb` の upstream 署名済み DB と JP 設定を入れた。署名検証は維持した。これにより以前 disabled だった 6 GHz チャネルが利用可能になった。B は個体自身の P39 EEPROM と OTP を RAM で使い、他機の校正値を流用していない。

`wireless-regdb` は `2026.09.03-1~deb13u1`。採用した `regulatory.db` の SHA-256 は `7e236caecd939c8ec98be4870bf30422f28ffef2565a38aaaa2d9ddabd0c2641`、upstream署名のSHA-256は `50332f0db09b8bcc719235ec4985c27377f2cc2f42abb7b5dcf951866c5a888a`。`dpkg -V`は差異なし。Bの`iw reg get`でJPを確認した。署名必須のkernel設定は変更していない。

| 試験条件 | B→C TCP 受信 | C→B TCP 受信 | 結論 |
| --- | ---: | ---: | --- |
| C 6 GHz AP 160 MHz、単一ストリーム 10 秒 | 386.0 Mbps | 765.9 Mbps | 双方向 600 Mbps は未達 |
| 4 ストリーム 15 秒 | 359.0 Mbps | 509.1 Mbps | ストリーム増加で改善せず |
| A 6 GHz AP を一時停止 | 384.8 Mbps | 757.5 Mbps | A との帯域重複は主因ではなさそう |
| B TCP 送信上限 16 MiB | 385.2 Mbps | 756.7 Mbps | 自動チューニング上限拡大では改善せず |
| zero-copy 15 秒 | 393.7 Mbps | 761.3 Mbps | コピー負荷が主因ではなさそう |
| 明示 TCP window 8 MiB、20 秒 | 374.9 Mbps | 未測定 | window 拡大では改善せず |

`iperf3 -u -b 700M` はB→Cの実送信約425 Mbps、C→B約209 Mbpsで、両方向とも指定した700 Mbpsに達しなかった。送信アプリケーション側の制限を含むため、無線の上限性能として解釈しない。

過去の ICMP 疎通失敗は C の受信ポリシーも候補であり、TCP の双方向通信が成立しているため L2 不通とは判定しない。4 ストリームで再送が増えた。B の `iw station dump` は再送 0 を表示する一方、mt76 debugfs の 6 GHz 累積 TX PER は 32% を表示した。両者の計数対象が異なるため、同じ指標として扱わない。送信時の RTT はおおむね 40～100 ms。MT76 送信経路・ファームウェア・C 受信経路が残る候補である。

[2026-12-19 の既存報告](https://github.com/Karin-Laboratory/Debian13-Terminal6/blob/codex/cunit-modem-debian13-20261208/docs/milestones/ABC-WIFI7-BC-20261219.ja.md)では、B の別カーネル/別 firmware から A 純正 AP へ接続した30秒試験で B→A 461.456 Mbps、A→B 827.051 Mbpsを測定している。今回の B→C 386/766 Mbps と同じ方向の非対称性が別 AP でも見られた。ただし B の kernel/firmware と AP、帯域幅が異なるため、現構成の原因を同一と断定しない。

公式 linux-firmware commit `17ca86eb15f63aba9be76d39ecf9ac6cda306942` の MT7996 firmware 4 ファイルをライセンス `LICENCE.mediatek` とともに確認した。B の現在の運用 firmware は 2024 年版であり、この固定 commit は 2026 年 3 月版である。4 ファイルを private ホスト領域と B の RAM にだけ置き、SHA-256 を照合した。B の個体 EEPROM は変更していない。初回の停止と復帰については後続の追補で確認した。永続ファームウェアは変更していない。

ファームウェアの出典：[linux-firmware 固定コミット](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/17ca86eb15f63aba9be76d39ecf9ac6cda306942)。`WHENCE`のMT7996節は`LICENCE.mediatek`に基づく再配布を示す。試験でBのRAMに配置したSHA-256はROM patch `b0e5d7794d5101268a6d4bcba31bef8d8b908104ec4d7bec439b95d5fb888f3f`、WM `ba5b800e560a7940f1c51db0f99ab4dc249389f6e1a9e4e863f62ff28cc5ff50`、WA `9df39dc262aec716594d2a46a3b6d6da58afbb85a015c2f94bf467db7a764d12`、DSP `c2d9e048cc1ce29d472f5bb342445a41bdb2d11c5c904bc904a498ae60ece3f7`。個体EEPROMのハッシュは非公開とする。RAM限定試験スクリプトのSHA-256は`be6df16ffbaf9161a98a00cbd4d7ff24fcabc33c8ee59efcc2ee8a6e8a82f815`。

別機種の[mt76 issue #1208](https://github.com/openwrt/mt76/issues/1208)には、MT7996のfirmware再ロード後にchannel commandがtimeoutし、moduleの再ロードでは全無線が戻らず再起動を要した実例がある。これは今回のBの停止原因の証明ではない。停止原因は後続のログ回収で別途確認した。

A の AP 鍵を B へ一時共有する対照試験は自動承認審査が拒否したため実施していない。A の試験用 IP と測定サーバーは削除し、純正 2.4 GHz 管理と 6 GHz AP が残っていることを確認した。C の一時 iperf3 サーバーは停止した。A/C の起動 slot、校正値、永続無線設定は変更していない。

## 判定

- B–C 6 GHz SAE 接続と TCP 実通信：PASS。
- 双方向 600 Mbps：FAIL（B→C が最大 393.7 Mbps）。
- B 2.4 GHz と 6 GHz の同時管理：BLOCKED（現ドライバは一 PHY・一チャネル制約）。
- B の RAM 限定 firmware 比較：PASS（修正版で実行）、速度向上はFAIL。
- MLO / 320 MHz / B–C 同時二帯域：NOT_TESTED。

### 非公開測定ファイルの照合値

| 測定結果 | SHA-256 |
| --- | --- |
| 単一ストリーム B→C | `41df058104c038b354d2e6f728cdaf125c88d350838043fc14bf08ba4d545329` |
| 単一ストリーム C→B | `250b7894864459e878a0fdc58f67e26953e9b796030b607ffa602e661b343ad7` |
| 4ストリーム B→C | `d7722dc3cddaacfb7fb83789773a9b5d7b09655f1ffbba1fb391bc4624125340` |
| 4ストリーム C→B | `6e6341409ec4d9f61b501de1f210bd85607273ef3a4a28838b334cb1e67fe9af` |
| zero-copy B→C | `c43afbc0160d6b48a899770eb779a2ce9e0c7b96a5cc28867a514e970dac9bcf` |
| zero-copy C→B | `bb460b62418ec4c52476b33d3ed766e5955fd4517529ee4e983bd843375aca21` |
| 8 MiB window B→C | `3f6eacc38e0540db2ad40f80277c3fe4d4d6f42aa5059930ef6e48677887fea0` |


## RAM限定firmware試験の結果回収

保存済み試験ログでは、`mt76.ko` の `Unknown symbol` により測定前に終了した。journalには `ieee80211_*` 未解決symbolがあり、`modules.dep` は `mt76.ko` の `mac80211.ko` / `cfg80211.ko` 依存を示す。スクリプトは依存解決を行わない `insmod` を実行していたため、今回の結果から新firmwareの効果は判定できない。BはDebian slot A / P44 rootへ復帰した。試験ログSHA-256: `84d73bbaad1fc7139387f2b561642afc5cb91863ddd9eaf168b1015087cf3f0b`。

## 2026-12-20 追試

RAM限定の新ファームウェア試験で、B→Cは383.9 Mbps、C→Bは766.5 Mbpsだった。BのTCP送信窓と出力キュー上限を広げた対照試験でも、B→Cは373.1 Mbpsで改善しなかった。双方向600 Mbpsは未達である。試験後は元のファームウェア、TCP設定、2.4 GHz管理経路へ復帰した。Cの一時計測サーバーは停止した。試験用の一時資格情報は削除した。

個体識別子、SSID、鍵、IP アドレス、全文ログ、firmware 本体は公開しない。
