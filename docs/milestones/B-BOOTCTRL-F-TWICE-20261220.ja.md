# B号機 eMMC bootctrl `-F` 2回の実測（2026-12-20）

## 条件と方法

- B号機は Debian 13 / `6.18.63-debian-t6-proto2` / 稼働中 slot A。2.4 GHz管理用逆SSHから、B固有の固定host keyを厳格照合して操作した。
- `PARTLABEL=misc` は `/dev/mmcblk0p1` に一意に解決された。使用した `/usr/local/sbin/air6-bootctrl` のSHA-256は `c9b2d5dc41e4c30cde88acfa6ff5c4483b1e9647095ea7cd0f98b6fdc4015715`。これはDebian上の実装であり、純正 `/sbin/quec_bootctrl` を実行した記録ではない。
- 順序は `air6-bootctrl -q` → `air6-bootctrl -F --write` → `air6-bootctrl -q` → `air6-bootctrl -F --write` → `air6-bootctrl -q`。3回の照会結果を下表に示す。各書込みは実装内でmagic確認、排他lock、sync、readback照合を行う。
- 実験中、slot変更のための再起動や他のeMMCパーティションへの書込みは実施していない。

## 3回の読み取り結果

| 読み取り | A priority / retry / success / up_type | B priority / retry / success / up_type | bootctrlが示す優先slot |
| --- | --- | --- | --- |
| 1. 操作前 | `0f / 01 / 01 / 00` | `0e / 00 / 01 / 00` | A |
| 2. 1回目の `-F` 後 | `0e / 01 / 01 / 00` | `0f / 00 / 01 / 00` | B |
| 3. 2回目の `-F` 後 | `0f / 01 / 01 / 00` | `0e / 00 / 01 / 00` | A |

各 `-F` 直後にコマンド自身が表示したreadbackと、その後の独立した `-q` が一致した。変化したのはA/Bのpriorityだけで、retry、success、up_typeは3時点を通じて不変。最終値は操作前と同じA優先である。

## 解釈と限界

`-F` は現在の優先順位を**反転**する操作であり、A優先を保証する冪等な設定コマンドではない。A優先状態で1回だけ実行するとB優先になる。今回2回実行して、開始時のA優先へ戻した。

この表はeMMCのbootctrl値を示し、次回の実際の起動slotを保証しない。先行する管理経路復旧試験ではA優先の状態からpreloaderが純正Bへ切り替えたUART記録がある。今回も `ab_retry=01` を変更していない。電源断を伴う移設後にAからDebianが起動し、2.4 GHz管理SSHが復帰するかは未試験である。

操作スクリプトのSHA-256は `92a7099f3434216bee9e3e7df6e439d9c121f6e27870e41df239166b4a17d247`。出力全量はprivate領域に保存し、1,133 bytes、SHA-256 `48cb2746741e7a15e64bbbbf7863eb70d2038dc2b0d5362d74d1948bbfb6275e`。秘密鍵、Wi-Fi資格情報、個体識別値は公開していない。
