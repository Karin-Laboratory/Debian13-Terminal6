# A/B/C号機 ハードウェア性能と未達項目（2026-12-19）

この記録は agent-101-vm からの実測と、[C号機の先行実測](CUNIT-HARDWARE-20261219.ja.md)を区別する。時刻は作業ホスト基準。機器の時計にはずれがある。通信速度は `iperf3` の TCP 実効速度であり、`iw` の PHY 表示や公称リンク速度ではない。暗室内での所有者試験。個体ごとの EEPROM/OTP、JP 規制データの署名検証を維持し、校正値の流用や規制設定の緩和は行っていない。

## 現在の起動・管理経路

|個体|起動・管理経路|確認範囲|
|---|---|---|
|A|純正 slot B、OpenWrt 21.02.7 / Linux 5.4.238。`infra2g` に 2.4 GHz STA で接続し、固定ホスト鍵の `air6-a-2g` で公開鍵 SSH 成功|移設と電源投入後にも SSH 復帰。有線ケーブルを外し、外部スイッチポートのリンクは down。2.4 GHz 管理サービスは有効。純正 6 GHz AP は 5975 MHz / 320 MHz、5 GHz AP は 5200 MHz / 80 MHz の実測。|
|B|Debian slot A、`6.18.63-cunit-mt6990-exp3-sgmii8j-phase9q`、P44 ext4。2.4 GHz STA `infra2g` と LAN3 を併用|最初の家庭 LAN 接続では LAN3 の 1 Gbps full carrier と制限付き reverse SSH tunnel を確認。後に owner が LAN3 を WR9500N LAN3 へ移し、固定済み host key と既存公開鍵で有線 root SSH 成功。agent 側の reverse tunnel は独立した2.4 GHz STA を通り、両経路で同時に root SSH 成功。|
|C|Debian slot A、`6.18.63-debian-t6-proto2`、P44 ext4。WR9500N の LAN2/VLAN13 側から C の物理 LAN3 へ接続|`ssh-c` の固定ホスト鍵で接続。6 GHz AP の systemd 管理、再起動後の自動復帰、A の再認証・DHCP・通信を確認。|

B の `lan3` は物理キャリアあり、B→agent の有線実通信も成功した。一方 agent/A→B の新規 ICMP・TCP/22 は失敗した。agent の ARP は B の `br-lan` MAC を解決したが、B の LAN3 に作った AF_PACKET の ICMP 観測では agent からの Echo Request を確認できなかった。経路上の ACL・スイッチ処理・B 側受信処理のどこかは未特定。reverse tunnel があることを inbound SSH の成功と混同しない。移設前には B の Wi-Fi 単独 tunnel が成功していたが、移設後の自動フェイルオーバーは未試験。

B の `br-lan` には固定 192.168.3.20/24 と DHCP の同アドレス /22 が並存していた。固定アドレスだけを一時削除しても B→agent の有線 ping は 1/1 成功、agent→B の ping・TCP/22 は失敗した。改善がなかったため固定アドレスを元に戻した。この重複だけを inbound 不達の原因と断定しない。

### B 管理経路の追加試験と現在の制限

LAN3を管理者権限で一時 down にする試験では、復帰 timer で LAN3 は再び UP になったが、既存 reverse SSH 接続は試験中に Wi-Fi へ自動切替できなかった。`ignore_routes_with_linkdown=0` だったため、LAN3 down 後にも経路選択が有線に残る可能性を検討し、同設定を 1 にした再試験で `ip route get 192.168.0.8` が `wlp1s0`、送信元 192.168.3.22 へ切り替わることを記録した。経路選択の改善と SSH セッション復旧は別の判定である。

その後、B の reverse SSH service の転送先を自機 LAN アドレスから loopback へ変え、ServerAlive の時間を短縮した。しかし、トンネル越しの root 公開鍵認証は署名付き認証段階で拒否された。agent-101-vm の鍵と WR9500N の既存 B 用鍵の両方で拒否を確認。原因の詳細は未確定で、この変更は回帰だった。

