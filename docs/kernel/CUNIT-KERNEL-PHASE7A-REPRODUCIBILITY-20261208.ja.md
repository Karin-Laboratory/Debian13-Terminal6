# CUNIT generic ARM64 kernel Phase 7A 再現性記録

## 対象と境界

Linux v6.18.63 upstream archive SHA-256 `81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`。既知tag commitは`1cdda838e8475edf89b73ff0cc952005dd0b1fa7`。archive署名のGPG検証は公開鍵未入手のため未完了。source manifestは`kernel/SOURCE-MANIFEST.tsv`。DTSは272-byte metadata-only skeletonでありTerminal 6起動用ではない。CCCI driverも含まない。Phase 6成果物とrelease・recipeが異なり、互換性は仮定しない。

## 製造条件

`scripts/kernel/build-cunit-dev-kernel.sh`はarchive、未使用の絶対workdir、未使用の絶対artifact dirを受け取る。archive、config fragment、DTS、patchのSHA-256を検証し、Linux Makefileの6.18.63を確認する。suffixは`CONFIG_LOCALVERSION="-cunit-dev1"`のみで設定し、`make LOCALVERSION`を渡さない。想定releaseは`6.18.63-cunit-dev1`。`LC_ALL=C`、`TZ=UTC`、`SOURCE_DATE_EPOCH=0`、`KBUILD_BUILD_TIMESTAMP=Thu Jan  1 00:00:00 UTC 1970`、`KBUILD_BUILD_USER=terminal6`、`KBUILD_BUILD_HOST=host-only`、`KBUILD_BUILD_VERSION=1`、`umask 022`を固定。debug情報にworkdirが入るため`KCFLAGS`、`KAFLAGS`、`KCPPFLAGS`に`-ffile-prefix-map=$WORKDIR=/usr/src/linux-6.18.63`を指定。`make -j2`。

build hostはDebian 13.6 x86_64。GCC cross 14.2.0-19、binutils 2.44、make 4.4.1、flex 2.6.4、bison 3.8.2、dtc 1.7.2。paholeなし。GCC/binutilsのversionはrecipeが検査する。完全な第三者再生成には同一toolchain・host tool packageとarchive入手先の固定、upstream署名検証が追加で必要。

modules_installが生成する`build` symlinkはprivate workdir絶対パスを参照する開発用リンクなので、そのtargetを確認した後に成果物treeから除く。module file contentsは変更しない。`modules.manifest`はpath、mode、file SHA-256またはsymlink targetを記録する。`BUILD-RECEIPT.txt`には入力・recipe hash・完了時刻を記録する。`SHA256SUMS`は完成した各artifactとreceiptを記録する。build logはprivate領域に全stdout/stderrを保存し、失敗時もexit codeを残す。

## 実行結果

Run 1（`build-run-02`）は2026-12-08 05:13:23〜06:32:12 UTC、exit 0。`artifacts-run-02`でImage `0df2759140b4c80ae0d71e0effb054f88b183a580743bf5cd74628d7825fbd88`、DTB `c3a904aa8834ca6ed8642d41d1b9b70230cc9fdbc9c09f19397e8b43458d13e3`、Module.symvers `1ff8ff5370da46a402318a992db365dc219cbeb6707580fed4c8dac4a863a0c3`、System.map `1401839151475385e0a53abf1e280e4f6d840c7463989d581dbf544265c86a19`、kernel.config `68254b6a6ea64e606f7798254cb7bbc74f200b64d57667f5087234a88ae6bf8c`、modules.manifest `517db76e137ffe47a9e73d03d4e517b7c11e509bb880c5e90e716b8575b9ea31`。1,419 modules、全vermagic `6.18.63-cunit-dev1 SMP preempt mod_unload aarch64`。ARM64 Image magic `41524d64`、Image 41,421,312 bytes。DTB 272 bytes。`SHA256SUMS`および全modules SHA-256の再検証PASS。compiler warning/errorなし。ログSHA-256 `1dedca1378512365c89e2fc9a0404e35647edec6575f185d2a33cc0fa17d4f77`。

Run 2（`build-run-03`）は2026-12-08 06:32:52〜07:50:27 UTC、exit 0。両runのworkdir、build dir、artifact dirは独立。比較ではDTB、Module.symvers、System.map、kernel.configが一致したが、Image (`112bcc08fe67e4a30c0c68db77650dc74efa58cc3fab8b5ce36c5646619657e5`)、vmlinux、modulesが不一致だった。DWARF debug情報に`build-run-02`/`build-run-03`の絶対パスが埋まっていることを確認した。この試行の判定は`REPRODUCIBLE_BUILD_PARTIAL`。Run 2のmodules.manifest SHA-256は`40f10748257b5b8692d477b69484d4d389be190221dced5637da31ee8d8c8357`、log SHA-256は`02ed6c4ffc54278101a3e294778eb6155c5bcb59ccbb92090a5d9b5186646246`。

