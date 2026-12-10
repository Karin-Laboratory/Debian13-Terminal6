# C号機 Phase 9C：LK/MedMCU起動失敗の切り分け

更新日: 2026-12-10  
対象: Phase 9B signed P25、SHA-256 `6b20ebfa1549fc916b2f7fe7f879cee5fb1408a2c344372fb42e33ed3229d864`  
状態: slot B stock Linux 5.4.238で稼働。今回の作業では実機操作なし。

## 結論

今回の失敗はLinux kernel開始前、LKのMedMCU loader内で発生した。Linux、initramfs、P44を原因とする証拠はなく、これらは修正していない。

最も強い技術的手掛かりは、Phase 9B candidateのFDTが既知の起動成功P25のFDTより大幅に小さく、成功FDTに存在するMedMCU nodeとそのloader向けresource記述を含まないこと。この差はassert発生位置と整合する。ただし対象C号機LKのソース、assert式、Phase 9B全UART raw logがないため、root causeは**強い仮説であり未確定**とする。assertの行番号だけから「欠落nodeが直接原因」と断定しない。

## 証拠とログの可用性

### Phase 9B receiptから確認できる事実

`/home/masataka/private/cunit-phase9b-device-run-20261210/device-execution-receipt.md` に次を記録している。

- boot_aへの署名済みP25書込みと全量readbackは一致。候補SHA-256は `6b20ebfa1549fc916b2f7fe7f879cee5fb1408a2c344372fb42e33ed3229d864`。
- 最初に記録された異常は `DEBUG ASSERT FAILED at (platform/mediatek/common/medmcu/medmcu_loader.c:48): 0`、直後に `HALT: spinning forever`。
- watchdog reset後、preloaderはA retry=4 / success=0を記録し、slot Bへ自動復帰。stock B Linux 5.4.238の起動、最終 `bootslot=b`、A success=0 / B success=1を記録。
- Linux kernel、P44 root handoff、systemd、Ethernet、Wi-Fiは到達していない。したがってLinux段階またはP44段階の失敗ではない。

### UART raw logの不足

Phase 9B device-runディレクトリにある`uart-raw-test.bin`は26 bytesの`UART-RAW-TEST-20261210-OK`で、boot logではない（SHA-256 `18382a6d0910eb054912c13ad946255a56474ff8fdefed64a93c3b5f96255bb8`）。同ディレクトリにassert前後を含む全UART captureは見つからなかった。従って、assert直前の最後の正常初期化段階、MedMCU loader以前のwarning/error、watchdogまでの全シーケンスはreceiptから独立に復元できない。今回の根拠はreceiptの転記内容に限定される。

このため、今回の起動で最後に正常終了した細かな初期化stepは**不明**。記録から確実に言える上限は「実行がLKのMedMCU loaderに達した」こと、最初に保存された異常はloader内assertであること。署名検証、DTB選択、MedMCU image parse/authenticationのどこまで通ったかは断定できない。

## 正常記録との比較

Chappie-Memoryの2026-11-19記録`c-unit-debian13-v14-earlyboot-p25-trial-2026-11-19.md`は、別の署名済みP25で以下を報告する。

1. LK/MedMCU証明書・header・image認証が通過。
2. MedMCU payload load完了（記録値 1484 ms）。
3. `boot_linux_fdt`、ATF `el3_exit`、Linux/initramfs開始を確認。

これはMedMCU loaderを通過した過去の経路例であり、Phase 9B候補の成功を意味しない。文書に記載された当時のraw UART pathは現在のhost上に存在せず、今回は要約文書だけを参照した。

## FDTの読み取り専用比較

Phase 9B P25は既存の読み取り専用copyを標準boot-v2 parserで展開した。Phase 8Jの原本は変更していない。

| 対象 | FDT SHA-256 | FDT bytes | 観察 |
|---|---|---:|---|
| 起動実績を記録した旧P25から保存されたreference FDT | `a6bef90e18c0a16934e6c4196fea60408a1fed08b6ef9b62c7fbe5d7c5632d91` | 148,753 | `/medmcu@15f00000`あり |
| Phase 9B / Phase 8J candidate FDT | `56f6dda296c33749fc7307515912252752d102d63f09aefda40337c7e59ddffc` | 10,462 | `/medmcu@15f00000`なし |

旧reference FDTのdecompile結果では、`compatible = "mediatek,medmcu"`、SRAM領域、mailbox register群、5 mailbox interrupt、send/receive table、power-domain、`medmcu_sel` clockを持つnodeがある。Phase 9B candidateにはMedMCU nodeがなく、FDT全体も旧referenceより138,291 bytes小さい。旧FDTの元DTSは入手していないため、decompile結果は元sourceと同一視しない。

この差から、**LK MedMCU loaderがFDT内MedMCU nodeまたはそのresourceを参照し、candidate FDTで必要情報が欠落した可能性が高い**と推論する。ただしLKがline 48で評価した式・参照方法は未確認。別の欠落property、P25/MedMCU payloadの組合せ、DT table/prefix解釈、実行時状態差も残る。

## MEDMCUの役割について

対象Air6/MT6990に対するMediaTekの権威ある公開機能仕様、またはC号機LK sourceは回収できていない。よって「モデム制御を行う」などの詳細機能を断定しない。

利用可能な証拠から限定して言えるのは、LK boot pathがLinux開始前に独立のMedMCU imageを検証・ロードし、完了した過去記録ではその後`boot_linux_fdt`へ進んだこと。旧FDTのnodeにはSRAM、mailbox、clock、power domainが記述されており、少なくともLK/firmwareが扱う補助MCU resourceと整合する。これらは実測ログと保存DTからの記述で、OEM機能仕様そのものではない。

## 障害段階の分類

| 段階 | 判定 | 根拠 |
|---|---|---|
| LK/bootloader | FAIL | MedMCU loader assertとHALTをreceiptが記録 |
| 正式起動仕様適合 | 未確定 | containerのhost構造検証はLK受入れ/DT契約を証明しない |
| Linux kernel | NOT_REACHED | Linux開始ログなし |
| initramfs/P44 | NOT_REACHED | Linuxへ制御移行していない |
| watchdogとslot復帰 | PASS（receipt記録） | watchdog後にpreloaderがBへ自動復帰、B Linux起動 |

## 修正範囲と次ゲート

今回、kernel、DTS、P25、P44、bootctrlは変更していない。Phase 8J永久保存資産も変更していない。Linux側に独立した不具合は確認されていないため、Linux driverやP44の修正は根拠がない。

原因を確定して次の候補を作るには、少なくとも次が必要。

1. Phase 9B試験のassert直前からB復帰までを含む全UART raw logとSHA-256。現hostのdevice-run directoryにはない。
2. C号機に適用されたLK build/source（`medmcu_loader.c`、assert line 48を含む）または正規配布元の同等source/symbol・仕様資料。
3. 既知成功P25のboot-v2 payload、FDT、DT tableと、Phase 9B各対応物を同一手順でreadback/展開した比較記録。成功時LK入力FDTとmrdump等のランタイム書換え履歴も含める。
4. Air6製造元または権限ある配布元から、LKが必要とするFDT node/property、DT table prefix、MedMCU image/partition pairingの正式仕様。

これらを照合してから、Linux用変更とLK用入力FDTの必要条件を分けて候補化する。候補のhost-side静的検査後、別途承認された有限trial・UART連続採取・slot B rollback条件が揃うまで、実機試験は行わない。

禁止された操作（assert無効化、認証回避、署名検証無効化、保護firmware改変）は行っていない。