owner が B の LAN3 を WR9500N LAN3 へ再接続した後、WR の VLAN14 送信元 192.168.3.254 から B の 192.168.3.20:22 へ、UART 由来の固定ホスト鍵 fingerprint `SHA256:LPkpwp3G+4ezIaGwtXPcrthsNgh6GXNRQdd9EwhZ3E4` と WR 内の既存鍵で root SSH 成功。元の service 定義を保存済み backup（SHA-256 `94e8bf810cf9f9253adbeb8038fbb2b75670162fffee2b6fd8e149a7fd49543f`）から復元し、試験用 sysctl 設定を削除、reverse SSH を再起動。agent の `air6-b-2g` も復旧した。B から agent への tunnel の接続元は 192.168.3.22、route は `wlp1s0`。WR の `/usr/local/bin/ssh-b-lan3`（SHA-256 `ea5ff785daf26a836293de03e6495f9715918607105c40c8a134fe7301b209f9`）からは VLAN14 の有線 root SSH。両経路を同時に確認した。B の slot/起動イメージは変更していない。

## 新たに実測した性能

|経路|条件|送信側→受信側|実効速度・状態|
|---|---|---|---|
|A→C 6 GHz|A 純正 `apclix0`、C hostapd 2.12、5975 MHz、320 MHz、WPA3 SAE/PMF、隔離 10.77.79.0/30、TCP 8秒・4並列|A→C|receiver **835.6 Mbps**、再送 0。ping 3/3。|
|C→A 6 GHz|同じリンク、`iperf3 -R`|C→A|receiver **458.3 Mbps**、再送 192。C の station 表示は TX 2594 Mbps / RX 5765 Mbps の瞬間 PHY 値で、実効値ではない。|
|A の 6 GHz AP を一時停止|A の 2.4 GHz 管理を維持、6 GHz STA は接続継続|A→C、C→A|receiver 578.2 / 512.3 Mbps。単一試験では共存 AP が原因と判断できず、A の AP を復帰。|
|B LAN3→agent|B の `br-lan`、1 Gbps full、TCP 8秒・4並列|B→agent|receiver **939.5 Mbps**、再送 11。|
|agent→B LAN3|B が開始した `iperf3 -R`|agent→B|receiver **939.1 Mbps**、再送 1429。通信自体は成立するが再送の原因は未解析。|
|B 2.4 GHz STA→agent|`--bind-dev wlp1s0`、TCP 8秒|B→agent|receiver **135.9 Mbps**、再送 0。|
|agent→B 2.4 GHz STA|B が開始した `iperf3 -R`、同じ interface 指定|agent→B|receiver **116.6 Mbps**、再送 3。|
|C eMMC 読み取り|`dd if=/dev/mmcblk1 of=/dev/null bs=4M count=64 iflag=direct`、読み取りのみ|256 MiB|1.748 秒、約 **153.6 MB/s**。キャッシュ条件と持続性能は未評価。|
|B eMMC 読み取り|同じ読み取り試験|256 MiB|1.742 秒、約 **154.1 MB/s**。|
|C eMMC 連続読み取り|再起動後の root `/dev/mmcblk0p44` から親 disk を確認し、`iflag=direct` で1 GiB読み取り|1 GiB|6.861 秒、約 **156.5 MB/s**。デバイス番号は前回の `mmcblk1` から変化した。番号を固定した最初の試行は open エラーとなり、root の親 disk を照合して再実施。|
|B eMMC 連続読み取り|`iflag=direct` で1 GiB読み取り|1 GiB|7.532 秒、約 **142.6 MB/s**。書き込み性能や電源断耐性の証拠ではない。|

先行試験では B→C の 6 GHz TCP が 81.6 Mbps、C→B が 96.9 Mbps と不安定で、B→純正 A は 437 Mbps だった。今回 A→C が 835.6 Mbps まで達したため、C の AP が常に 100 Mbps 未満という仮説は棄却できる。ただし C→A も 458.3 Mbps に留まり、C の送信失敗カウンタは多い。B/C 組合せでの不安定さは対向機、ドライバ、チャネル、校正のどれに由来するか未確定。単発値を最高持続性能としない。

移設後にも B の有線 tunnel が LAN3 を通ることを確認し、2.4 GHz STA を一時停止して C の新 AP service への 6 GHz 接続を試した。B の scan は C の BSSID を -48 dBm で検出したが、認証は `status 15` で拒否され、C の hostapd は B の認証応答に ACK がなかったと記録した。この起動で TCP 再測定は実施できなかった。B の一時認証設定は削除し、2.4 GHz STA を再開して `COMPLETED`、192.168.3.22/22、reverse SSH active を確認した。無線物理条件・driver・認証処理のいずれが原因かは未確定。

