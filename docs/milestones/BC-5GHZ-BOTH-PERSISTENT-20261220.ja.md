# Terminal 6 B/Cの5 GHz VHT80設定の永続化

2026-12-20。所有機B/CはDebian slot A、Linux `6.18.63-debian-t6-proto2`。5 GHzでの800 Mbps目標に対して、前報のC AP・B STA、ch100・VHT80・JP DFS条件を基準とした。個体識別子、SSID、認証情報、生ログは本資料に含めない。

## 反映内容

| 対象 | 永続化した内容 | 通常起動時 |
| --- | --- | --- |
| C | P44の5 GHz APテンプレートと生成済みprofileをch100・VHT80・中心ch106・`ieee80211ax=0`に更新。provision再実行後も同一設定を確認 | 6 GHz APを維持。5 GHzは切替式profile |
| B | Cで使用中と同一SHA-256のhostapd実体、個体のP39を`ro,noload`で読むprovision、同じ5 GHz APテンプレート、代替AP serviceをP44へ追加 | 2.4 GHz STA管理と逆SSHを維持。5 GHz代替APは自動起動しない |
| B | `WLANInterfaceType=ap`にのみ一致するnetworkd設定を追加し、AP時の静的IPとDHCP serverを設定。STA時の既存DHCP設定は維持 | 2.4 GHz管理経路で起動 |

Bの個体別Wi-FiパスフレーズはB自身のP39から生成した。Cの値をBの永続領域へコピーしていない。BのP39は読み取り前後のSHA-256が一致した。BのAPは2.4 GHz STAと同一無線を使うため同時稼働させない。5 GHz APの切替・試験中もraspi4経由の有線SSHとUARTを復旧経路として保持した。

## 実機受入れ

- C AP・B STA、ch100・VHT80：B→C **835.9 / 842.1 / 847.2 Mbps**、C→B **1114.5 / 1138.6 / 1110.8 Mbps**。Cの保存済みprofileからの起動ではB→C **840.2 Mbps**、C→B **1111.8 Mbps**。
- Bの保存済みprofileから5 GHz APを起動し、ch100・80 MHzを確認した。APモード専用networkd設定の適用とアドレス設定を確認。停止後、2.4 GHz管理と逆SSHを復旧した。
- B AP・C STAで同じRF設定の一時資格情報を使った通信：B→C **1102.8 Mbps**、C→B **94.1 Mbps**。CのSTA送信方向には低速が残る。これはBの個体別profileの認証試験ではない。
- Bを1回再起動し、slot A・P44起動、P39からのprofile再生成、ch100・VHT80設定、2.4 GHz管理、有線SSH、逆SSHの復帰を確認。Cはprovision再実行と保存済みprofileからの実通信まで確認したが、今回の設定変更後の再起動は未実施。

`iperf3 3.18`、TCP 4ストリーム、各15秒、先頭2秒除外、受信側合計。B/Cとも5 GHz APと通常の6 GHz/2.4 GHz運用を同時稼働させた結果ではない。Bは通常運用に復旧済みで、5 GHz APは手動切替用のstatic serviceである。

## 証拠と残る条件

privateのB向け非機密ソース一式12ファイルのtar.gzは4,962 bytes、SHA-256 `ba4090de60e0eea4992c87d4661edffdc3b880aef49f77cc9a8f26f13bbb6986`。B再起動UART記録は97,935 bytes、SHA-256 `f11a3fbde2884a55d42eff10ae522a0ecc6ba061859a801a6f1b4a415bcec548`。B AP・C STAの一時試験JSONはB→C SHA-256 `bdf772e9ced96b5d692b5eb7d0e385ec8514a0d0ada7d11892932e256180d9ad`、C→B SHA-256 `b0641934bdeeda4dd62444f3b042a427ae471bf6898298714ed267489c7248fe`。原本は非公開ホストで保持し、公開リポジトリには追加しない。

5 GHzのHE時にSTA送信が低速となるdriver/firmware内の根本原因は未特定。Bの個体別5 GHz AP profileに対する別端末からの認証、Cの変更後再起動、5/6 GHz同時動作、MLOは未試験。実測済みの800 Mbps超運用は**C AP・B STA**である。`ieee80211ax=0`は5 GHzの代替AP profileだけに適用し、通常の6 GHz APや規制・校正設定は変更していない。
