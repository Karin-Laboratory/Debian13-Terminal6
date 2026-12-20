# B号機 2.4 GHz管理SSHの再起動・有線独立試験（2026-12-20）

## 判定

**PASS（ホスト側の管理経路）**。LAN/UARTケーブルを接続したままB号機slot Aを再起動し、2.4 GHz STAを通る逆SSHが自動復帰した。さらにLAN3をソフトウェア上で一時的にDOWNにしても、同じ逆SSHで鍵認証ログインできた。有線LANもUPへ戻し、WR9500N経由のSSHで再確認した。物理ケーブルの抜線や再移設後の復帰は今回の試験対象外。

## 実測

| 項目 | 結果 |
| --- | --- |
| 起動前 | `bootslot=a`, root `/dev/mmcblk1p44`、2.4 GHz逆SSHと有線SSHが稼働 |
| 第1回再起動 | 逆SSHが約50秒後に復帰。新boot ID `15687a54-d663-4415-a694-bf49e483b2db`、slot A、P44 |
| 逆SSH転送先 | LAN3用IPからB号機の `127.0.0.1:22` に変更。sshdはLAN3用IPとloopbackだけに待受 |
| 有線独立試験 | 自動復旧タイマーを設定後にLAN3をDOWN。逆SSHでslot A、P44、`wlp1s0`経由の開発ホストへの経路を確認。LAN3をUPに戻し有線SSH成功 |
| 第2回再起動 | 変更後の永続設定で逆SSHが復帰。新boot ID `736655a3-6b35-4b79-9f87-7db7ea9c492d`、slot A、`/dev/mmcblk0p44` ext4。eMMC番号は変動するため固定しない |
| サービス | `wpa-sta2g`, `air6-b-reverse-ssh`, `terminal6-wr-ssh` は再起動後いずれも enabled/active |
| 有線復旧 | LAN3はUP/LOWER_UP、WR9500Nの既存個体別SSH wrapperからslot A/P44を確認 |

2.4 GHz逆SSHの開発ホスト向け経路は`wlp1s0`だった。SSH公開鍵認証とホスト鍵の厳格照合を維持し、資格情報、ファームウェア、slot B、C/A号機には触れていない。

## 設定変更

- `terminal6-wr-ssh.service`: sshdの待受に`127.0.0.1:22`を追加。既存LAN3用待受は維持。
- `air6-b-reverse-ssh.service`: リモート転送のB側終点を`127.0.0.1:22`へ変更。
- 両serviceはB号機上に変更前コピーを保存。構文・systemd unitを検証してから適用した。
- LAN3停止試験は一時操作で、60秒の自動復旧タイマーを設けた。試験後は手動でもUPへ戻し、有線SSHで確認した。

## 証拠と限界

非公開ホストに保管した全UART端末記録`uart-b-reboot.log`は99,030 bytes、SHA-256 `8ebf4c45d2f38f6a68dfd61d7ee37790eff52e597f8c92a856a77737040ebfec`。第1回と第2回のSSH監視ログは各944 bytes、SHA-256 `4eed1e5367c22589ad1de8ab8df5a551ed4312ea758573a2cf5b9e12f7998329` と `efb238f20824c1f3783aae2e748027233a2d1192ac6f7127501f6029d08ce82d`。生ログは公開しない。

第2回の再起動は逆SSHと有線SSHで確認した。UARTの第2回全量収録、物理的な抜線、移設後の再投入、長期連続稼働は未試験。今回の結果は2.4 GHz管理経路の再起動復帰・有線リンクからの独立性を示すもので、Wi-Fi 7の通信性能を示さない。
