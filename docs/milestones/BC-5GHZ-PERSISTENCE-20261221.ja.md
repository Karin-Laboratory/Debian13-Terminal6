# B/C 5 GHz 実証構成の永続化と再起動受入れ（2026-12-21 JST）

前報 [B/C 5 GHz 管理経路変更と双方向容量検証](BC-5GHZ-WIRED-MGMT-AND-CAPACITY-20261220.ja.md) の続報。所有者は「目標未達でもベストプラクティスで永続化」を指示した。公開文書にはIP、MAC、SSID、PSK、ホスト鍵、生ログを含めない。

## 結果

| 項目 | 判定 | 実測・読戻し |
| --- | --- | --- |
| Bの2.4 GHz管理STA・逆SSH削除 | PASS | サービス・設定を撤去。再起動後も両unitが`not-found`、5 GHz STAのみactive。有線SSHとUARTは維持。 |
| Cの5 GHz AP永続化 | PASS | 再起動後に5 GHz AP serviceがenabled/active、ch100・80 MHz。旧6 GHz AP serviceはdisabledで、定義は保持。 |
| Bの5 GHz STA永続化 | PASS | Debian slot Aへ戻した後、serviceがenabled/active、Cへ認証済み、5 GHz 80 MHz。管理宛の経路は有線LANのまま。 |
| 再起動後 B→C 1 Gbps超 | FAIL | TCP 8並列、20秒、開始2秒除外で687.5 Mbps。 |
| 再起動後 C→B 1 Gbps超 | PASS | 同条件で1088.3 Mbps。 |
| Bのslot A自動維持 | FAIL | 最初の再起動は純正slot Bへ復帰。正規の起動優先度操作を行い、次の起動でDebian slot A、P44 root、SSHまで確認。5 GHz serviceの失敗とは区別する。 |

## 適用した構成

Cは既存のJP規制・個体校正・署名済みregulatory.db検証を維持し、実証済みのVHT80／ch100 APを標準起動serviceとして有効化した。旧6 GHz AP serviceは競合回避のため無効化し、構成自体は削除していない。現在の1 PHYでは異なる5/6 GHzチャネルの同時APを前提にしない。

Bは5 GHz STA設定とsystemd service、隔離Wi-Fi試験用の静的アドレスを保存し、起動時の自動認証を確認した。Bの2.4 GHz管理STAと逆SSHは停止・無効化後に設定ファイルも撤去し、変更前のroot専用退避をB上に保存した。管理はraspi4経由の有線SSHとUARTで確認した。資格情報を含む設定はrootのみ読取可能とした。

160 MHzはAP側の広告とSTA側の能力の組合せで4-way handshake timeoutを観測したため、永続設定には採用していない。WPA/PMF保護、firmware、EEPROM/OTP、kernel、署名設定は変更していない。

## 再起動と測定の証拠

Cを一度再起動し、5 GHz APの自動起動を確認した。Bは最初の再起動で純正slot Bへ復帰した。UARTから純正OSでslot状態を読み、既存の正規slot優先度コマンドを一度だけ実行して再読戻しし、再起動した。Debian slot AのinitramfsによるP44 handoff、login prompt、厳格なホスト鍵検証による有線SSH、5 GHz STAの自動復帰を確認した。raw misc書込みは行っていない。再起動後も純正Bへ自動復帰する起動管理の条件は別課題であり、恒久的なDebian slot A維持を合格とはしない。

再起動後のB/C間試験は隔離Wi-Fi経路に限定し、TCP 8並列・20秒・開始2秒除外とした。iperf3のC側実体と必要ライブラリはRAMへ置き、SHA-256を照合した。試験後のserver processは停止した。P44の通常ファイル、AP/STA永続設定、サービスは保持した。

| 方向 | TCP実効速度 | JSON証拠SHA-256 |
| --- | ---: | --- |
| B→C | 687.5 Mbps | `3eeacd4fd50b1c1d8f27398132cabb79644971f98d531c7b944e6034fecc1bd8` |
| C→B | 1088.3 Mbps | `2ebd78c46d5154ecbe20c4a1f6516d582d001e3b19c892b48d4f8bb792fb90b9` |

JSON原本と試験コードは非公開作業領域に保持し、公開repoへは掲載しない。C→Bの1 Gbps超は再現したが、B→Cは今回も未達。前報での独立サーバー試験も1 Gbps未達なので、単一iperf3プロセスだけを原因とはしない。

## 2.4 GHzの仕様値

[SoftBank公式仕様](https://www.softbank.jp/support/faq/view/195409)は内蔵無線LAN全体の「最大2.4 Gbps」を記載するが、2.4 GHz帯だけの最大速度は公表していない。現行Debianで観測した2.4 GHzのHE40・4ストリーム・MCS11能力を[802.11axのレート表](https://www.tec.gov.in/pdf/GR3/WiFi_AP_SD_GR_2021.pdf#page=61)に当てはめると、PHY理論値は約1,147.1 Mbps。これは今回の2.4 GHz通信の実測値でも製品保証値でもない。

## 残る課題

- B→Cの送信失敗・AP受信カウンタを同時に解析し、80 MHzでも残る非対称性を切り分ける。
- 160 MHzのEAPOL／VHT能力の不整合を修正してから、両方向1 Gbps超を再試験する。未確認の保護緩和はしない。
- Bのboot managerが純正slot Bへ戻った条件を、5 GHz serviceとは別に解析する。現在のBはDebian slot Aで有線SSH・UARTが使用可能。
- Cの6 GHz APは現在既定起動から外れている。5/6 GHz同時運用は別構成と別試験が必要。
