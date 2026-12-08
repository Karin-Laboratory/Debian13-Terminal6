# RG620T SDK・Stage10・C kernel 技術照合（2026-12-08）

## 1. Executive Summary

| 項目 | 判定 | 結果 |
|---|---|---|
| RG620T資料回収 | PASS | 所有者のprivate research vaultにあるSDK一式を特定。必要箇所だけ抽出して調査 |
| Runtime比較 | PARTIAL | SDK版FSD/RPCはStage10版と同一compiler stampだが、両実行ファイルのSHA-256は異なる |
| ソース発見 | PASS | SDKにFSD/RPC/libccci/libnvram/libfile_op/mtk_netagentのソースがある |
| 権利確認 | BLOCKED | FSD/RPC/libccci/NVRAMのソースにMediaTek proprietary/confidential表示。package license metadataとファイル表示にも不一致 |
| C kernel provenance | BLOCKED | source commit/config/receiptはあるがretained archive実物とprivate recipeが未回収。実機P25内Image/DTBはunsigned proofと不一致 |
| CCCI ABI適合 | BLOCKED | 参照kernel sourceとSDK API間に具体的な ioctl/device lifecycle の不一致候補。参照sourceと実機imageのjoinなし |
| QEMU再実行 | NOT_TESTED | Phase 3で同一loader smokeを実施済み。Phase 4では同試験を重複実行しない |
| MD READY / LTE data path | BLOCKED / 分離 | FSD/RPC/CCCI READYはMED DMA/DPMAIFのdata pathと別gateとして維持 |

本書はホストに保存済み資料の検査記録である。SDK由来のvendor payload/source、個体データ、NV/EEPROM、秘密情報は公開repoに追加していない。C号機への接続、転送、daemon起動、ioctl、CCCI START、SIM/NV操作、通信、再起動は行っていない。

## 2. Stage10 runtime資産とRG620T SDK

| 資産 | サイズ | SHA-256 | 保存場所・状態 |
|---|---:|---|---|
| Stage10共通runtime archive | 2,411,841 bytes | `f4b80438958896710661bae9d66154a629386af3b84f2f4d7d6b0b5bf357ea7d` | private Stage10 package。Phase 3で全25 member/20 jail ELFを検証 |
| RG620T original ZIP | 9,009,005,169 bytes | `86c5a9c3018fe4653e567f04bbfef2619a213653f665d26dedd6e40657f0301d` | `/mnt/research/incoming/20261130/RG620T.zip` |
| RG620T NA SDK tar.gz | 2,584,759,665 bytes | `71cb137873f272f657f6924800065eb015838b934f2c9bc4293c1bbbe3dedff6` | `/mnt/research/library/modem/RG620T/RG620T/RG620TNA00AAR03A10G55_OCPU_AA01_01.001.01.001_V01_SDK.tar.gz` |
| RG620T NA firmware ZIP | 289,875,554 bytes | `c6f7f5b235aa8e5d201e5f458a86e02cc79608fe92ab7ceb6b12acb562505904` | 同じ展開済みRG620T資料ディレクトリ |

original ZIPとSDK tarはhash計算のみ。SDK tarは同一archiveを重複展開せず、FSD/RPC/libccci/NVRAM/netagentの選択パスを一度だけ `/tmp/rg620t-phase4-inspect` に展開した。調査後の一時抽出物は公開repoへ移していない。元zipのファイルシステム時刻は2026-11-30/12-01付近だが、これは受領日時の独立証明ではない。

`dw5934e.zip`（1,125,351,424 bytes）、`dw5934e_客户_全项目_20260910_安全版.zip`（20,376,321,801 bytes）、`阿里云scg5000全部资料.zip`（124,952,830 bytes）は `/mnt/research/incoming/20261130/` に存在する。今回の優先対象でない資料は展開していない。RG620T由来のソース・recipe・package情報が十分見つかり、追加展開による重複を避けた。

## 3. ELF・依存関係・Stage10対応