後続の静的照合では、hostapd 2.12 の `src/common/ieee802_11_defs.h`（SHA-256 `cfb1b7760c209b3b2d2fe60faebb2034a0e7e19574bc3f8a0f7a726eb38629ab`）は status 15 を `WLAN_STATUS_CHALLENGE_FAIL` と定義し、`src/ap/ieee802_11.c`（`917d3fbe9cc22c62ec0ffd5ce208dac4d242f0402445802913035f9d47d567e2`）は SAE Confirm の照合失敗時にこの値を応答へ設定する。一方、同ファイルの `handle_auth_cb()` は送信した認証応答が ACK されなかった場合に別途 `did not acknowledge authentication response` を記録する。この2つの表示だけでは、B が status 15 の応答を実際に受信したか、SAE Confirm の内容が不一致だったか、送信経路で失われたかを特定できない。次の切り分けには同一試行の B/C 双方の時刻付き SAE transaction と management-frame TX status が必要である。このソースは挙動解釈の参照であり、C 上の hostapd binary との製造同一性は未照合。

両機の `ethtool -i` と kernel log を照合した。B は firmware build time 20260721002917、`mt7996_eeprom_2i5i6i.bin` fallback、OTP 46 bytes merge。C は 20260311120504、`mt7996_eeprom_233_2i5i6i.bin` fallback、OTP 20 bytes merge。これらは異なる組合せであり、今回の ACK 不成立の原因とは未証明。片方の firmware/EEPROM を他方へコピーしていない。

試験後、A の `apclix0` 接続、隔離アドレス、試験用認証設定を削除し、A の純正 6 GHz AP を UP に復帰。C の試験用アドレスと iperf server も削除した。C の AP と A/B の既存管理経路は維持。家庭 LAN への無線ブリッジや転送は設定していない。

## C号機 AP の運用化

単発試験で使っていた hostapd 2.12 を、C の P44 に `/usr/local/sbin/hostapd-cunit` として配置した。binary SHA-256 は `16e091c6cfb2cc993e85cddb5f1482245d254e7b6ce483cd501fdec74eab54da`。既存の動作済み設定を `/etc/hostapd/cunit-6g.conf` に権限 0600 で配置し、認証情報は報告・GitHubへ記録していない。control socket だけ `/run/hostapd-cunit` に変更した。binary のソース製造 receipt は今回回収しておらず、再現性は別途確認が必要。

`/etc/systemd/system/cunit-6g-ap.service`（SHA-256 `b2f02bcf85774e530ab9b55a4c628ab1296e75487341518ced834db9bbc79cf3`）を追加。有効化し、個体 EEPROM/OTP で PHY を登録する `terminal6-proto2-wifi.service` の後に起動する。kernel release 条件を現行版へ固定し、開始前に `iw reg set JP` を実施する。従来の手動 hostapd を停止して新 service で起動し、`AP-ENABLED`、5975 MHz / 320 MHz、service active を確認した。既存の有線 SSH は維持。

`/etc/systemd/network/30-cunit-6g-ap.network`（SHA-256 `c96e98ade5db567edc1abb05f04a8b6f56c1d7736cb35bc78b33d634f956b9bf`）で AP に 10.77.79.1/24 を設定し、isolated DHCP pool を用意した。router と DNS は広告しない。実際に A の 6 GHz STA が WPA3 SAE 認証完了し、DHCP で 10.77.79.134 を取得、C へ ping 3/3 成功。検証用 A の一時認証設定・アドレスは削除した。C の IPv4/IPv6 forwarding はともに 0 であり、家庭 LAN への bridge/forward はない。

C を計画的に再起動した。新 boot ID `3a5eafd3-f7d5-4ec5-aea7-828e49bc3fcc` で slot A / P44 ext4 / `terminal6-proto2-wifi.service` / `terminal6-wr-ssh.service` / `cunit-6g-ap.service` が復帰し、AP は 5975 MHz / 320 MHz、10.77.79.1/24。A は再認証、DHCP 10.77.79.134 取得、ping 3/3 に成功。AP 自動復帰はこの1回の再起動で PASS。継続運用や別環境での復帰は未試験。

## 優先順位と未達条件

