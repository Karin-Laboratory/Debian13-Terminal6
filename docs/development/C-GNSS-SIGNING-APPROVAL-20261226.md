# C号機 GNSS対応・署名事前承認台帳

2026-12-26、所有者は「C号機でGNSS起動・衛星測位、成功後永続化。カーネル改良が必要と確定した場合は再ビルド。必要な署名を10回分事前承認」と指示した。

承認対象は、このGNSS対応に必要と根拠で確定したカーネル成果物の署名に限定する。既存の署名済みイメージの利用は新規署名として数えない。実行ごとに対象SHA-256、変更根拠、ビルドソース・設定、署名結果、残枠を記録する。個体NV・校正データ・鍵や認証情報は記録しない。

- 使用済み 10
- 残り 0

## 2026年12月29日 10回目 C号機 C49 owned-mask OFF修正

C48通常idle OFFの実測失敗に対し、F38/F3Cのunowned SPM word全体を固定値として比較する条件だけを除いた。最初のunowned値のRAM記録と完了会計は維持。純正5.4 `mtk-scpsys.c` の `scpsys_domain_is_on()` はF38/F3Cを各domainの `sta_mask` でmaskしており（232–250行）、MT6990のMD/CONN/NETSYS maskはBIT0/BIT1/BIT21（2698–2717、2828–2852行）。F38 bit2の意味・所有者は当該sourceで定義されず、無関係とは主張しない。C49はbit2だけの例外ではなく、SPM unowned-mask policyを適用する。

- `offdiag-c49.patch` SHA-256 `403980e4c716c0135c757f7abe51bda55e21d3191307288f6007c55e37f7a86a`、`mt6990-off.h` SHA-256 `f0ddfcc6f8cde24a815dfc108dcb78e7053a897b80551f9f76eeaad466987746`。MD/NET/CONN owned-bit、ACK消失/rebound、E04、AO guards、I/O順回数、timeout、write、return値は保持。
- retained-fault mock/I/O trace一致、全11 phaseのSPM unowned toggle、kernel幅`1UL` host UBSan mock PASS。独立VM build、C48 linked ABI/110 module/DT artifacts不変、modpost output一致、unsigned再組立/再読戻しPASS。
- Image `bcb6d5549d88cf1bb5951a5caf6fe2cdcef7d8a1587bb34df16064e5e8762113`、notes `74b5665a1ae7f6a4dbf8f3bc35ab638ea47178edace627f2e8bdb4bdbbdfa786`、unsigned P25 `cfb213ce0d711081707171810ef2a498bc4cacdd7970ba2ba551e59951709b75`。
- body 9,469,952 bytes SHA-256 `0bde885eebdc37590d0a2706d2f8780c07825a09802fef1046895a821070e542`; DT table `[9320448, 9469265)`, DTB SHA-256 `a6bef90e18c0a16934e6c4196fea60408a1fed08b6ef9b62c7fbe5d7c5632d91`; initramfs SHA-256 `2b0f32b71c88c4550ef29c891d42ae9b3c9e4054c9ed054cf38aa5c0fadd6eb8`.
- [保護署名run 52405306638](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/52405306638)、commit `d91bcc148e0265ce17fe835fd55276b7839e5ea6`。signed P25 `ee8501f412642103779ac6ad82ea7a525fba667cd9ba4780a2eae4d4df43efc0`; receipt SHA-256 `708d0efabe53781cf2af791e168bbbbaf93a1c9b225bea1e559b92b6bea0529b` (1,330 bytes)。receiptのindependent RSA-PSS検証成功、device action NONE、physical boot NOT_TESTED。signed/unsigned bodyは一致し、readback SHAはunsignedと一致。
- target update **PENDING**、runtime **PENDING / NOT TESTED**。この署名はGNSS起動・測位の実証ではない。保護source bundleはNAS `/mnt/research/Terminal_Pi6_C_GNSS_261229/c49-owned-mask/`（SHA prefix/suffix `462a…5c2d`）。

## 2026年12月29日 9回目 C号機 C48 OFF失敗診断

C47のOFF失敗で、既存readl/regmap_read/regmap_write/writelの値と失敗枝を追加I/OなしでRAM記録する限定変更を署名した。制御predicate、I/O順、戻り値は維持。GNSS起動・測位成功の署名ではなく、C48通常再起動後のruntime観測は未実施。