SDKのfirmware ZIP中のIPK metadataは両packageを`Version: 1`, `Architecture: aarch64_cortex-a55_neon-vfpv4`, `SourceDateEpoch: 1663310795`と記録し、build pathを`/home/quectel/workspace/Scm_MTK_T830/T830/...`としている。SDK版FSD/RPC ELFの`.comment`はStage10と同じ `GCC: (OpenWrt GCC 9.3.0 r16495-bf0c965af0) 9.3.0`。どちらもBuild ID noteは確認できなかった。

| component | SDK package / executable SHA-256 | Stage10 executable SHA-256 | 判定 |
|---|---|---|---|
| `ccci_fsd` | IPK `1a7ee689b9f6589444c2ec20d3718f1c435258ab7bed938efdb2def26e1cdc9c`; ELF `899f6e8cc96e8b45aac88a924bca33a8612a88f132be0e2dcc2a2a30670934ec` | `d24cadb7eb047f56e531be07af6096e75e6fcc6df018fb596394b56b37b9d95f` | 別バイナリ |
| `ccci_rpcd_com` | IPK `e13fb0b161bacce7822aa1bdfa9573d8f6521d86fcac6f20b208554b5d28f76e`; ELF `203caa66cdada6a96d52d425bb098f7a874a729f0208b91d30cc94d5f14db98d` | `ab6322bc2bcdf7a5dd3c48252455d031a44d6cbdf18726b1a6afb71919ccb07f` | 別バイナリ |

同じGCC stampはcommon build-toolchainの手掛かりだが、同一ソース、同一build recipe、同一ABIの証明ではない。SDK package metadataはFSDに`libc, mtk_nvram, libubox`、RPCに`libc, libccci, uci, libuci, libubox`を要求する。Stage10版はPhase 3台帳に記録した20 ELF closureと別個に扱う。FSD SDK package control記載は`ccci_fsd` source package、RPCも個別source packageを示す。

### 3.1 ソース有無

| component | SDK内で確認した資産 | Stage10関係 |
|---|---|---|
| `ccci_fsd` | `T830/mtk/package/system/ccci_fsd/src/ccci_fsd.c`, headers, init script, OpenWrt Makefile | SDK sourceとSDK ELFはある。Stage10 ELFとのsource identityは未証明 |
| `ccci_rpcd_com` | `T830/mtk/package/system/ccci_rpcd_com/src/ccci_rpcd.c`, headers/platform source, Makefile | SDK sourceとSDK ELFはある。Stage10 ELFとのsource identityは未証明 |
| `libccci` | `T830/mtk/package/libs/libccci/src/ccci_lib.c`, headers/platform source, Makefile | SDK sourceあり。Stage10 `libccci.so`とはbinary hash照合未成立 |
| `libnvram`, `libfile_op` | `T830/mtk/package/system/mtk_nvram/src/libnvram/` と `libfile_op/` source, headers, README, license/notice | ソースあり。Stage10 libraryに同一性未確定 |
| `mtk_netagent` | `T830/mtk/package/system/netagent/src/`, data-call test clients, `NOTICE` | SDK sourceあり。Stage10 runtime内実行個体とのhash joinなし |
| `libmipc_msg`, `mipc_wan_cli`, `libql_at`, `libql_mipc`, `libql_qlog`, Quectel RIL | inspected firmware package/tree indexで同一source package/source rootを特定できず | `NOT_FOUND` in inspected paths; SDK全version全archiveへの不存在証明ではない |
| DPMAIF/MED DMA/CCMNI | kernel source tree側には関連driverが存在。SDK userland packageのREADY条件としては未証明 | LTE data-path課題。READYの必要条件とはしない |

SDK full treeの再buildは行っていない。権利が曖昧なFSD/RPC/libnvram等をbuild・移植していない。Build recipeはSDK内にあるが、移植可能な独立OSS package recipeとは扱わない。

## 4. 権利・license台帳

取得元はprivate owner-supplied SDK archive（上表のhash）で、外部URLからの取得日時は存在しない。SDK収録は配布権・改変権の証拠とみなさない。

