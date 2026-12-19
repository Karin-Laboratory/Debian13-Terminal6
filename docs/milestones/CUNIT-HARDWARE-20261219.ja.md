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

## B号機を対向にした実通信試験

所有者申告でBをWR9500N LAN3とUART-4へ移設。UARTで hostname=terminal6-debian-b、bootslot=a、kernel=6.18.63-cunit-mt6990-exp3-sgmii8j-phase9q、root=/dev/mmcblk1p44 を確認。lan3 は1 Gbps full、br-lan=192.168.3.20/24。UARTで読んだED25519 host key fingerprint SHA256:LPkpwp3G+4ezIaGwtXPcrthsNgh6GXNRQdd9EwhZ3E4 はWRの既存pinと一致。WRのVLAN14送信元192.168.3.254からBの192.168.3.20:22に限定したfirewall ruleを追加し、公開鍵SSHに成功。旧B用LAN1設定は試験に使用していない。

CのAPは hostapd 2.12、6 GHz ch5、WPA3 SAE、PMF必須、JP、320 MHz。Bは wpa_supplicant 2.11 で認証完了。Cのhostapd station flags=[AUTH][ASSOC][AUTHORIZED][WMM][MFP][HE][EHT][6GHZ]。試験用10.77.77.0/30を両無線IFに一時設定し、pingは3送信2受信。iperf3 TCP 5秒ではB→Cがsender 93.9 Mbps、receiver 81.6 Mbps、再送850回。C→Bはsender 95.7 Mbps、receiver 96.9 Mbps。後者は最初の1秒に57.8 MiB、その後4秒は0 bytesで不安定。測定中にBのstation表示でrx bitrate 5765.2 Mbps、320 MHz EHT-MCS7 NSS4、tx bitrate 2882.6 Mbps、160 MHz EHT-MCS7 NSS4を確認。これらは瞬間的なPHYリンク速度でありTCP実効速度ではない。

双方向のtx failedが多く、測定後は6 Mbpsに低下することがあった。Bのkernel logにはfallback EEPROMとOTPの一部mergeが記録されているが、通信不安定との因果関係は未確定。両機とも現在のiw phyは通常interface combinationsで#channels <= 1。MLOの複数リンク確立とリンク別通信量は未確認。MLO性能をPASSとしない。

試験後、Bの一時supplicantと試験用IPを削除し、元のwpa-sta5g.serviceをactiveへ復帰。Cの試験用IPとiperf serverを削除。Cの6 GHz APはRAM上で継続稼働。家庭LANへの無線bridge・forwardは設定していない。BのLAN3限定SSH ruleは今後の管理経路としてWRに保存。

## 純正A号機を基準とした追加比較

A号機はWRのWAN側192.168.3.10へ既存の個体別SSHで接続。OpenWrt 21.02.7、Linux 5.4.238、bootslot=b。Aの6 GHz rax0 は6175 MHz、320 MHzで稼働。5 GHz rai0 は現時点のiw表示で5200 MHz、80 MHz。設定profileのEHT_ApBwは6 GHz=4、5 GHz=3だが、設定値を現時点の実際の幅と同一視しない。5 GHzのMldGroupは空、6 GHzは0。現在の純正環境で6+5 GHzの2リンクMLOが成立した証拠はない。

Bの自機EEPROMは読み取り専用の自機stock rootfs_bからRAMへ配置され、SHA-256 903feeb7d4bd5d38ad333b907156f6cc4bea287d679b2ad596bc84bb7a0f4067。Cの自機EEPROMは自機stock領域からRAMへ配置され、SHA-256 22f5caa4400963ecacb840d8acb7c004260b567709b1c09c6e2309a6050d9f28。両機ともkernel logで個体のOTP calibration-free bytesをmergeした記録がある。Aの校正値はB/Cへ流用していない。自機EEPROMが全校正値を含むかと、通信品質への影響は未確定。

BをAの純正6 GHz APへWPA3 SAEで接続した。iw devの接続表示はMLDとLink 2 BSSIDを示すが、観測できたリンクは6175 MHzの1本。Aのbr-lanとBの無線IFに一時IPを設定したpingは3/3成功、iperf3 TCP 5秒のB→Aはsender 442 Mbps、receiver 437 Mbps、再送29回。8秒4並列はsender 396 Mbps、receiver 384 Mbps、再送130回。Bの瞬間PHY表示はrx 10374.3 Mbps、tx 7780.7～9607.7 Mbps、320 MHz、EHT-MCS 11～12、NSS 3～4。TCP実効速度はGbpsに達していない。測定後にA/Bの試験用IP・一時supplicant・iperf serverを削除し、Bの元のwpa-sta5g.serviceをactiveへ復帰。Aの無線設定、slot、再起動は変更していない。
