# B号機 slot A 管理経路復旧記録（2026-12-20）

## 対象と範囲

- B号機の Debian 13、kernel `6.18.63-debian-t6-proto2`、P44 root を対象とした。
- WR9500N の LAN3 / VLAN14 からの有線 SSH と、B号機の2.4 GHz STAを経由する管理用逆SSHを復旧した。
- 純正 slot B のファームウェア、P25、P26、P43、GPT、Wi-Fi校正値、JP規制設定は変更していない。パスワード、PSK、秘密鍵、UART全文は本リポジトリに保存していない。

## 原因と変更

| 項目 | 観測した状態 | 対応 |
| --- | --- | --- |
| 有線 | `lan3` はリンクし `192.168.3.1/24`、sshd は待受中。ただしP44の `AuthenticationMethods publickey password` が鍵だけの接続を拒否し、WRの `ssh-b` は旧VLAN12を参照していた。 | B号機の保存済み固有host keyとauthorized_keysを復元。root SSHを公開鍵のみへ変更。`lan3` に `192.168.3.20/24` を追加し、sshdをそのアドレスだけに束縛。WRの `ssh-b` は既存 `ssh-b-lan3` を呼ぶB専用wrapperに変更した。 |
| 2.4 GHz | PHYはB自身のEEPROMから登録されていたが、C由来のP44にはBのSTAサービスと実行ファイルがなかった。 | 保存済みB用STA設定、`wpa_supplicant`、不足していた `libnl-route-3`、networkd設定、逆SSHサービスを復元。逆SSHはagent側loopbackのポート22022からBの有線管理IPへ転送し、BのWi-Fi上でsshdを公開しない。 |
| 起動順序 | 最初の再起動でSTAがPHY登録前に1回失敗し、再試行で復帰した。 | `wpa-sta2g.service` に `Wants=` / `After=terminal6-proto2-wifi.service` を追加。後者は `Type=oneshot` / `RemainAfterExit=yes`。 |

WRの元 `ssh-b` symlinkは `/usr/local/bin/ssh-b.before-lan3-repair` に保存した。Bの変更前SSH設定、host key、authorized_keys、networkd設定、管理unitはBの `/root/b-management-backup/` に保存した。`scp-b` と `ping-b` は旧経路のままで、今回の合格対象に含めない。

## 実測結果

1. 変更前UARTで `bootslot=a`、P44 root、`lan3` のリンクを確認。2.4 GHz `wlp1s0` はDOWNだった。
2. B固有host keyと既存のWR側固定鍵を照合し、有線 `ssh-b-lan3` と修正後の `ssh-b` で公開鍵ログイン成功。sshdは `192.168.3.20:22` のみ待受、`PasswordAuthentication no`、`AuthenticationMethods publickey`。
3. Bの2.4 GHz STAはDHCPアドレスを取得。Bからagentへの鍵認証、およびagentからBへの固定host keyを用いた逆SSHログインを確認した。
4. 1回目の再起動ではA/P44から起動し、有線・STA・逆SSHが復帰した。STA起動はPHY登録前に1回失敗し、`NRestarts=1` で回復した。
5. 起動順序修正後の再起動ではpreloaderがA優先から純正Bへ切り替えた。UARTには `ab_switch_boot_part` とA/B優先順位の反転を記録。これはネットワークサービスの失敗とは区別する。
6. 純正Bで既存の `/sbin/quec_bootctrl -F` を使ってAを1回選択し、再起動。A/P44 rootへ復帰し、UARTで `PHY_REGISTERED_FROM_OWN_EEPROM` を確認。STAの `Result=success`、`NRestarts=0`。有線 `ssh-b` と2.4 GHz逆SSHから、それぞれ `bootslot=a`、root `/dev/mmcblk0p44` を確認した。逆SSHはDHCP取得まで1回再試行して自動復帰した。

最終状態はslot A、Debian 13/P44 root。有線・2.4 GHz管理サービス3件はいずれも `enabled` かつ `active`。bootctrlの読み取り専用結果はA優先 `0f` / retry `01` / success `01`、B優先 `0e` / success `01`。**次回の通常再起動でもAが選ばれることは未保証**であり、slot制御の別課題として扱う。純正Bを復旧基準として保持した。

UART収録はprivate領域に保存（365,872 bytes、SHA-256 `29e5b12c1ab3ab32f6d6606c97990f8ddbb450adf78051e07b22bf844ebcfbe1`）。公開用の本記録には認証情報と個体識別子を含めない。