| 対象 | 根拠（SDK内位置、SHA-256） | A:個人所有機器上のlocal use | B:改変/派生 | C:第三者再配布 |
|---|---|---|---|---|
| FSD / RPC / CCCI headers | `ccci_fsd/src/ccci_fsd.c` `42b44ede…008af8`; `ccci_fsd.h` `305cbc9f…ae4952`; `ccci_rpcd.c` `2ba5fde9…ca36c5`; headersは同directory。各冒頭にMediaTek confidential/proprietary、prior written permissionなしの複製・改変・使用・開示禁止 | **BLOCKED**（当該記載と別契約不在） | **BLOCKED** | **BLOCKED** |
| `libccci` | `ccci_lib.c` `b67291e8…7f4e23` はMediaTek confidential表示。feed Makefile `b800562b…ff775fd` は`PKG_LICENSE:=LGPL-2.0`と記載 | **UNKNOWN/BLOCKED**（license metadataとsource headerが矛盾） | **BLOCKED** | **BLOCKED** |
| `libnvram` / `libfile_op` | `libnvram/MTK_LICENSE` `e2700acb…b381905b`; `libfile_op/MTK_LICENSE`同hash; libfile_op NOTICE `a528b86c…767fef`; ソースにMediaTek copyright/licensing notice | **BLOCKED/UNKNOWN**（別途third-party licenseを取得する条項） | **BLOCKED** | **BLOCKED** |
| `mtk_netagent`一部AOSP-derived utilities | `system/netagent/NOTICE` `5918916b…95868ff`; Apache 2.0 textとAOSP attribution。package全体には別proprietary CCCI integration | **CONDITIONAL**（該当file単位の範囲確認、NOTICE等遵守） | **CONDITIONAL** | **CONDITIONAL**（Apache対象部分だけ。package全体は不可） |
| `libmipc_msg`, `libql_*`, RIL, Stage10 vendor ELF | 個別license/source/NOTICEを今回の調査範囲で回収できず | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** |
| OpenWrt generic infrastructure | SDK `T830/openwrt/LICENSES/`にGPL/BSD/MIT等のlicense files | **CONDITIONAL** | **CONDITIONAL** | **CONDITIONAL**（各fileのlicense/noticeを個別確認） |

ライセンス資料の具体的な公開URL、文書SHA、利用範囲について権利者発行文書が未入手のため、vendor componentsはCLEARへ移さない。MediaTek source commentsは「別途third-party licensesを得る責任」を明記する。`libccci`のLGPL package metadataだけでconfidential headerを打ち消せない。AOSP NOTICEはそのnoticeが対象とするサブファイルの範囲だけに限定する。

## 5. C kernel provenance / payload照合

### 5.1 recovered identifiers and missing build inputs

Receiptの対象は`6.18.63-debian-t6-proto2`。GitHubの公開source commit `56b85307ef8b4b826c1c0172af490e2550a565cf` は対象repoに実在し、`scripts/configure-board-kernel.sh`の変更を含む。これはkernel source全体やbuild recipeそのものではない。private recipe commit `e1254a5cf45131c2200dd12656971e28a2895429`のGit object/repositoryはlocal・GitHub対象repoで見つからなかった。source archive SHA `5ef5e2b440e73b0bea651e1a1bccf8d355c5758d715ff38b737d0109e5b9c211`に一致するarchiveも回収できていない。

保持候補の`linux-6.18.63.tar.xz`はSHA-256 `81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`、KVM baseline `linux-6.18.63-source-1cdda838.tar.gz`は`c0127d88bdf6cb7a6ff9c81563f17dc059ace870c0e1a10e87dee5a1904158f8`であり、指定source archive SHAとは一致しない。これは参照可能な別treeであり、実機image provenanceとは扱わない。GitHub Actions run `43157678521`はsource tests成功、artifactなし。build receiptに記された別run IDは対象repoからartifact回収できなかった。

