# Phase 9B：unsigned P25署名記録

## 結果

所有者が個別に承認したunsigned P25（SHA-256 `9934ba387c14e8d5f033cee7cdef15afd536498cc3c8556c968950f04e49f9b1`）を、記録済みの保護された署名workflowで署名した。署名済みP25のSHA-256は `6b20ebfa1549fc916b2f7fe7f879cee5fb1408a2c344372fb42e33ed3229d864`、サイズは33,554,432 bytes。

独立検証receiptは `CUNIT_PHASE9B_SIGNED_P25_INDEPENDENT_RSA_PSS_PASS`、`signed_body_unchanged: true`、`physical_boot: NOT_TESTED`、`device_action: NONE` を記録する。Actions artifactと非公開Draft Releaseから回収したP25は完全一致し、両方のreadback hashは署名済みhashと一致した。

## 実行記録

- 保護された署名workflow: `Karin-Laboratory/SBAT6A-Offline-Archive` run `48435470818`（成功）。workflow source commit `72848acb5ba0e5d6e3ee74aad4911829592b7bfe`。
- workflowは専用ブランチへのpushで起動した。承認済みunsigned P25の完全SHAを入力側と署名側の双方で照合し、不一致なら署名工程へ進まない構成だった。既存の保護されたself-hosted runnerと、履歴上の固定commitの署名・検証コードを使用した。
- 署名前に32 MiBのboot v2構造とImage/DTB/initramfsの対応を確認した。独立receiptに記録されたImage SHA-256は `cf21cc54c1250e336fa9ee196e3a09fa0518effb868b7403f247c61204e7df78`、DTBは `56f6dda296c33749fc7307515912252752d102d63f09aefda40337c7e59ddffc`、内蔵initramfsは `71105c271a2ef512634882399204d24fa5e9fe16472f4d0c292cc39c0084094b`。今回のPhase 9D DTBとは別物である。
- 署名済みP25は署名器の独立RSA-PSS検証を通過した。unsigned bodyが維持され、末尾の署名領域だけが追加されたことを検証した。
- 独立receipt SHA-256は `334a5c88aa49414ffc0163f6cc2eed2c23d6314a30be4f9f780eb9c356d07a00`。ローカル保存物の署名済みP25全量SHAは上記結果と再照合した。
- 成果物とcrypto receiptはアクセス制限された `/home/masataka/private/cunit-phase9b-20261210/signed-output/receipt/` に保存した。binary、receipt、鍵、署名資料は公開repositoryに含めない。
- signer側の非公開Draft Release `debian13-cunit-phase9b-signed-9934ba38-48435470818` とActions artifactを保全先とし、双方から署名済みP25およびreceiptを読み戻して一致を確認した。

## 判定境界

署名・暗号検証はPASS。これはAir6 LKによる受理、C号機との適合、起動成功を証明しない。物理起動、eMMC/P44、SGMII、管理LANは未試験である。C号機への接続・転送・書込み・slot変更・再起動、modem/SIM/NV/EEPROM操作、無線送信は行っていない。実機投入は署名とは別の承認・受入ゲートで扱う。
