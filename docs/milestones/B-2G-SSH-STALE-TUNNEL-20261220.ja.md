# B号機 2.4 GHz管理SSHの電源断後復旧（2026-12-20）

## 発生と切り分け

B号機を電源断して移設し、有線LANとUARTを再接続して起動した。移設前にagent側の管理用逆SSHは動作していたが、再投入後は約10分間接続できなかった。監視は固定host keyと鍵認証で行い、UART、ファームウェア、P25/P44、bootctrl、他の個体は変更していない。

有線SSHで確認すると、B号機は **slot A / Debian 13 / P44 root** から起動していた。2.4 GHz STAは接続済み、DHCPアドレス取得済み、agentへの経路は `wlp1s0` を使用。`wpa-sta2g.service` はactiveかつ再試行0回だった。一方、`air6-b-reverse-ssh.service` は `Error: remote port forwarding failed for listen port 22022` で再試行していた。従って、この事象ではslot選択、PHY登録、STA認証、DHCP取得は失敗原因ではない。

agent側で `127.0.0.1:22022` を、**電源断前から残ったSSH子プロセス**が保持していた。対応するTCP接続は電源断前のB号機の管理STAアドレスを送信元としており、未送信キューが残っていた。agentの該当SSH設定は `ClientAliveInterval 0` で、電源断した相手の切断検知が遅かった。新しいB号機接続が同じreverse forwardポートを確保できず、`ExitOnForwardFailure=yes` に従って終了・再試行していたことを確認した。

## 実施した復旧と永続対策

1. `ss` で22022の所有者と電源断前のTCP接続を照合し、**該当する古いsshd子プロセスだけ**にTERMを送った。portが解放され、B号機側の既存 `Restart=always` によって新しい逆SSHが自動接続した。agentから固定host key付きの `127.0.0.1:22022` 経由でBのslot AとP44 rootを確認した。
2. agentの `/etc/ssh/sshd_config` 末尾に、`Match User masataka Address 192.168.3.22` の場合だけ `ClientAliveInterval 15`、`ClientAliveCountMax 2` を設定した。元ファイルは `/etc/ssh/sshd_config.before-air6-b-tunnel-20261220` に保存。`sshd -t` は成功し、`sshd -T -C` でBの接続元には `15/2`、別アドレスには従来の `0/3` が適用されることを確認した。sshdをreload後もサービスはenabled/active。
3. B号機の逆SSHサービスだけを再起動し、新しいagent側SSH子プロセスがloopbackの22022を保持することを確認した。Bの逆SSHサービスはactive、agentからの固定host key付きログインも成功した。B側SSHは従来どおりLAN3の管理アドレスだけで待受し、Wi-Fi側へ公開していない。

変更前agent sshd_config SHA-256: `f1805313ad346bdb80dff4a560a080edfca9a998f620b64da2a1aba6bcf6782e`。変更後: `83b6134375a25e2cf1375f7c0da19c15c0b7dd36e462158133005deb91782904`。

## 判定と残る試験

| 項目 | 判定 | 根拠 |
| --- | --- | --- |
| Bの電源再投入後、slot A/P44起動 | PASS | 新しい起動ID、`bootslot=a`、root `/dev/mmcblk0p44` を有線から確認。 |
| 2.4 GHz STAとagentへの経路 | PASS | STA接続・DHCP取得、`ip route get` が `wlp1s0`。 |
| 逆SSHが戻らなかった原因 | PASS | Bのport forward失敗、agentの旧セッションによる22022占有、旧セッション終了後の自動復帰が一致。 |
| 現在の有線・2.4 GHz管理SSH | PASS | WRの有線SSHとagent loopbackの逆SSHの双方でBのslot A/P44を確認。 |
| server側切断検知の永続設定 | PASS | `sshd -t/-T`、reload、サービス有効化、新セッションからの接続を確認。 |
| 対策後の次回電源断での自動解放 | NOT_TESTED | 新設定下での物理電源断は追加実施していない。 |

監視ログ原本はprivate領域に保持（2,749 bytes、SHA-256 `fbb3cedb05d5cb0f0fcd734fb72ba3f64c80d97b365ac93fab5b79cf259150bb`）。公開用資料には認証情報、Wi-Fi資格情報、秘密鍵、個体識別値を含めない。