config hash `a96a7d4f563f828df8b81a1f305c24e37443c1c63be149cf6c894772aacdb9b9`、`Module.symvers`、kernel.release、build logはprivate proto2 proof内に残る。しかしkernel Imageを組み立てた一致source archive + recipe + patch setの一式はない。

### 5.2 signed P25 vs unsigned build proof

host-onlyでAndroid boot-v2 containerを解析し、kernel gzipとDTB sectionを抽出して照合した。

| payload | unsigned build proof P25 `6f6e1a07414b…` | known signed C P25 `74c1c98b31cd…` | equality |
|---|---|---|---|
| P25 full SHA-256 | `6f6e1a07414b1e2f19bb3b8d5b501a78c4fe028621e97f8ac44a360a9d150820` | `74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e` | different |
| gzip kernel section SHA-256 / bytes | `adac6f6174c5e26c19ed9d3e05d325d5588bcd0b38eaf9b8206111e19ce1d57f` / 9,032,397 | `9db338326e1be57f4636fdbd258ecfd862e9beb637a3491245086801a58b202c` / 9,299,877 | different |
| decompressed `Image` SHA-256 / bytes | `b267b233501f76f62f747ed14c1b30b8d0ae01543f71adf87b7181b0640b7dde` / 18,962,440 | `141b6750698cb362169cc150974b3464577d6ab5fa98aa941449fc3990c8ad00` / 18,921,480 | different |
| raw DTB SHA-256 / bytes (64-byte prefix excluded) | `f9f24ba152d6714626b6c79c205cf190b3875629ef60d73357c769d2d2ea10e3` / 148,765 | `a6bef90e18c0a16934e6c4196fea60408a1fed08b6ef9b62c7fbe5d7c5632d91` / 148,753 | different |

The current P25 exact-image hash comes from the owner-provided known signed P25 evidence and its local acceptance artifact, read only. It does not establish that the receipt's unsigned P25 was its predecessor. Extracted payloads disprove byte identity between this signed candidate and the unsigned build proof. Files named `Image` in retained source-build directories also hash differently from both extracted images. Therefore receipt fields cannot be joined to current C P25; provenance is **BLOCKED**.

### 5.3 kernel subsystem review status

Candidate Linux 6.18.63 source contains `drivers/misc/mediatek/eccci`, FSM, CCIF and DPMAIF code, `ccmni` net code and relevant DT/property paths. The receipt/config confirms ECCCI-related configuration, but that does not bind these candidate files to the booted Image. SDK T830 kernel-side 5.4 CCCI source also exists. 6.18.44 MED DMA patch is not applicable evidence for 6.18.63. reserved-memory/DMA/IOMMU/IRQ/DT and FE reset crosswalk remains **PARTIAL** until the exact source+DTB+Image chain is recovered.

## 6. CCCI API crosswalk (candidate source only)

SDK source SHA-256: FSD `42b44ede39e9f67dd15c54792e62ae40b5b9e8c98020ffb074769f4f8b008af8`, RPC `2ba5fde9bd5c1e7129cb86f766724635b1c8fdcbfd3c88beb06cefd790ca36c5`, libccci `b67291e82803d5c834df11ffb75e750a7b5057b5780c37740f78d81e3f7f4e23`, SDK CCCI header `e4bd3eafa3607ff2fc1bf0a30c92b643f49e3435ea6830a7e7023cd5a8be550a`. Candidate kernel evidence files and hashes are in the private source tree at `/home/masataka/private/debian13-proto3-build-20261112/kernel/drivers/misc/mediatek/eccci/` and differ in provenance status from the booted P25.

