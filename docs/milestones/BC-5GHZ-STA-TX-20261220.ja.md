# Terminal 6 B–C 5 GHz STA送信低速の切り分けと運用設定

2026-12-20。対象は所有機B/CのDebian slot A、Linux `6.18.63-debian-t6-proto2`。目標は **B→Cで800 Mbps以上**。電波暗室内の測定。個体の秘密、SSID、MAC、IP、生ログはこの報告に含めない。

## 結果

| C AP / B STA | B→C (Mbps) | C→B (Mbps) | 解釈 |
| --- | ---: | ---: | --- |
| ch40 HE80（従来の3回平均） | 62.9 | 917.1 | 従来条件 |
| ch40 HE80（今回の再現） | 65.7 | 979.5 | 方向差を再現 |
| ch100 HE80 | 70.4 | 1081.9 | チャネル変更だけでは改善しない |
| ch40 HE80、BのHE MCSを0–7に制限 | 70.4 | 952.8 | BのTX失敗は減ったが低速は残る |
| ch40 VHT80 | 737.4 | 870.0 | AP側のHE無効化で大きく改善 |
| ch100 VHT80（3回） | **835.9 / 842.1 / 847.2** | **1114.5 / 1138.6 / 1110.8** | 両方向とも3回連続で800超過 |
| ch100 VHT160（3回） | 819.2 / 846.3 / 843.0 | 927.0 / 923.8 / 911.9 | Bの実リンクはVHT80、160 MHzリンクの実証ではない |
| ch100 VHT80（保存済みprofileから起動） | **840.2** | **1111.8** | 保存設定の受入試験 PASS |

測定は `iperf3 3.18`、TCP 4ストリーム、各15秒、先頭2秒除外、受信側合計。ch100 VHT80のB→C平均は841.7 Mbps、最低835.9 Mbps。C→B平均は1121.3 Mbps。Bは5500 MHz、VHT 80 MHz、4 spatial streamsで関連付けを確認した。理論PHY速度や6 GHz・MLOの数値ではない。

## 原因の切り分け

BをAP、CをSTAへ反転したch40 HE80試験では、**STA→APが66.9 Mbps、AP→STAが993.4 Mbps**。低速はBという個体やCの受信だけには固定されず、今回の5 GHz HE STA送信条件に追随した。HE80のUDP送信も受信約109 Mbpsで、TCP固有の問題だけでは説明できない。ch100への移動、BのHE MCS上限制限でも低速は残った。driver/firmware内の具体的な根本原因は未特定である。

純正slot BのCをAPにしたch100 HE160対照では、B→C 368.7 Mbps、C→B 514.7 Mbps。純正側とDebian側は設定、経路、実装が異なるため、上記の因果関係を純正側へ一般化しない。

## 実施した設定

C DebianのP44にある起動時5 GHzテンプレートと生成済みprofileの双方を、ch100・VHT80・JP DFS、`ieee80211ax=0`、VHT中心ch106に更新した。SSID、パスフレーズ、暗号、JP規制、署名済みregdb、EEPROM/OTP、P25、Bの永続設定は変更していない。更新前の2ファイルはCのroot専用領域に保全した。`terminal6-ap-provision.service`を再実行し、生成済みprofileが更新後のSHA-256を維持することを確認した。

5 GHzは切替式AP `cunit-ap@5g.service` のprofileであり、通常起動の6 GHz APを置換していない。受入試験で5 GHzを一時起動し、終了後はCの通常6 GHz AP、Bの2.4 GHz管理と逆SSHを復旧した。一時資格情報をBのRAMから削除した。5 GHz/6 GHz同時AP動作と再起動後の5 GHz切替試験は未実施。

templateと個体固有の値を含む生成済みprofileの本体とhashは非公開の検証記録だけに保存した。

private証拠: 保存処理ログ SHA-256 `7d9da78b03c7918e6c4a899583edd57e3f1c6939a90f88c9a95c0b7d627a1de3`、保存済みprofile受入試験のB→C JSON SHA-256 `53cc61e62b08b7b22b82c9ab3d4c2cce216af37a262116ff0495e16c91083b3a`、C→B JSON SHA-256 `9de6873bd2af40ad09566b3c3db310e0773a9282cb1ad8fc5d9660c95cb1566b`。これらの原本は非公開ホストに保存し、公開リポジトリへ追加しない。

## 残る課題

- 5 GHz HE時のSTA送信低速のdriver/firmwareレベルの原因は未確定。運用設定ではVHT80を採用したため、5 GHzのHE/EHT機能を検証済みとは扱わない。
- 5 GHz profileの再生成は確認したが、機器再起動後の切替・通信は未試験。
- 6 GHz AP、5 GHz代替APは同一無線の切替運用。全バンド同時通信、MLO、320 MHz実効性能の証拠にはならない。
- Cの5 GHz profileはDFS ch100を使う。使用環境の規制状態とDFS待機時間を守る。