|優先|機能・個体|現状と次の具体作業|判定|
|---|---|---|---|
|1|B/C Wi-Fi 7 AP・実通信|C の 6 GHz 320 MHz AP は service 化し、再起動後のA接続・DHCP・通信まで確認。B/C 組合せは認証ACK不成立と再送・失敗が多い。個体別 EEPROM/OTP、mt7996 driver/firmware、TX queue/aggregationを条件固定の負荷試験で切り分ける。B の 2.4 GHz STA と 6 GHz AP は現 driver の通常 interface combinations で `#channels <= 1`、同時運用は未成立。|PARTIAL|
|2|5+6 GHz MLO、320+160 MHz|A の 6 GHz は 320 MHzだが 5 GHz は現時点 80 MHz。A/B で MLD 表示はあったものの実証リンクは 6 GHz 1本。B/C の複数リンクを扱う driver/firmware と設定・規制条件を確認し、リンク別通信量を測る。単一リンク PHY 速度を MLO 成功としない。|NOT_TESTED（2リンク）|
|3|Ethernet/SGMII/管理|B の LAN3 は家庭 LAN 接続時に 1 Gbps 実効ほぼ上限。現在は WR9500N LAN3 有線 SSH と独立した2.4 GHz tunnel SSH の両方が成功。C の LAN3 は carrier 1 Gbps、管理 SSH 有効。C LAN2 は carrier なしで物理配線・ポート対応が未確認。2.5 GbE 対向機が確保できれば実効上限を測る。|管理PASS / 帯域PARTIAL|
|4|eMMC/P44|B/C は短時間 256 MiB のほか、1 GiB 直接読み取りも実施。B 約142.6 MB/s、C 約156.5 MB/s。書き込み、電源断耐性、rail 証拠は未評価。稼働 rootfs の raw 書き込み試験はしない。|PARTIAL|
|5|PCIe/MT7996・USB|C の PCIe 接続幅は以前 x2 を確認。B USB は xHCI root hub 480 Mbps と 20 Gbps/x2 が列挙するが、外部速度試験用デバイスなし。A も USB root hub のみ。実機器を用いた転送と継続負荷で別途測定。|PARTIAL|
|6|CPU/KVM/熱・電力|B/C 4 CPU online。C に `/dev/kvm`、API version 12、B にも device node。B の QEMU 10.0.13 で `virt,accel=kvm` の停止状態の VM を3秒間保持できた。guest OS 起動・負荷、cpufreq/thermal の持続性能、消費電力は未測定。保護機構や周波数上限を変更せずに測定する。|PARTIAL|
|7|LED/GPIO・周辺機能|C LED 6件列挙。実灯、GPIO、USB外設、UARTの最大性能は未実測。破壊的な入出力や未確認 pinmux を適用せず、仕様と物理観測が必要。|NOT_TESTED|
|8|モデム/CCCI/セルラー|CCMNI node の列挙は MD READY、SIM、LTE/5G通信の証明ではない。ECCCI の未解決 provider と vendor FSD/RPC/NVRAM の権利・API 互換を別工程で解決し、正規手順で段階試験する。|BLOCKED|

B/C の `/proc/config.gz` では `CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y` と `CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y` を両方確認し、`iw reg get` は JP/DFS-JP。A の純正値を B/C にコピーしていない。今回の測定は RF 出力や規制 DB の保護設定を変更していない。

## 実施しなかった変更

slot、boot、P25/P44 image、EEPROM/NV、校正値、modem、認証鍵は変更していない。C の P44 通常ファイルには AP service、hostapd binary、隔離ネットワーク設定を追加した。B の家庭 LAN からの新規 inbound 接続を作るために、家庭ルーター・firewall・VLAN の制限を緩和していない。USB の物理デバイス追加、無線の複数リンク構成は実施していない。C のみ計画的に1回再起動した。

## 後続試験：B–C認証、ストレージ、KVM、管理転送

この節は上記の最初の実測から進んだ事項を記す。Bの有線SSHと2.4 GHz管理トンネル、Cの有線SSHを確認してから試験した。Bに残る永続`wpa-sta6g.conf`は旧SSID・6135 MHz向けで、現在のC AP用設定ではない。Cの現行AP資格情報を表示・記録せず、一時設定をBの`/run`へ0600で配置した。Bの2.4 GHz STAを止める前に自動復旧タイマーを設定し、試験後は2.4 GHz `infra2g`の`COMPLETED`、reverse SSH active、有線SSHを確認した。