- 完全patch `offdiag-full48-u32.patch` SHA-256 `6ab14620766aab6b359f7c8f8999f0238eda79517c868cd7785dedc39e4b534c`。Image `053bdb746247aae6e8ee6dc0dd69f31a9cb2e3325f38dbdb0665d7757eb54379`、notes `a84640c8a00a48fe4be5f28f0c51f5fb4c202dff9491cf874c8a302119926ad6`。
- 未署名P25 `17dfff359a1ce727a3178acafd878bb2e49e24f12020129a9d032bd90e58066b`、本体9,472,000 bytes `c90aab9696b0bd6e2361711090ab19886e42d7df4413ec61b940a7050fdbaac1`。
- [保護署名run 52397194188](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/52397194188) とreceipt上の独立署名検証成功。署名済P25 `475da1e91d0d36b810fc4d85178c5a8ca5572f08f0d1ac630be268f57415ea0c`、receipt `b29b2fcb8d27d875edf71c775fef1cb5276fc5d8037801dbbc60b1fa34865559`。
- WSLの独立verify-signed48でreceipt、header、DT、Image、notes、initramfs、C47からの6本の単一hash置換を照合。更新後のP25全量読戻しも署名済P25と一致。準備archive `c3671aeab475dff79015b426e5506b8df5dd09fc14c6712d24c5b4745afd15d3`、pending archive `f3f684cf75e98ee5e092b44deca3ba0d202c015d168eda4e4d821587e09195d8`。
- C48通常rebootは予定中。現在はGNSS-unused C47からの通常再起動案で、cold bootではない。GNSS module load/open、サービス起動、fix、永続化をまだ確認していない。残り1回。

## 2026年12月29日 8回目 C号機 cold47

C44の冷間初回ONがCLR前のphase8で停止。純正に存在しない安定判定が実測03を拒否していた。03だけを追加し02は拒否する変更と、正規の単独conninfra利用者による電源管理、電源取得拒否後のGPS強制起床抑止を機外検証した。未実測の候補であり、署名は測位成功を意味しない。

- VM `gnss47-cold3`、`sign47`。Image SHA-256 `05ccbcf5d52e6925e0a44aa4945a94365900d5a3477fbca9bbb0c89ecf3b300f`。
- 未署名P25 SHA-256 `69273c840d7c68901bc1a3615a0888503e36aa276965fdeb47dd36bd89001160`。
- 本体9,469,952バイトのSHA-256 `ec43ed9e37570a8754eba8c6c473dcf76535bbebb2cf302158453f14074d06e8`。
- [正規の保護署名](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/52380081912)と独立署名検証が成功。コミット `e85ea1c2aa8f4aad5432c747ba425920e135108b`。
- 署名済みP25 SHA-256 `478a36a3533a94f55f92bda78ea564a8d3c1a907939087abab8f2a5536bd126a`、receipt SHA-256 `89671981095855048e2efa42720d03ec249ab710c41b464bb03bd587f72585ad`。
- XZ6で再ダウンロードし、全量と展開後Image・notesのSHAを照合。notes `9669ad51674f25ae3c948fb11f49b24443304263c9ef5f2ef6745431ac6bece9`。非公開の下書きrelease。実機書込みと新しい起動は台帳追記時点で未実施。

## 2026年12月28日 7回目　C号機 pair44 revision2

所有者のGNSS対応10回枠と今回のP25署名・更新指示に基づく。第4・第5 CLR間の18読だけを外し、各書込み前後の採時と別ABIの結果記録を加えた。未公開consumerの一回ON/OFF診断。自動保護STA bit6の変動だけで正常な通常OFFを拒否する条件と、実行時に推論リンクを一律拒否する条件を修正。測位は未実証。

- Image SHA-256 `c6a23417d08b298252c062441fe1c155e569ddf74db5d0497657c592d3cb1570`。
- 未署名P25 SHA-256 `154588ad74db63b439417444aa53928b8b4c7a908d6a68d4f78d2a1b3f3d0c76`。
- 本体9,469,952バイトのSHA-256 `e6440d6d727161391518558f27e740cc8d168975e1591a366d33ed93732ded88`。
- [正規の保護署名](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/52286539498)は成功。コミット `170f2d75beef5a59811844d2442f8a335259b577`。署名とRSA-PSSの独立検証は保護ランナー上。
- 署名済P25 SHA-256 `46e83ded6f84e638d2fa8f309a17253405a4f47290204d936f8a4f4706e5e54d`。
- receipt SHA-256 `fcc5a84fbd3c5caf79bde643df145ca6af6510a10bdd1b9d15c5f01168196949`。
- VMの `gnss42-build44-v2`、`gnss44-pack`、`sign44` に保存。非公開の下書きrelease。台帳追記時点では実機書込みと起動は未実施。

## 2026年12月28日 6回目　C号機 window36

