# C52　Debian 13で内蔵GNSSの3D測位に成功

2026-12-29。C号機のDebian slot Aで、外部GNSSを使わず3D測位に成功した。初回成功は電源を完全に切って起動した後のRAM試験。その後、[通常再起動・完全消灯後の自動3D測位](https://github.com/Karin-Laboratory/Debian13-Terminal6/blob/main/docs/development/C-GNSS-C52-AUTO-20261229.ja.md) まで確認した。別の機体で作業する場合は [C52c移植手順](https://github.com/Karin-Laboratory/Debian13-Terminal6/blob/main/docs/development/C-GNSS-C52-PORTING-20261229.ja.md) を先に参照する。以下は最初のRAM試験時点の記録。

## 実機で確認したこと

- 純正slot BのLAN2管理復帰を確認し、純正で時刻が8秒間に8秒進み、GPS IRQが188増加、3D継続。別個体の純正Aも8秒間にGPS IRQが423増加し3D継続。位置は保存しない。
- 起動設定の全量一致、停止と消灯を確認してDebianに復帰。rootは今回mmcblk1p44、kernel 6.18.63-debian-t6-proto2、P25は署名済みC49のまま。ext4 errors_count=0。管理LAN2とTailnet経由で同一bootのSSHを確認し、ccmni1のLTEで2往復ずつ成功。起動245秒でサービス準備中、281秒でrunningを確認。
- 17段階の検査とRAMロード。初回ONはgen=1、ack=f、pair=3、sta=1/1/1。自動OFFは11/11、ack=0。GPS割り込み7系統と4デバイスを確認。展開時の所有者IDの不一致を事前検査が検出し、ロード前に停止。失敗記録を残してroot所有で再展開し、ハッシュを再照合した。
- 純正Cの実行ファイル3本・ライブラリ2本・MNL_Config.xmlを照合。別ネットワーク名前空間、純正SquashFSを読み取り専用下層とするRAM overlayに限定。mnld、mtk_agpsd、gnssの順、gnssは引数なし。ttyCMIPC9のclock query、initialized、reply、calibration_readを1.610秒までに観測した。GNSS側のSTART_DONE、NMEA_DONE、UPDATE_LOCATIONを確認した。
- 観測15秒で衛星13機、30秒で18機、いずれも有効測位0。初回の3D測位は30秒超45秒以内、衛星報告20機。60秒時点で28回有効。後に3D測位が160回連続し、この時点の報告は35機。これは報告数であり解に使用した衛星数は未確認。
- GNSSの有効フラグ、fix_mode=3、測位時刻の進行、同一時刻の11列キャッシュ、外部UTC、衛星報告を照合。緯度経度は形式と範囲を検査し、高度・速度の有効フラグも確認した。NTP同期済みのOS時計と独立に比べた9標本で8増分、8,000ms、最大差417ms、IRQ増分316。時刻の差は位置精度の指標ではない。
- 測位継続中にLAN2・Tailnetの各SSHから同一bootを確認、ccmni1を指定したLTE通信が各2往復、損失0。個体情報、座標、補助データ、時刻参照の生ファイルは共有しない。

## 変更と結論

C50で停止した再ON後の読み取りで、今回は同じCFG404=b0c88000を観測し、続くCFG408=4の取得とwake leaseの正常解放まで完了。re_on=1、gen=2、stage=10、checked=7、gate_rc=0、valid=3、timed=f、awake_release_rc=0、awake_sleep_rc=0、awake_state=3。直前の純正3D時の対照値はCFG404=00008000。観測時点が異なるため上位GALS状態の直接比較には限界がある。

C52で変更したドライバーの判定はCFG404の停止条件を0xb000から0x3000にした1点。集約bit15は記録し、方向別bit12/13は引き続き停止条件とする。対応するビットの消去操作、新たな電源書込み、保護の強制解除は行っていない。今回の経路では集約bit15単独を致命的とする診断が進行を妨げていた。過去の全異常再起動の原因や、あらゆる条件でのbit15の安全性を証明するものではない。

Debian試験では純正でmtk_agpsdが保持していたttyCMIPC4、ttyC2、ccci_md1_staを追加せずに成功。外部ネットワークを分離していても、モデム本体は稼働しMIPC9を使用した。モデムの不要性、全てのアシスト経路の不使用、衛星暦がない初期状態での性能は未検証。

## 再現に使った版

- C49 P25 SHA-256 ee8501f412642103779ac6ad82ea7a525fba667cd9ba4780a2eae4d4df43efc0
- C52 conninfra.ko SHA-256 4e45951f9b2da8114542b7830047400e8f0805e3190d87046d37795eb4a67e77
- 試験前の一式 c52-before-position.tgz SHA-256 5912ef511e4e8a1dccbf762c84d0a60d69569b49d6ab6426c8cfd8c83818b051
- NASのTerminal_Pi6_C_GNSS_261229/c52-timeout-classification 以下。固有の起動IDを固定した試験ファイルを別の起動に流用しないこと。