| function | SDK userland contract | candidate 6.18.63 kernel source | result |
|---|---|---|---|
| FSD state | `CCCI_IOC_GET_MD_STATE = _IOR('C',1,unsigned int)`, source calls `ioctl(fd, ..., 0)` and consumes ioctl return | FSM handler uses `put_user(...,(unsigned int __user *)arg)`; expects a valid userspace pointer and returns copy status | **MISMATCH candidate**: null argument yields `EFAULT`; Stage10 binary source lineage still unproven |
| FSD transport | `/dev/ccci_fs`; `K` magic, GET_INDEX `_IO('K',1)` = `0x4b01`; SEND `_IOR('K',2,unsigned int)` = `0x80044b02` (READ, encoded size 4). Legacy path passes `fs_stream_msg_t { length,index }` (8 bytes) by pointer. ECCCI stream path uses `write()` instead of these legacy ioctls. | candidate port config registers `ccci_fs` as generic char port, with read/write transport; generic ioctl dispatches FSM ioctl, which has no `K` FS commands and returns `ENOTTY` for unknown commands | **legacy ioctl unsupported candidate; stream framing still unverified** |
| RPC transport | `/dev/ccci_rpc`; `R` magic, GET_INDEX `_IO('R',1)` = `0x5201`; SEND `_IOR('R',2,unsigned int)` = `0x80045202` (READ, encoded size 4). Legacy path passes `rpc_stream_msg_t { length,index }` (8 bytes) by pointer. ECCCI stream path uses `write()` instead of GET_INDEX/SEND ioctl. | candidate port config registers `ccci_rpc` as generic char port, with read/write transport; generic ioctl dispatches FSM ioctl; no `R` ioctl implementation was found | **legacy ioctl unsupported candidate; stream framing still unverified** |
| state monitor node | SDK looks up `/dev/ccci_md1_sta`, reads `md_status_event`, and reads `/sys/kernel/ccci/version` to select legacy/stream transport | candidate FSM registers `ccci_monitor`; no exact symlink rule to `ccci_md1_sta` was recovered. Its monitor open path allows only one concurrent opener (`usage_cnt` returns `EBUSY`) | **name mapping / simultaneous daemon opens BLOCKED** |
| open/close lifecycle | SDK daemons hold monitor fd while running | candidate monitor close routine calls `force_md_stop()` | opening and then closing this candidate node is **not** a harmless read-only check |
| start/control | CCCI FSM commands `DO_START_MD=_IO('C',13)` and start-request `_IO('C',11)` are distinct; READY follows HS1/HS2 transition, not ioctl acceptance | candidate kernel checks caller identity for DO_START and enqueues FSM start; it then gates, initializes, handshakes and only later enters READY | no START issued; API is not a current authorization |
| NVRAM/DRDI | RPC source accesses `/dev/block/md1img` and prepares DRDI data; FSD depends on mtk_nvram/file_op and serves modem filesystem requests | matching target partition, file roots and C node behavior not established | READY-before side effects/necessity **BLOCKED** |
| MIPC | SDK netagent source uses `libmipc_msg` messages for activation/deactivation and network indications; external control is a later layer | exact Stage10 MIPC source/protocol and C READY endpoint mapping not recovered | **BLOCKED** |

The existing M0 record (from an earlier authorized host/device inventory, not repeated here) reports ECCCI/CCIF and DATA_PLANE_TYPE=3 config, 21 CCMNI nodes, and Linux modem state `md1:0`. It does not include the CCCI version-string result or bind the candidate source to current P25. Therefore SDK ECCCI stream mode is plausible but unconfirmed; legacy ioctl differences cannot alone determine current compatibility. The concrete unresolved risks are FSD's null-argument state ioctl, the monitor node alias/single-opener/close behavior, and stream framing/open/close semantics for both daemons.

Candidate-source hash joins are intentionally not called actual device API compatibility. Do not open/close the status device to “check” because the inspected candidate source has a close side effect. No daemon, ioctl or node probe was executed.

## 7. Trust anchor

Phase 3 Ed25519 verifier remains fail-closed. This SDK/runtime investigation discovered no managed public key, independently confirmed fingerprint, key owner, validity interval, or revocation endpoint. A repository-contained key cannot become trusted solely by inclusion. Production trust anchor and signed legal/provenance attestations remain **BLOCKED**. No private key was generated and no signature was created.

## 8. QEMU再現性