quiet28では保護状態の起動4標本の実測時刻を取得できず、起動中の単一観測のためPMIFの導入前後も比較できない。window36は取得済みの起動履歴を記録し、前後各1回のOFF限定測定を分離する。最初の計測に成功しない限り、次の処理を拒否する。電源投入、保護解除、サービスの組込みは含まない。所有者のC向け署名・更新指示とGNSS署名枠を使用した。

- VMの `gnss36-window`、`gnss36-pack`、`gnss36-linkreview`、`sign36`。quiet28に対する[変更差分](../porting/gnss36-source/window36.patch) `4c14a63fa56762d1b888d8d39d0c76f8a7430516f8e6fa3ec48dc431d7d52abc`。設定、DTB、initramfs、110モジュールと公開シンボル10,888件が一致。
- ARM64 Image `92683969d88d14c2f94e2ef178a2ee2eeba0460d086f7ae8f9c2e46f562eff6a`、notes `6b972f42da9241530041adae45618f9c0db970747a19ef1acd6f6dbe6bf37244`
- 未署名P25 `f9b203e45f5cacd569da2eeebf2d7189916bcade95c4bdfe9ecbad2aae063141`
- 署名済みP25 `476c00f3c15088d536271aebb660594c6b5a0f51e24423523da8d35677e36357`
- [保護署名と独立検証](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/52193728634) 成功。非公開入力下書き500157321、出力下書き500158973。本体9,455,616バイトの一致をVMとXZ6で再確認。検証記録SHA-256 `1ec1077cea8f1e4571259c67f66bc68d041317513497d9c5ec91d39778c9d55d`。実機の起動と測位の判定は別途行う。

## 2026年12月28日 5回目　C号機の電源要求観測専用 quiet28

power19では純正と比較するためのSPM要求3語を取得できない。GNSS通電の入口を除外し、OFF時の1回の観測に限定した。VMのgnss28-releasecheckで最終イメージ・命令と読取り範囲を独立確認した。初回通電や保護解除は含まない。

- VM `gnss28-final`、`gnss28-quiet`、`sign28`。差分 `23b1aa441e971dd1e38a5bb3d6b759e3d8b6bcf35b29a758a215a4bdd2aab8fc`。
- ARM64 Image `539f7758c5b4e9b5e83e87fbd195e5cbb12036b95dcd48dfef8645253819c296`
- 未署名P25 `db0d028e4eaeca7fdb71e70b8b7ed0a38f974cbbab9708c2ca60a5a4c32c4820`
- 署名済みP25 `1c48e3a2e64e446ce0d5b718e12bbe77d41a4dd94bac17fcb75b3d57b97fd0e2`
- [署名と独立検証](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/52148721200)成功。非公開入力下書き499841529、出力下書き499843958。両方を読み戻し、9,455,616バイトの本体一致を確認。検証記録 `eee49c93690d486cc939a004184c98686c99fac2154b58d6bd83cf74a8724b77`。残り5回。

## 2026年12月27日 4回目　C号機の完全断後と通常再起動後を区別する power19-cold

完全断時に最初の2点だけNETSYS両ACKが0だった。power16はこの履歴で初回要求が成立せず、通常再起動での試験だけでは車載条件を満たせない。前半は両点ともOFFまたは両点ともON、後半はONを必須とした。CONN残留ONの再利用と自己判断の再投入は禁止のまま。power17とpower16の実機投入は行っていない。

- ソースはVM `power19-cold/`。power17との差分 `2687e51a148f4f36e18b681e2355b89c6bd9d6416331addd23b6c0ba07a1cc7d`。独立レビューは `review4.isEhdA/answer.md`。既存110モジュール、initramfs、カーネル設定とDTBは不変。再組立照合は `pack19/readback.json`。
- ARM64 Image `4d82e60bfeae9590b6341301a2f5f70188d5c2c81a98e9900a103bff13fbd4a0`、notes `59c233023fc858ef460f157c287d4c3765ef855c8217b1ba1d409c612a6b61d9`
- 未署名P25 `a12225926c2655fcff23cb76422812db037902d811146a46d8f6d2795a08d050`
- 署名済みP25 `e8a35014529de35a4fdbbbf93f06845a0cd21d5f4f81e7df96a45b67de7de250`
- [保護署名と独立検証](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/52044005047) 成功。入力Draft 499091808、出力Draft 499093161。先頭9,463,808バイトの本体一致、検証記録SHA-256 `99292f82d362d9bca4762a54cefad7dcbd58359bdb830bd2c4bbd496982f7b7d`。非公開のまま。XZ6で照合後、Cのboot_aと関連4ファイルを更新。eMMC直接再読出し一致。

