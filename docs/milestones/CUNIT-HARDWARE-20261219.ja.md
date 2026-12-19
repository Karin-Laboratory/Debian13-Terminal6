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
