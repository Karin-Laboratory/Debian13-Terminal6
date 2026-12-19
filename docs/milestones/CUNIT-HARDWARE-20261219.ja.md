# C号機 2026-12-19 実測

slot A、Debian 13、6.18.63-debian-t6-proto2。実機時計にずれがあり日付は作業ホスト基準。変更前の ssh-c、findmnt、sysfs、journalctl -b による観測。

|機能|確認範囲|
|---|---|
|起動|bootslot=a、PID 1 systemd、mmcblk1p44 ext4。4 CPU、MemTotal 1757760 KiB、温度センサー区画13。cpufreq policyなし|
|eMMC|HS400、8 bit、実クロック94999965 Hz、信号1.8 V。帯域未測定|
|管理|SSH公開鍵接続成功。eth1 2500 full、lan3 1000 full、lan3 RX/TX errors 0。実効速度と他ポート未検証|
|PCIe・無線|7990/7991列挙、PCIe 8 GT/s。唯一のfailed unitはWi-Fi。OWN_P26_FIRMWARE_DIRで停止、PHYなし、regulatory.db ENOENT|
|USB・KVM|root hubの公称速度480/20000 Mbps、/dev/kvmあり。外部機器速度・ゲスト未検証|
|その他|LED 6件、CCMNI 21個を列挙。点灯、MD READY、通信は未確認|

[12/8の記録](../CUNIT-P44-PERSISTENCE-20261208.md)では手動PHY登録まで成功。今回のP44では対象firmwareディレクトリが空。以前の成功を現起動に転記しない。

## 実機変更と結果

12/8に適用した保存bundle（SHA-256 50efa0a87dfca76b86d3d2864379e3175048839de78bd7f9a16ead852f635495）を照合。Wi-Fi部分のみ再利用。P44にlinux-firmware 7438c82a12576f158391fe6e213569aad9a6ebd2 の4点とライセンス、台帳を配置し全4点一致。起動スクリプトは /usr/local/sbin/terminal6-proto2-wifi-start（7afb8674e127df12f6ccd18d566d4c0662807f1069dce5df179ebc38c632c20a）。旧版は /var/backups/terminal6-1219/wifi.original に保存。P39は読み取り専用。自機EEPROMをRAM上に展開。初回失敗時の作業ディレクトリは未マウント確認後に /run/wr-wifi19/failed-attempt へ移動。

保存済みupstream regulatory.db（7e236caecd939c8ec98be4870bf30422f28ffef2565a38aaaa2d9ddabd0c2641）と.p7s（50332f0db09b8bcc719235ec4985c27377f2cc2f42abb7b5dcf951866c5a888a）を配置。iw reg reload と JP 設定後に DFS-JP。terminal6-proto2-wifi.service.d/20-jp.conf で起動後にも設定。

- FIRMWARE_SOURCE_PINNED_LINUX_FIRMWARE、PHY_REGISTERED_FROM_OWN_EEPROM。phy0 に2.4/5/6 GHz周波数、EHT managed/AP、6GHz 320MHz能力表示。wlp1s0 DOWN。無線送信、AP、MLO、帯域、再起動後の永続性は未試験。
- Wi-Fi unit enabled/active、failed unit 1→0。管理・SSH active、再接続成功。KVM_GET_API_VERSION=12。
- PCIe 4デバイス全て x2、幅は各上限。速度上限は1件16 GT/s、3件8 GT/s。実効帯域未測定。CPU 0-3 online、各温度の最高観測値66.116℃。周波数固定や熱保護変更なし。性能上限判定には隔離対向機でのLAN/RF負荷測定、USB実機器、長時間温度とI/O測定が必要。

## 追加試験 6 GHz EHT

所有者申告の暗室内。hostapd 2.12 をARM64向けに構築し /run 上でWPA3-SAE、PMF必須、JP、op_class 137を設定。AP-ENABLED、hostapd_cli status で state=ENABLED、ieee80211ax=1、ieee80211be=1、iw dev で AP、ch5 5975 MHz、width 320 MHz、center1 6105 MHz。iperf3 3.18 起動確認。家庭LANへのブリッジなし。

測定時点で接続端末0。Bの移設先が未確定。対向側での受信、EHTネゴシエーション、実効速度は未測定。phy0 の通常のinterface combinationsは #channels <= 1、これだけでMLO可否は確定できない。複数リンクの同時確立とリンク別通信量の証拠が必要。