|項目|新しい観測|判定|
|---|---|---|
|B→C 6 GHz認証|Cの現在のSAE設定を使うと、Bのwpa_supplicant 2.11は`wifi_generation=7`、SAE H2E、PMF必須で`COMPLETED`。CのAPもstationをauthorizedと表示。最初のpingは3/3だがRTT 25、537、1048 ms。|認証成立、安定通信は未達|
|通信の連続性|B側のbeacon lossが増え、別試行では`WPA: Failed to set GTK to the driver`と`kernel reports: key not allowed`が出た。C側もTX失敗が多い。B側の一時設定、RF、driverのどれが主因か未確定。|PARTIAL|
|短時間TCP|出力を一時的に10 dBmへ下げる試行で、B→Cのiperf3受信は3秒・1 streamで246.7 Mbps、送信側再送9。C→Bは15秒で結果が返らずtimeout。試験中の両側実効送信出力を同時記録していないため、低出力の効果や先行81.6 Mbpsとの差は判定しない。|片方向のみPASS、双方向安定性FAIL|
|MLO|B/CのwiphyはEHT 320 MHzのMCS能力を列挙するが、通常interface combinationsは`#channels <= 1`。A純正は`#channels <= 2`。2リンクの同時association、リンク別通信量は今回も確認できず、B/Cの現構成をMLO対応済みと扱わない。|NOT_TESTED|
|P44通常ファイルのeMMC I/O|B/C各256 MiBのO_DIRECT+fsync書込み後に読み戻し、SHA-256はいずれも`a6d72ac7690f53be6ae46ba88506bd97302a093f7108472bd9efc3cefda06484`。Bは書込み23.7 MB/s、読込み157 MB/s。Cは書込み18.7 MB/s、読込み157 MB/s。試験ファイルは削除。これは稼働ext4上の一回の逐次測定であり、電源断耐性やeMMC生性能を示さない。|読み書きPASS、耐久性NOT_TESTED|
|PCIe/USB|B/Cとも対象endpointのPCIe negotiated linkは8.0 GT/s x2、endpoint maxも8.0 GT/s x2。root portの一部はmax 16.0 GT/s x2だが、endpoint側上限を超えて速度設定できない。BのUSB root hubは480 Mb/sと20 Gb/s x2を列挙。外部機器での帯域は未測定。|リンクPASS、実効帯域NOT_TESTED|
|B上のKVM|Phase 8FのARM64 Image（SHA-256 `ed9d8cf21ca463d799964ffa683b0b0ee120c5458a903a164017949e4ef2876f`）とQEMU用initramfs（`93a020e0d9b83641f3472a771d629b2b92f5760121476c4c2f133d984cbb8c9b`）をBのtmpfsへ照合転送。`qemu-system-aarch64 -M virt,gic-version=3,accel=kvm -cpu host -m 512M -smp 2 -nic none`でLinux 6.18.63の起動と`Run /init as init process`まで確認。30秒の有限試験で停止。ゲストのDebian/systemd起動や持続性能は未試験。|KVM Linux guest起動PASS、systemd NOT_TESTED|
|C管理転送|WR9500Nの`scp-c`は旧ホスト鍵aliasのため失敗した。[差分](WR9500N-C-SLOT-SCP-20261219.patch)で`ssh-c`と同じslot別固定鍵検証へ修正し、`ssh-c`事前probeには標準入力を消費しない`ssh -n`を追加。C Aの`/run`へ転送・読戻し・`cmp`成功。C B側の転送は未試験。|C AのSCP PASS|

一時iperf3、QEMU guest資産、RF出力変更、認証設定、試験用IPは終了・削除または元設定へ復旧した。Bの2.4 GHz管理接続とCの6 GHz 320 MHz APは継続し、Cの送信出力表示は23 dBm。slot、起動イメージ、firmware、校正値、regulatory.dbの検証設定、モデム状態は変更していない。モデムはCCCI node列挙のみで、MD READY・SIM・通信は未証明。LED/GPIOはbrightnessの読取りのみで、実灯・信号動作は未確認。

WR9500Nの管理wrapperソースはローカル`wr9500n` repositoryのcommit `2968935f185e14033216bd32f2192ae7fe1b24c6`にも保存した。このrepositoryにはGit remoteが設定されていないため、公開GitHub上の再現資料は上記の差分とこの報告書である。

非公開の試験ログは`/home/masataka/private/cunit-wifi-test-20261219/`に保存。BのwpaログSHA-256 `a693a8f2d96e73c53bf0bcfbb316d680327255a1fe6666576172d7dc6d492f83`、KVM guestログ`07d416ea640a7ddc9017402a6eb52cefec665fafef6346f60dcf8345386fc99b`、短時間TCP記録`92bca5ed5d664767e35f5e05ca770a9fc126c3b8e49830a036e7a8ea841d79e9`。公開リポジトリへ生ログや認証情報は追加していない。
