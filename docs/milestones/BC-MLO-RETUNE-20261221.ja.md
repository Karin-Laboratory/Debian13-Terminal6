# B–C MLO再調整と運用推奨（2026-12-21）

## 結果

| 項目 | 今回の判定 | 根拠 |
| --- | --- | --- |
| A号機の参照条件 | PASS | 純正環境の読み取り。2.4 GHz 40 MHz、5 GHz 80 MHz、6 GHz 320 MHzでAPが稼働。Aの設定は変更していない。 |
| B/C独立管理 | PASS | Bはraspi4経由の有線SSH、CはWR9500N経由の有線SSH。両者ともDebian/P44を確認。 |
| 5 GHz非DFS 80 MHz＋6 GHz 320 MHz | PARTIAL | CのAPとBのSTAにlink 0/1が表示された。Bは短時間でローカル切断（reason 4）、再認証失敗。速度測定不可。 |
| 5 GHz非DFS 80 MHz＋6 GHz 160 MHz | PARTIAL | link 0/1、隔離IP ping 3/3。その後Bがローカル切断（reason 4）、再認証失敗。iperf3は開始前に接続を失い、速度値なし。 |
| 5 GHz非DFS 80 MHz＋6 GHz 320 MHz、Aと同じ6 GHz主チャネル | FAIL | Cの2リンクAPは稼働したが、Bの接続・ローカル切断（reason 4）が各3回、認証失敗が9回。安定した測定区間なし。 |
| 2 Gbps到達 | NOT_TESTED | 今回は安定した速度測定区間を確保できなかった。過去の最大値は別試験でB→C 790 Mbps、C→B 1,163 Mbps。 |
| 通常運用への復帰 | PASS | 両端の通常サービスがactive、Bの5 GHz STAとCの5 GHz 80 MHz APが再接続。一時SAE設定・MLO AP設定・測定ツール・復旧タイマーを削除／停止。 |

前回のDFS 5 GHz＋6 GHz 320 MHz MLO試験ではB→C 790 Mbps、C→B 1,163 Mbpsが短時間成立したが、切断と再認証失敗があった。今回の非DFS対照はDFS待機をなくしたものの、6 GHzを320 MHzから160 MHzに下げても切断を解消しなかった。さらにAと同じ6 GHz主チャネルにしても認証失敗が続いた。帯域幅や主チャネルだけを原因と断定しない。

## 現時点のベストプラクティス

1. 常用はCの非DFS 5 GHz 80 MHz APとBのチャンネル固定なしSTAを維持する。前回この構成でB→C 722 Mbps、C→B 857 Mbps、再送0、今回も復旧後の関連付けを確認した。再起動後の継続性は別試験。
2. Aの純正APは対照機として観測だけに使う。Aの個体別校正値、秘密、ファームウェアをB/Cへ流用しない。JP規制、署名済みregdb検証、SAE H2E、PMFを維持する。
3. MLOは現時点ではRAM上の期限付き実験に限る。2リンク表示とpingは速度加算や長時間安定の証拠ではない。認証情報は試験後に削除する。
4. 次はB側reason 4の発生直前に、両端で同一時刻基準のドライバ／wpa_supplicant／hostapdイベント、リンク別TX失敗・ビーコン損失・RX/TX byte、CPU/IRQ負荷を一度に採取する。原因が見えないまま320 MHzや並列数だけを増やさない。

カーネル、slot、EEPROM/OTP、永続AP設定は今回変更していない。実機はC号機未移動の状態。自動復旧タイマーを両端に設定して試験し、失敗後は手動でも通常サービスへ戻した。

## 非公開証拠

- B一時ログ：SHA-256 `f2f71e24be74779b9f804d9ac5f6184d538b2ce0ac72bdb0cb306bfa571523b8`
- C一時ログ：SHA-256 `5c0c98efb0f6a31ce719c94cd76193f5dbd6c8fe5246a7b50f9edee25886d1e1`
- 160 MHz速度測定失敗JSON：SHA-256 `34c71bac5df054583d2325200bb0a9115115aa690d5d5391c930d2db98f0b657`
- Aと同じ6 GHz主チャネルのB一時ログ：SHA-256 `1afd075ef052103bc35870fe78df78bb85dcd4dd036af6c5acc3e63a510684d1`

原本はホスト非公開領域に保管。SSID、MAC、IP、PSK、生ログは公開しない。