## 2026年12月27日 3回目　C号機の初回応答の変化と消費者の受入れを検査する power16

power15の実機で初期07から、保護解除の前に01へ変化する現象を確認。純正順でのCLRの前に4標本の安定を要求し、各段の応答を観測する。消費者結合を別の明示段階に分け、登録と電源状態を再検査する。

- VM `power16/power16.patch` は `19d4ea8bf214381541739c69a5ef47e775a6d187c095a3794a900acf3a2ffe48`。設定とinitramfsの変更なし。追加したGPLエクスポート2件を除く既存10,888シンボルと110モジュールの一致を検査。
- ARM64 Image `dc7e68b071c8faab71a80ac472ddd1c0a3587dc6ade492730cca1406ed37f3e8`
- 未署名P25 `9f64eec109d8c0bf7ef86c06e754afc6424ad31f793a50efc9fd6f3d64c449d5`
- 署名済みP25 `1a1974c02891d2a61d10dd90f4023a6b6ce16dcf01dd025738c9c0dda32afc0d`
- [署名と独立検証](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/52030985637) 成功。非公開入力下書き499008906、署名済み下書き499011387、検証記録 `986272a0a66e8c191063b1b80bf70168ee3f2975c83a575bf0945f1987e74d68`。署名対象の本体9,461,760バイトは不変。残り7回。

## 2026年12月27日 2回目　C号機の初回通電を単独で検証する power15

power11の初回履歴と二つの起動での実測は物理OFF、現行genpdは常に論理ON。純正5.4は初期ONを省略する。6.18の正規の電源管理経路で初回通電の必要な状態遷移を確認するため、空ドメイン専用の処理を組み込んだ。GNSSのドライバー結合は拒否する。動作は別途実測する。

- VM `~/private/astra-gnss-20261221/power15/`、`pack15/`、`sign15/`。設定とinitramfsはpower11と同じ。power15.patchは `1743cbe58e42eec475e3f187eb20de1a44a9d041937df7a834985800b351fc97`。
- ARM64 Image `90a2c1792f74602a0159c2d12c92df97d41a23af294cc51a04cb6e8c6110f517`
- 未署名P25 `76d1e6e0b4d04d2d4cc12c6b02fd7b9801bfcef167af2ac39130ee79efe7ee81`
- 署名済みP25 `6911507d194c5b37d4e0422828a4d84fd187d3bfe9aadbcc57a81d7d2fb0955b`
- [署名と独立検証](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/52028747224) 成功。非公開入力下書き498994285、署名済み下書き498996900。9,457,664バイトの本体は不変。検証記録 `0318315e3dd7342080d2923ce49fe212e938d0c8c02122562aa1abd4fa9e8622`。両下書きから読み戻して確認した。残り8回。

## 2026年12月27日 1回目　C号機の起動時観測専用 power11

現行job-108ではMD初期化直前・NETSYS初期化完了時の電源状態を事後に復元できない。純正との比較に必要な履歴を記録する専用ビルド。保護解除前のAO読み取りは実施しない。power10は入力の非公開下書きまでで署名せず、修正版だけを対象にした。

- VM `~/private/astra-gnss-20261221/power11/` の `power11.patch`、`full/linked.sha256`、`pack11/` の再組立結果を使用。job-108と共通の設定SHA-256は `8bddf13ff333271acdfc78dcf1fb70f0e5ee4ac446503f811ffc2fc04bcb7e01`。
- ARM64 Image `4e9732cb12d9473124dfa1881c7b33ce1e36665598b9a0f9afe29a1f65245191`
- 未署名P25 `62fb20786f55eff30b7f431e4d7b869e9635a74ecd4161219e35350720631da4`
- 署名済みP25 `b6ec4683dff9d567a2adc66f58081358c8dff1668df6aa9730817c7b09f98306`
- [保護署名と独立検証](https://github.com/Karin-Laboratory/SBAT6A-Offline-Archive/actions/runs/51986856535) が成功。入力Draft 498703484、署名後Draft 498706286。署名後の本体 9,455,616 バイトに差分なし。検証記録のSHA-256は `b5aaf3532e4f3c32881f391d1381475f91d85edb4835f21da281c45703d64a00`。署名はGNSS測位の実証を意味しない。

まず過去の成功例とA純正の読み取り比較で必要条件を確認し、既存ユーザーランド・ドライバで測位を試す。実測位置・生NMEAは端末内のroot専用領域に保持し、共有記録にはfix状態・衛星数・精度指標など必要な非位置情報だけを残す。
