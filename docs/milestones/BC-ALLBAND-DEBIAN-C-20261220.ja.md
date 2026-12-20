# B–C Debian 3バンド測定と6 GHz安定設定（2026-12-20）

## 実施範囲と稼働状態

- Cを純正slot Bからslot Aへ有限試験用の正規bootctrl操作で切り替え、Debian 13、Linux `6.18.63-debian-t6-proto2`、`/dev/mmcblk0p44` ext4 root、systemd PID 1、有線管理SSHを実測した。UART端末記録はprivateに保全した。slot Aは `success_boot=00` のままであり、次回再起動後のslot A永続性は未試験。
- BもDebian slot A、同じkernel release、P44 ext4 root、systemd PID 1。Bの有線SSHはraspi4経由、2.4 GHz管理SSHは独立トンネルで試験前後に確認した。
- Aの純正6 GHz APは6 GHz試験中だけ一時停止し、自動復旧と手動確認を行った。Aの2.4 GHz管理経路、B/CのJP規制、個体別EEPROM・校正、kernel、firmware、slot B、署名設定は変更していない。
- B/Cとも現ドライバで利用可能な無線PHYは1つ、interface combinationは `#channels <= 1`。3バンド同時運用は未成立。試験は帯域ごとに切り替え、各回後に通常設定へ戻した。

## 方法と実効速度

CをAP、BをSTAとした。Bは有線管理を保持したまま一時的にCのAPへ接続。`iperf3` 3.18、TCP 4並列、各方向30秒×3回、開始2秒除外、受信側の集計値。B→Cを順方向とする。各条件とも接続後のICMPは3/3。PHYリンク速度とTCP実効速度は区別する。

| CのAP条件 | B→C 3回 (Mbps) | 平均 | C→B 3回 (Mbps) | 平均 | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| 6 GHz ch5・160 MHz・EHT | 1170.1 / 1166.6 / 1186.8 | **1174.5** | 1195.0 / 1175.6 / 1175.1 | **1181.9** | 双方向600 Mbps超 PASS |
| 5 GHz ch40・80 MHz・HE | 64.8 / 61.7 / 62.2 | **62.9** | 965.7 / 942.9 / 842.8 | **917.1** | 通信PASS、方向差未解決 |
| 5 GHz ch36・20 MHz・HE対照 | 60.0 / 56.5 / 57.3 | **57.9** | 349.1 / 352.2 / 331.3 | **344.2** | 幅縮小でもB→C低速 |
| 2.4 GHz ch1・20 MHz・HE | 250.8 / 258.8 / 258.7 | **256.1** | 272.0 / 267.4 / 266.9 | **268.8** | 双方向通信PASS |

5 GHz 80 MHzの起動時はHT40副チャネル指定が必要だった。指定後、実際のAPはch40・80 MHzで起動した。Bの5 GHz送信失敗カウンタは80 MHz試験で約49,859、20 MHz対照で約41,801まで増加。受信信号とPHY速度は確保されているが、C受信側、B送信側、driver/firmwareのいずれが主因かは未確定。20 MHz化で低速が変わらなかったため、帯域幅だけでは説明できない。2.4 GHzの40 MHz対照ではAPが20 MHzへ戻ったため、40 MHzの実効速度は未測定。

6 GHz 320 MHzは別条件で関連付けできたが、今回の順方向1回目0 Mbps、2回目203.3 Mbps、3回目は送信レート低下で停止し、逆方向を完走できなかった。160 MHzの6回完走を根拠に、Cの常用設定は320から160 MHzへ変更した。320 MHzを動作成功・高性能と扱わない。MLOは未試験。

## 永続設定と復旧

- Cの従来AP設定をroot限定で保存し、6 GHz `op_class=134`、EHT中心ch15の160 MHz設定を `/etc/hostapd/cunit-6g.conf` に保存。`cunit-6g-ap.service` は enabled/active、再起動したサービスの実際のPHYはch5・160 MHz。試験時の160 MHz一時configとのbyte一致を確認した。元設定SHA-256 `32898f43457329cc82c74e51070981ec5a23ca2e0c0fb824011cf26e7173460b`、新設定SHA-256 `7f26ac0d65e54b82107db0dd0a729505d25c01d2060dbec2bdc8a3e8b0b786ba`。資格情報本文は記録しない。
- Bは既存の2.4 GHz管理STAを常用のまま維持。`wpa-sta2g.service` は enabled/active、独立した有線SSHと2.4 GHz逆SSHの双方が復旧。単一PHYで6 GHz STAを常時有効化すると2.4 GHz管理が失われるため、5/6 GHz接続は測定中だけRAMへ設定し、終了後に資格情報を削除した。Bの永続設定ファイルは変更していない。
- A純正APはUP/RUNNINGへ復旧。Cの一時hostapd/iperfとRAM内試験資格情報、BのRAM内AP資格情報は削除。CのP44では上記AP設定だけを変更し、BのP44設定、両機のsigned regdb、校正値、JP規制を保持。CのAP設定はP44上に保存されserviceもenabledだが、**この変更後の再起動試験は未実施**。

## 証拠と残課題

原ログとJSONはprivate領域に保存し、公開repoには載せない。各private書庫のSHA-256：6 GHz 160 MHz `0323b83ee31ff8160455e1197a48cc564260fa1e1f0e61574c64f0c57ec6f297`、5 GHz 80 MHz `dc0ffe5678e7d3ec0828bd84b93a34d51bfbad58768d7bf04096ee42a28bc4d2`、5 GHz 20 MHz `04086e464db91aff6b59508262276374f2c19dcb272718e6810e68585dc6048e`、2.4 GHz 20 MHz `931e42969f009cc26308275839f235fb59ee13889cd739d91f1e728b8590793e`。C slot A UART端末記録SHA-256 `a06687e3c1af768b4fdfe677f416e55110fbf84b34b5040279df28cfc462843f`。端末記録は電気的にbyte-exactなUART dumpではない。

残る課題は、5 GHzのB→C低速の原因、6 GHz 320 MHzの不安定性、2.4 GHz 40 MHz、MLO、全バンド同時動作、Cの変更後再起動確認。6 GHz 160 MHzの6回完走は現在のベスト実測値であり、ハードウェアの理論上限とは判定しない。