Phase 3 evidence continues to apply: the two recorded bubblewrap/QEMU runs used exact Stage10 archive `f4b804…57ea7d`, 10-file hashes, read-only root, private `/dev`, isolated namespaces, no host network/device/block/NV/SIM/modem endpoint, finite timeout. FSD and RPC exited 255 when isolated CCCI endpoints were absent. Existing traces and hashes are preserved in `CUNIT-MODEM-MIN-READY-QEMU-20261208.ja.md` and the Phase 3 inventory. This is loader/dependency/initial path evidence, not daemon success, API compatibility or MD READY.

Phase 4 did not repeat the same successful loader smoke. No new trace or trace-size claim is added; 8675/other sizes remain associated with their specific runner records in the existing trial log.

## 9. Unresolved items and implementation choices

1. Recover the actual private recipe commit/tree and archive with exact SHA `5ef5e2…9c211`; retrieve full build log, patch series, config, Module.symvers, modules and receipt provenance in one joinable set.
2. Use the exact signed P25 SHA `74c1…936e` as the payload reference; explain the Image/DTB mismatch against unsigned proof before treating source or API analysis as target-specific.
3. Obtain the authorized Quectel/MediaTek written license scope for local execution and modification of the FSD/RPC/NVRAM stack; resolve `libccci` metadata/header conflict. Keep redistribution as a separate explicit grant.
4. Compare actual kernel source APIs and device-node lifecycle with Stage10 binary (not just SDK source); first resolve FSD FS ioctl and RPC stream ioctl mismatches statically.
5. Once provenance/rights are clear, build a host-only ABI conformance harness with fake endpoints. Never use the real status-node open/close as a test; any future live use requires a separate owner gate and lifecycle-aware plan.
6. Treat MD READY as its own control-plane gate. FSD/RPC readiness inputs and whether either is necessary must be established from exact source/logs. Keep SIM READY, registration, PDN/IP setup, and LTE data separate. MED DMA/DPMAIF/CCMNI belongs to data-path investigation unless evidence proves READY depends on it.

### Alternatives

| candidate | effort | feasibility | unresolved |
|---|---|---|---|
| Rebuild SDK FSD/RPC | low-to-medium after rights | source/recipe exist | express proprietary terms; target ioctl incompatibility |
| Debian port of SDK FSD/RPC | high | possible after license and target-source join | vendor NV/file-op semantics, path layout, binaries/ABI |
| minimal CCCI userspace implementation | medium-to-high | viable if documented target kernel contract is stabilized | CCCI FS framing, monitor lifecycle/side effects, RPC stream ring protocol |
| official SDK API adapter | medium | promising for post-READY network/SIM control; QuecOpen guides/docs exist | RG620T is a Quectel SDK platform, not proof API applies to C terminal firmware; component license/daemon availability |
| public OSS | medium | generic user tools exist, but no equivalent exact integrated CCCI FS/RPC implementation was found | integrated SoC transport semantics and vendor modem protocol |

The shortest technical path is first to restore the exact P25/source/recipe join and identify the CCCI version/node lifecycle the image actually builds. Then resolve FSD state-query semantics and validate stream transport using synthetic-only host tests. No READY-enabling code is certified by this phase.

## 10. 次の実装ゲート

1. Owner supplies/locates the exact source archive, private recipe commit and build artifact mapping to signed P25 payload; independently hash-check them.
2. Rights holder confirms A local execution, B modification/rebuild, and C redistribution separately; record the actual written evidence hashes.
3. Build a synthetic-only ioctl conformance suite for state/FS/RPC API and monitor open/close lifecycle against the exact target source. Do not access the device.
4. Select either licensed/rebuildable FSD/RPC or an independently designed minimal CCCI adapter. Preserve C runtime/bundle gate.
5. Only after those gates, request separate user approval for a bounded, lifecycle-aware MD READY experiment. SIM, registration, PDN, LTE data, and RF remain subsequent distinct approvals/gates.

`CUNIT-MODEM-EVIDENCE-INVENTORY-20261208.ja.md` にPhase 4 evidence deltasを追記する。