path normalizationをrecipeへ反映し、`build-run-04`/`build-run-05`でclean build 2回を再実施した。Phase 6成果物と失敗試行のartifactは保管する。

修正版 Run 1（`build-run-04`）: 2026-12-08 07:52:12〜09:09:34 UTC、exit 0。artifact directory `/home/masataka/private/cunit-phase7a-20261208/artifacts-run-04`。Image SHA-256 `4587dd49c674990a843f9e1738feec28abfddd70ef61cc7acaeac393d15c3fa6`、DTB `c3a904aa8834ca6ed8642d41d1b9b70230cc9fdbc9c09f19397e8b43458d13e3`、Module.symvers `1ff8ff5370da46a402318a992db365dc219cbeb6707580fed4c8dac4a863a0c3`、System.map `fa9f3b5ae275503187e0cabb414ad3e840e3f5c31bfdb310ffff5f984822a777`、kernel.config `68254b6a6ea64e606f7798254cb7bbc74f200b64d57667f5087234a88ae6bf8c`、vmlinux `6c505222df886cdc7388bd825ddfe4f27a67dcd9311bdeb6edc014650ea2f838`、modules.manifest `0616f5f2f7d0994818aae0bb2aab29ea720d1e6f2782c13debbcf260b43f0e43`、build log `a87e3c094b4840ca28b42d0d9e47fee60ebcb0227abaf9561bdd526d84c47074`。全1,419 modulesのvermagicは`6.18.63-cunit-dev1 SMP preempt mod_unload aarch64`。artifact再読込検証PASS。vmlinuxと代表moduleに`build-run-04`絶対パスなし。compiler warning/errorなし。

修正版 Run 2（`build-run-05`）: 2026-12-08 09:10:33〜10:27:41 UTC、exit 0。artifact directory `/home/masataka/private/cunit-phase7a-20261208/artifacts-run-05`。Image、DTB、Module.symvers、System.map、kernel.config、vmlinux、modules.manifest、modules.sha256、source-manifest.tsv、STATUS.txtはrun 1と各SHA-256が同一。build log SHA-256 `a0f56bbe0b93637aa5524b0620b1d0a3d98227396920006384bf05c937a77184`、receipt SHA-256 `ecd5fba4891a904d6425fb8fdcbd18a2b6a2a6cc6a8e0c33e4572be831436660`。ログとreceiptは各runの実行時刻・絶対pathを含むため、run間でhashが異なる。両runの全1,419 modulesはvermagic `6.18.63-cunit-dev1 SMP preempt mod_unload aarch64`、compiler warning/errorなし。run 1/2のartifact再読込検証は両方PASS。

`compare-cunit-builds.py`の結果は`REPRODUCIBLE_BUILD_PASS`。比較結果は `/home/masataka/private/cunit-phase7a-20261208/compare-run-04-05.tsv`、SHA-256 `1990afa1a0ca4d038d6bd6099e0532cd50b8c54e4718f055d92e4fc2ff94b040`。全moduleは個別SHA-256とpath/mode/symlink targetを含む`modules.manifest`で一致。receiptはrun 1 `ad8002f32cab4383d48d78d5b1b8092ba68a7d0820bfe4c76ebb6819114ca8ee`、run 2 `ecd5fba4891a904d6425fb8fdcbd18a2b6a2a6cc6a8e0c33e4572be831436660`。完全な各artifact SHA-256は両runの`SHA256SUMS`に保存。公開repoにはbinary artifactを追加しない。

製造環境表は`kernel/BUILD-ENVIRONMENT-PHASE7A.tsv`、patch順序表は`kernel/PATCH-MANIFEST-PHASE7A.tsv`、公開可能なartifact SHA表は`kernel/ARTIFACT-MANIFEST-PHASE7A.tsv`。今回の一致は同一host/toolchainでの2回の独立clean buildを証明する。第三者が別環境で同一SHAを得ることは未検証。archive署名未検証、container image digest未固定、CI未実装の制限を残す。

## 品質確認

既存36件と新規9件、計45件のpytestがPASS。`bash -n`、Python構文、Chappie-Memory INDEXのJSON検証、`git diff --check`がPASS。ShellCheckは未導入のため未実行。host側のみで、C号機への接続・転送・書込み・再起動は実施しない。

## CI

GitHub Actions上の一般runnerはhost toolchain/依存版が変わる。第三者検証用CIはpackage版を固定したcontainer imageのdigestを指定し、同一job内でcacheなしの2つのclean workdirを逐次ビルドし、`compare-cunit-builds.py`で比較する。必要なsource archiveは公開upstreamから取得してhash検査し、private runtimeを使用しない。現時点ではcontainer image digestと公開archive取得経路を固定できていないため、CI workflow追加は保留する。
