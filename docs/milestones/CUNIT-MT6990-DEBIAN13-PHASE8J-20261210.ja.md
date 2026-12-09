# CUNIT MT6990 Debian 13 Phase 8J 保存記録

保存日: 2026-12-10
Milestone ID: `CUNIT-MT6990-DEBIAN13-PHASE8J-20261210`
Kernel release: `6.18.63-cunit-mt6990-exp3-sgmii8j`
対象repository/branch: `Karin-Laboratory/Debian13-Terminal6` / `codex/cunit-modem-debian13-20261208`
基準commit: `9bc27c596b8c57701fe6619cd5425c1c98c71116`

## 保存結果

**総合判定: PARTIAL。`PERMANENT_ARCHIVE_PASS`ではない。** 製造sourceと成果物をprivateなローカルarchiveへ集め、圧縮・展開・全hash照合を実施した。一方、ホストには物理diskが1台しかなく、作業環境ポリシーによりNASへアクセスできない。独立媒体/NAS backupは0系統で、同一disk上のコピーは独立backupではない。

- Archive directory: `/home/masataka/archives/CUNIT-MT6990-DEBIAN13-PHASE8J-20261210`
- Compressed archive: `/home/masataka/archives/CUNIT-MT6990-DEBIAN13-PHASE8J-20261210.tar.zst`
- Compressed size: **700,220,893 bytes**
- Compressed archive SHA-256: `316bfece201a8700f928ab2b59796339d522d0c27296c7a5993e63fd6785165e`
- Uncompressed archive tree: **3,091,343,890 bytes**
- Files: **113,413**, symlinks: **2**, manifest entries: **127,361**
- Logical copies include existing private source, archive directory, and tar.zst; all are on `/dev/sda1`. Independent physical copies: **0**.

## 検証

- Archive internal `SHA256SUMS`: **全113,411 listed files PASS** (SHA list excludes itself; it includes `MANIFEST.json`).
- Fresh extraction test: **PASS**, manifest's 127,361 path/type/mode/size/hash/symlink entries had **0 errors**; the archive checksum sidecar also verified. Extraction was removed after verification; the verification log remains outside the archive at `/home/masataka/archives/CUNIT-MT6990-DEBIAN13-PHASE8J-20261210-restore-sha256.log`.
- Upstream source tarball SHA-256: `81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`; `xz -t` passed. Detached signature is present, but GPG verification is **NOT VERIFIED** because the required public key was unavailable.
- Repository unittest: **53/53 PASS**. The first invocation from outside the repository had an import-path error; rerunning from the repository root with `PYTHONPATH=.` passed.
- Kernel clean independent rebuild/reproducibility: **NOT TESTED** as part of preservation; this task intentionally did not rebuild.

## 保存範囲と限界

保存物にはLinux v6.18.63 pristine tarball/signature、Phase 8J applied source tree、Phase 8A/8B patch collections、Phase 8I patches、Phase 8J DTS integration diff、build output、Image/DTB/modules/initramfs、P44 module overlay、build/QEMU/test logs、receipts、license/provenance notes、Phase 8A–8J public reports、および取得可能だったtoolchain `.deb`が含まれる。適用済みtreeが最終ソースの正本であり、patch collectionsは記録された範囲での再構築補助である。Phaseごとの独立patch series完全性は未証明。

P44 rootfs clone/test disk全体、P25、個体NV/EEPROM、SIM、校正データ、秘密鍵・認証情報は含まない。initramfs `source-root`の`dev/console`と`dev/null`はdevice nodeのためコピーされず、initramfs再製造材料に欠落がある。build output source配下の絶対symlinkは元private build pathを指すため、別ホストで復元後にrunbookに従って修正が必要。toolchain package archiveは一部のみで、全build依存packageを固定debとして保存できていない。

アーカイブはprivateのまま保管する。ソース/patchの権利状態は未確定であり、保存は公開・再配布許可を意味しない。

## Phase 8Jで固定した到達点

- Image SHA-256: `cf21cc54c1250e336fa9ee196e3a09fa0518effb868b7403f247c61204e7df78`
- P44 Ethernet candidate DTB SHA-256: `56f6dda296c33749fc7307515912252752d102d63f09aefda40337c7e59ddffc`
- initramfs gzip SHA-256: `181e6f2b1635db2d378a696b9764647568b7ae40d7054cacf2641b21c2c87e2d`
- ARM64 Image, MT6990 providers/Ethernet/SGMII/PCIe/MT7996 host compile/link、21 modules vermagic/dependency closure、readonly root handoffとsystemd PID1 QEMU generic-virt試験はPhase 8J reportに記録。
- QEMUの成功はMT6990実機起動を示さない。実機操作・起動署名はなし。
- eMMC rail/GPIO/電源順、SGMII利用条件・Air6適合性、ECCCI 31/33と5 provider依存、LK正規製造/署名、実機起動は未解決。

詳細なmanifest、復元runbook、hash一覧、ログはprivate archive内に保存した。圧縮archive hashはarchive directory内manifestとは別にこの記録と`.tar.zst.sha256` sidecarで固定する。
