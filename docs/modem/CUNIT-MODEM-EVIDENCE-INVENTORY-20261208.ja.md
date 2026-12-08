# C号機モデム Stage10 証拠台帳（2026-12-08）

## 1. Executive Summary

対象repo branch `codex/cunit-modem-debian13-20261208`、調査開始commit `9c3fb0bdb2b02ce9b1e6b49c13aa62d3548c9f31`。この文書はホストに保存された既存private evidenceの読み取り検証を記録する。vendor資産はrepoへコピーしていない。C号機への接続・転送・書込み・daemon起動・CCCI操作は行っていない。

| 項目 | 判定 | 要約 |
|---|---|---|
| Stage10 runtime資産 | PASS | exact archiveを発見しSHA-256一致。private保管 |
| ELF解析 | PASS / PARTIAL | 20 jail ELFのhash/architecture/dependenciesを再検証。copyright/build provenanceは不足 |
| 権利確認 | BLOCKED | runtimeに権利文書なし。A/B/Cの許諾はいずれも未確認 |
| Kernel provenance | PARTIAL / BLOCKED | private receipt・source/config識別子・複数image hashを発見。稼働C imageへの完全なjoin/source archive不在 |
| CCCI API適合性 | BLOCKED | C向け正確な稼働sourceとruntime APIの比較が成立せず。daemonは実行せず |
| Trust anchor | BLOCKED | attestation用の管理済み公開鍵、独立pin照合、失効情報なし |
| QEMU再現 | PASS（host隔離smokeのみ） | 既存archiveを用いた2 runner再実行はいずれもFSD/RPC exit 255、endpoint不在。機能成功ではない |
| Attestation | BLOCKED | schema/検証コードはあるが、証拠署名・本番trust anchorがない |
| C専用bundle | 作成しない | 権利/provenance/API gate未達 |
| 実機モデム試験 | NOT_TESTED | 明示された禁止境界を維持 |

記録された署名は署名対象payloadの真正性しか示さず、許諾・provenance・API主張の真実性は根拠資料による別審査が必要である。

## 2. Stage10 runtime資産一覧

### 2.1 archive identity

| 資産 | 保存場所 | サイズ | SHA-256 | 判定 |
|---|---|---:|---|---|
| Test26/Stage6/Stage10共通runtime archive | private package `runtime/test26-ccci-mipc-runtime.tar.gz` | 2,411,841 bytes | `f4b80438958896710661bae9d66154a629386af3b84f2f4d7d6b0b5bf357ea7d` | PASS: 独立再計算で既知hashと一致 |
| Stage6 lineage候補netagent archive | private package `runtime/netagent-runtime.tar.gz` | 431,831 bytes | `a680e028f12df27582a6f4e887487a60881438005f3bfa5d6fcf27b3cd70af7a` | PARTIAL: archiveは特定、Stage10実行個体とのjoinなし |
| Stage10 outer package ZIP | private package `SBA6D-STAGE10-LTE-20261025.zip` | — | `271893e51a9351a5d5a479624c883b16b708584dcddbfd31d29bf50447b5a480` | PASS: hash記録。B固有EEPROM等を含むためC用資産として使わない |
| outer package manifest | package `MANIFEST.json` | 8,641 bytes | `eecfb46f8834214ae51089af50edfbe7d90c067329fd2defdd95ce501446b241` | PARTIAL: private package自身のcontents/provenance目録。利用許諾ではない |

runtime archiveは25 regular members。20個が`jail/`内のuserland ELF、追加でstatic helper類4 ELFと6.18.44向けkernel module 1個を含む。追加helperやmoduleはREADY候補に含めない。

追加memberもidentity確認した（READYの20-file closure外）。

| member | bytes | SHA-256 | 注記 |
|---|---:|---|---|
| `ccci_probe` | 598008 | `fd1c1d73b756820649087d519957a2626610fa0ee533c8da89b0adfd2acb4685` | static AArch64 helper |
| `at_probe` | 709000 | `b11d66b6a8f152482ecfee9c1f79047b66bb4b03aa4efd5689dd8f00abdbff28` | static AArch64 helper |
| `sim_operator_prefix` | 663544 | `bc1c61e05176597b3b896354b767fc9a25b62019a89939a1742928d4cd821c09` | static AArch64 helper |
| `jail_exec` | 598008 | `f8ff5ea70ea89288bf8790f6b814c3b4cc0a6c789aff9a5aeb1f337daa12b286` | static AArch64 helper |
| `sbat6d_modem_probe.ko` | 9744 | `fb081061aea0871df37617716ca379f73fb3201020dac62ac83c4429f770ca57` | package manifest記載ではLinux 6.18.44用。Cへ流用しない |

### 2.2 ELF・依存ライブラリ一覧（20 jail ELF）

20個すべてをarchiveから一時領域へ読み出し、SHA-256と`readelf`情報を照合した。全てELF64 little-endian AArch64 / System V ABI。共有library/loaderはBuild IDなし。`RPATH`/`RUNPATH`はいずれも空。動的実行ファイル3個は`/lib/ld-musl-aarch64.so.1`を指定する。以下のSHAはarchive内member bytesの値である。

| member | bytes | SHA-256 | Build ID | DT_NEEDED |
|---|---:|---|---|---|
| `jail/lib/ld-musl-aarch64.so.1` | 600304 | `4bb3307ec4870e28990e402fe345f431ae8edb3b6438c25d06c029670a535319` | なし | — |
| `jail/lib/libc.so` | 600304 | `4bb3307ec4870e28990e402fe345f431ae8edb3b6438c25d06c029670a535319` | なし | — |
| `jail/lib/libgcc_s.so.1` | 75528 | `528ea74dae6fb569829886caacf4ff32510a520936d251714142758edfd6624c` | なし | `libc.so` |
| `jail/lib/libubox.so.20210516` | 55056 | `61e15d41536ecb6e9e426a12a45d7720334b17715e57305aebabaa2a5c1f7f78` | なし | `libgcc_s.so.1`, `libc.so` |
| `jail/lib/libubus.so.20210630` | 30560 | `407ba07070903246bdff1b651ff12ecbfa184c2c8c1250cd08eb163b6cae3c0b` | なし | `libubox.so.20210516`, `libgcc_s.so.1`, `libc.so` |
| `jail/lib/libuci.so` | 42776 | `001c1e245f7138dea554e6ce070dca500d978c2f2225dc24311c97391cc737be` | なし | `libubox.so.20210516`, `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libdtmf_detect.so` | 27032 | `37f8b45aea1c07042c1439e24ef47e2bfb4dd407e0ad3538bc0b1a8040f0fbcb` | なし | `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libmipc_msg.so` | 43136 | `319db0736cee2dd5d6e4a57551b0e1d0b728b9627e2e33f0bc153d23906e870a` | なし | `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libfile_op.so` | 120520 | `8eb7be48afe35f69a18ec9ae7d8892d183b4fd9931cf0d5d2029b6b3ea08a2cf` | なし | `libnvram.so`, `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libql_at.so` | 30320 | `98f1e907f26239a3e0179986eeccb7c542a02828216cf312460eb63fb24b738f` | なし | `libql_qlog.so`, `libql_mipc.so`, `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libasound.so.2` | 895064 | `beca2575f76a084c0bd1ce5b4791d2218a05d7c2b0c6fdbefa65a55a2f9ca722` | なし | `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libnvram.so` | 147440 | `ee5973c17fe3fb2877cc1664ea2d87cc2f432c8adf650ab2c91d25604a4568dc` | なし | `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libjson-c.so.5` | 67704 | `bef04742cbd6fe270196c2acbf3aa48798b2943b287e1333cd966e2a552b29af` | なし | `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libql_qlog.so` | 5744 | `9e50264765635744dee0c5d5082f144a0c96aa410b1f0f14f07932dc06882ced` | なし | `libuci.so`, `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libccci.so` | 26304 | `ad46c969a66bb4a183defc7c3e9c05db8b85a8736b720babb1eab04db378a438` | なし | `libgcc_s.so.1`, `libc.so` |
| `jail/usr/lib/libql_mipc.so` | 9920 | `623d3cc8f29d531550b2426cc55415ce4bc922940b0014935d6bd09e86c1869e` | なし | `libubus.so.20210630`, `libmipc_msg.so`, `libubox.so.20210516`, `libql_qlog.so`, `libgcc_s.so.1`, `libc.so` |
| `jail/usr/bin/ccci_fsd` | 85784 | `d24cadb7eb047f56e531be07af6096e75e6fcc6df018fb596394b56b37b9d95f` | なし | `libnvram.so`, `libfile_op.so`, `libubox.so.20210516`, `libgcc_s.so.1`, `libc.so` |
| `jail/usr/bin/ccci_rpcd_com` | 18336 | `ab6322bc2bcdf7a5dd3c48252455d031a44d6cbdf18726b1a6afb71919ccb07f` | なし | `libccci.so`, `libuci.so`, `libubox.so.20210516`, `libgcc_s.so.1`, `libc.so` |
| `jail/usr/bin/mipc_wan_cli` | 77128 | `06d65114b3dc832619e94b3513c65997b17cf7f9cd8c49882af2aad266ba18ac` | なし | `libubox.so.20210516`, `libmipc_msg.so`, `libjson-c.so.5`, `libuci.so`, `libubus.so.20210630`, `libql_at.so`, `libdtmf_detect.so`, `libasound.so.2`, `libgcc_s.so.1`, `libc.so` |
| `jail/lib/observe-v2.so` | 68008 | `dde0114328d77e17d7d09fac32c25c9c585e256f3d228b384a0c994a2799e5d6` | なし | — |

Dependency graph is closed within the jail for these 20 ELF. This proves the name-level DT_NEEDED closure, not complete symbol/version binding or runtime compatibility. `ccci_fsd` depends on NVRAM/file-op facilities; RPC uses CCCI/uci/ubox; MIPC CLI uses the MIPC/QL-AT stack and ALSA. Four additional static AArch64 helpers and a 6.18.44 `.ko` occur outside the jail and have no role in this 20-file closure.

`strings -a`を20 ELFに対して確認したところ、GCC build stamp `GCC: (OpenWrt GCC 9.3.0 r16495-bf0c965af0) 9.3.0`を全てで観測した。`libubox`にはQuectel RG620T SDK/OpenWrt `libubox` build directoryの文字列も残る。これはcompiler/build lineageの手掛かりであり、個別source revision・license・vendor runtime全体の完全な配布元を証明しない。license/copyright/noticeを示す一致文字列は見つからなかった。

過去のprivate candidate manifest `CUNIT-READY-CORE-CANDIDATE.json` はこの20個から10個を選んだsubsetとして同じfile hashesを記録している（manifest SHAは別途保存されていないため未記録）。archiveに含まれる追加6 jail ELFがそのsubsetから外れる理由は依存closure上説明できるが、bundle化の権限を意味しない。

## 3. 権利・ライセンス台帳

runtime archiveには`LICENSE`、`COPYING`、`NOTICE`、source archive、copyright一覧がなく、fileごとのbuild recipe/package versionもない。private outer package manifestはoriginをprivate transfer directoryとするが、権利付与文書ではない。各fileを独立file identityとして§2.2/2.3のSHAで特定した。個別license資料がないためfileごとの許諾結果は全て同一UNKNOWNである。参照した公開upstream pageは閲覧2026-12-08 JST、取得本文のSHA-256は保存しておらず**未取得**。

判定語: `CLEAR`=該当範囲の許諾文書を確認、`CONDITIONAL`=条件付き許諾の文書あり、`UNKNOWN`=証拠不足、`BLOCKED`=現在その利用を進められない。ここでは全runtime fileの利用判定はUNKNOWN、実作業での再利用ゲートはBLOCKED。

| file group / member | copyright・配布元・version | A ローカル実行 | B 改変/派生 | C 第三者配布 | 根拠・文書SHA |
|---|---|---|---|---|---|
| `ccci_fsd`, `ccci_rpcd_com`, `mipc_wan_cli` | Stage10 private package/transfer由来とのmanifest記録。製造元・著作権・version表示とsourceは確認できず | UNKNOWN | UNKNOWN | UNKNOWN | private package manifestにsource lineage記載あり。許諾資料・hashなし |
| `libnvram.so`, `libfile_op.so`, `libccci.so`, `libmipc_msg.so`, `libql_at.so`, `libql_mipc.so`, `libql_qlog.so`, `libdtmf_detect.so` | vendor/SoC runtimeと推定できる構成だが個々のcopyright、build元、sourceなし | UNKNOWN | UNKNOWN | UNKNOWN | runtime archiveにnoticeなし。根拠資料ID/hashなし |
| `ld-musl-aarch64.so.1`, `libc.so` | ELF hash同一。musl upstreamはMITを公表 | UNKNOWN | UNKNOWN | UNKNOWN | [musl COPYRIGHT](https://github.com/esmil/musl/blob/master/COPYRIGHT)（取得2026-12-08、URL内容をprivateに保存/hash化していない）。このELFとのsource/build identity未証明 |
| `libubox`, `libubus`, `libuci` | OpenWrt upstream project/package metadataあり。現archiveのversion/source revision未特定 | UNKNOWN | UNKNOWN | UNKNOWN | [libubox upstream](https://git.openwrt.org/project/libubox/), [ubus package metadata](https://git.openwrt.org/openwrt/openwrt/tree/?path=package%2Fsystem%2Fubus%2FMakefile), [uci package metadata](https://git.openwrt.org/openwrt/openwrt/tree/?path=package%2Fsystem%2Fuci%2FMakefile)（参照2026-12-08）。metadata上の上流licenseをこのbinaryへ帰属させるbuild proofなし |
| `libjson-c.so.5` | upstream json-cとして識別される名称のみ。version/source commit未確認 | UNKNOWN | UNKNOWN | UNKNOWN | archiveにlicense/source/build metadataなし |
| `libasound.so.2` | ALSA library名のみ。version/build origin未確認 | UNKNOWN | UNKNOWN | UNKNOWN | archiveにlicense/source/build metadataなし |
| `libgcc_s.so.1` | GCC runtime library name。compiler version/build flags/source package未確認 | UNKNOWN | UNKNOWN | UNKNOWN | archiveにlicense notice/build metadataなし |
| static `ccci_probe`, `at_probe`, `sim_operator_prefix`, `jail_exec` | private helper/diagnostic lineage。copyright/source/license資料なし | UNKNOWN | UNKNOWN | UNKNOWN | package manifest/asset identityのみ。A/B/Cそれぞれ許諾なし |
| `sbat6d_modem_probe.ko` | package manifestはStage10 diagnostic module、Linux 6.18.44 vermagicと記録 | UNKNOWN | UNKNOWN | UNKNOWN | 正確なsource/module build recipeと再利用許諾なし。C kernelへ流用しない |

公開上流が存在するcomponentも、同名であることだけでは現archive binaryとの一致を証明しない。A（個人所有機器でのローカル実行）、B（改変・派生）、C（第三者配布）は全て独立の権利判断である。現在Aを含めて許諾根拠がないためrights attestationを作成しない。

## 4. Kernel provenance

対象release `6.18.63-debian-t6-proto2`について、private manufacturing receipt（SHA-256 `1708bc1b3633d9a914c324848f0cc2d76fd6998fe1b1e3dee88e6fe3403a8324`）は以下を記録する。

| 項目 | receipt値 / local evidence | 判定 |
|---|---|---|
| source commit | `56b85307ef8b4b826c1c0172af490e2550a565cf` | PARTIAL: private receipt記録値。source checkout/archive実物の対応照合なし |
| private build recipe commit | `e1254a5cf45131c2200dd12656971e28a2895429` | PARTIAL: recipe本体が所在未確認 |
| retained source archive SHA-256 | `5ef5e2b440e73b0bea651e1a1bccf8d355c5758d715ff38b737d0109e5b9c211` | BLOCKED: 対応archive実物が検索範囲で未発見 |
| kernel config SHA-256 | `a96a7d4f563f828df8b81a1f305c24e37443c1c63be149cf6c894772aacdb9b9` | PARTIAL: local `kernel.config`が同じSHA。running imageとの完全joinは未監査 |
| `Module.symvers` | `a617c314fbc43c41c11e11b4b4529d2d99ba56e9a495518569913b2a0df7c026` | PARTIAL: build-proof copyあり。稼働P25と全modulesが同一buildか不明 |
| kernel.release | file SHA-256 `1de682d311364b1e5940a8bc7166772cfd8ed720b9bb7b2277348ec81de64066`; contents `6.18.63-debian-t6-proto2` | PARTIAL |
| source patch | stable-update.patch SHA-256 `46f25ad0ae9fa775c64ceaaf890afe6f59d12ad811c69ba81a44c798c3855f66`; merge record SHA `cf136cfb7a846854dacebc2a6b8053b262e992fa379bab7b8d9f7a53dc7675c2` | PARTIAL: baseline update evidence。full private downstream patch/source set不在この証拠組にない |
| unsigned P25 build proof | `DEBIAN13-PROTOTYPE2-UNSIGNED-p25.img`, 33,554,432 bytes, SHA-256 `6f6e1a07414b1e2f19bb3b8d5b501a78c4fe028621e97f8ac44a360a9d150820` | PARTIAL: receiptはunsigned、hardware boot NOT_TESTED |
| later signed P25 candidate | 2026-11-27 acceptance `DEBIAN13-CUNIT-420FF1B8-SIGNED-UNTESTED-p25.img`, SHA-256 `74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e` | PARTIAL: local report名はSIGNED-UNTESTED。proto2 unsigned candidateとのimage identity/payload equivalenceをこの調査で確定していない |
| current C image exact hash | owner operations recordはcurrent P25 hashを上記74c1…と記録 | BLOCKED: kernel Image sectionの独立抽出hashをこのphaseでは未取得。署名image、稼働image、receiptの結合証明なし |
| DTB/DTS | receiptはDTB size 148,765 bytesのみ。候補build filesはあるが、current runtime P25同梱DTBのSHA joinなし | BLOCKED |
| build logs | `kernel-build.log`あり。receiptとartifact pairの完全な署名/実機image joinは未完 | PARTIAL |

探索したlocal build-proofにはsource archive本体、recipe本体、current signed P25 kernel Image抽出物がまとまった一式で存在しない。C current runtimeへ読み取りアクセスは行わず、Cの実機Image SHAは作っていない。よってsource-to-image provenanceはBLOCKED。

### driver/resource crosswalk

過去のC read-only inventory（M0記録）は`CONFIG_MTK_CCCI_DEVICES=y`, `CONFIG_MTK_ECCCI_DRIVER=y`, `CONFIG_MTK_ECCCI_CCIF=y`, `CONFIG_MTK_ECCCI_DATA_PLANE_TYPE=3`, `CONFIG_MTK_NET_CCMNI=y`を記録し、driver_modem/CCIF/DPMAIF platform bindとlive DT modem/CCIF/DPMAIF/reserved-memory nodeを報告する。これは構成存在の証拠で、正確な稼働imageとのbuild identityや動作互換性を証明しない。

| 領域 | 確認できたこと | 不足 |
|---|---|---|
| CCCI/CCIF | config・platform bindの過去観測 | exact driver source/patchとimageのjoin、state machine crosswalk |
| DPMAIF/CCMNI | config、probe/bind、`ccmni0..20`存在の過去観測 | descriptor/ring/DMA ownershipと実data path |
| reserved memory / DMA | live DT nodeがあるという記録 | exact DTB/source、割当範囲、IOMMU/coherency/ownershipの照合 |
| interrupt | source/DTの完全join資料なし | IRQ番号、trigger、handler経路の再現可能な証拠 |
| ABI/modules | release/config/Module.symvers各資料あり | current P25・installed modulesと同一buildであることのjoin |
| Stage10 DMA patch | 6.18.44 FE-reset patch資料が別repoに存在 | 6.18.63への移植根拠なし。適用しない |

## 5. CCCI API適合性

| endpoint/API | Stage10側の情報 | C側の情報 | 判定 |
|---|---:|---|---|---|
| `/dev/ccci_md1_sta` | FSD隔離traceがopen探索。START helperは別 `/dev/ccci_it` を使う記録 | Phase 3でcurrent C deviceを読むことは禁止。過去資料のnode存在だけではcurrent status不明 | BLOCKED |
| `/dev/ccci_rpc` | RPC traceでopen探索。`libccci.so`がDT_NEEDED | exact deployed C node/API対応未照合 | BLOCKED |
| `/dev/ccci_fs` | runtime package wrapperのallowlist記録あり | C major/minor・driver route未照合 | BLOCKED |
| `/sys/kernel/ccci/version`, `/boot` | daemonがread-only path open。Stage10 jail snapshotの`md1:0`/`md1:4`挙動記録あり | 過去C inventoryでは`boot=md1:0` | PARTIAL: 値の意味と対象buildのAPIを同一視しない |
| ioctl | private source/header candidateに`GET_MD_STATE=_IOR('C',1,unsigned)`, `DO_STOP_MD=_IO('C',12)`, `DO_START_MD=_IO('C',13)`の記録 | 正確な稼働source、構造体定義、方向/size、FSD/RPCが使うioctlの完全な静的対応表がない | BLOCKED |
| shared memory/DMA/IRQ/event/IPC | Stage10 wrapper/traceと過去成功ログの断片 | exact C driver source, deployed daemon requests, source-to-image proofなし | BLOCKED |

名称一致や過去のsource header候補ではAPI適合をPASSにしない。FSD/RPC/MIPC daemon、helperは本調査で実行していない。

## 6. Trust anchor

Phase 2 verifierはEd25519署名payloadと外部trust fileの`key_id -> SHA-256(raw public key)`pinを照合できる。しかし、Stage10 rights/provenance signerに対する管理済み公開鍵、入手元、鍵配送経路、独立fingerprint確認経路、担当権限者、有効期間、失効照会先を特定できるtrust recordは見つからなかった。host内にあるSSH/image signing用公開鍵は用途・trust domainが異なり、本 attestation signerとして流用しない。

| 欄 | 状態 |
|---|---|
| 公開鍵の入手元・fingerprint | NOT_FOUND |
| out-of-band入手経路・独立照合 | NOT_FOUND |
| 権限者・有効期間・失効確認先 | NOT_FOUND |
| 本番trust store | NOT_FOUND |
| test鍵との分離 | Phase 2 unit testsは一時鍵だけを使用。production keyはなし |
| 判定 | BLOCKED |

今回は秘密鍵生成・署名作成を行っていない。

## 7. QEMU再現性

過去private資産を発見したため、既存隔離runnerを再実行した。条件はbubblewrap `--unshare-all`、read-only root、private `/dev`、private proc/sys/tmpfs、host network/device/block bindなし、NV/EEPROM/SIM/modem endpointなし、FSD/RPC有限timeout。exit 255はendpoint不在による隔離結果で、daemon機能成功を意味しない。

| run | 実行日時 (JST) | script SHA-256 | 入力 | exit FSD/RPC | trace size / SHA-256 | syscall trace集計 |
|---|---|---|---|---|---|---|
| isolated archive runner | 2026-12-08 10:50:20 | current `qemu-stage10-isolated-smoke.py`: `6d1f5520897af5e578473e131df924c1a5ec80a46aac0ff18928d688de57dbd9` | archive `f4b804…357ea7d`; core 10 files | 255 / 255 | 8675 / `98d0fde0f9c034132a692ce19afd2a6f29767750a991491090fb4e25398f1c54` | open 0, openat 41, read 8, write 0, writev 1, ioctl/socket/connect/bind 0 |
| root-tree runner | 2026-12-08 10:50:25 | `00e464cfe45217e1a65c28f3edc09f7020782f9b32c8ca4918e818d019950981` | extracted private tree、10/10 hashes verified。direct archive digestは入力されない | 255 / 255 | 8658 / `38e596795f6e7d59da10f54ee386c96542f5fdfefcb5fa92175fdc2f9cc552c5` | open 0, openat 41, read 8, write 0, writev 1, ioctl/socket/connect/bind 0 |
| historical root-tree run | 2026-12-08 09:52:40 (file mtime) | private script `adecd1f571e000b6d48285c1ed64ec9961fd7251c66bf7b5ef6506144b1c76c7` = Git commit `dd0ca9c…`版 | extracted private tree | 255 / 255 | 8673 / `46eb7164feb2b871b35cc8b96bc02dbf1e7416865a02186409c51599d77c2407` | openat 41, read 8, writev 1, ioctl/socket/connect/bind 0 |
| historical isolated run | 2026-12-08 09:28:11 (file mtime) | private script `9825349b44b774b53307383f80b9183728726bce35a3f77db5dd2867b1606e39`; exact Git blob relation not found | archive digest listed above | 255 / 255 | 8675 / `13d9fb2de49823b3c1888303fdc6235192357f2902d5ea8fb2a353b2cfb73ab9` | openat 41, read 8, writev 1, ioctl/socket/connect/bind 0 |

今回の両runはLinux `6.12.101+deb13-amd64` x86_64、Python 3.13.5、QEMU user `10.0.13`、bubblewrap `0.11.0`で実施。root runnerはhost/platform情報をsummaryにも出力した。historic runnerは完全な環境recordを残していない。

したがって8675 bytesはisolated runner、8673 bytesは旧root-tree runnerに紐付く。異なるrunner/traceであり同値へ統一しない。今回の再実行root traceが8658 bytesなのは現scriptがtrace headerを短縮したためで、既存traceとの差を保持した。保存先はhost `/tmp/phase3-qemu-{isolated,root}.log`（ephemeral）。歴史traceはprivate research領域で、公開repoへ取り込んでいない。

manifestの10 hashesはprivate candidate JSONおよび両runner実行時検証と一致。musl loaderはFSD/RPCの依存libを解決し、実際に`/dev/kmsg`, `/sys/kernel/ccci/version`, `/dev/ccci_md1_sta`, `/dev/ccci_rpc`を探索した。FSDはprivate procの`oom_score_adj`を書込みopenし`writev`はpermission denied。ioctl/socket/connect/bindはすべて0。QEMUでは実modem/device/NV効果を評価していない。

## 8. 未解決事項

1. rights basis/document ID/hash、個人ローカル実行許可、派生許可、再配布許可。
2. 各binary/libraryの製造元・copyright・version・source commit・build recipe・license textと実binaryのjoin。
3. Stage10実行時netagent archive/member digest。現archiveはlineage候補に止まる。
4. trust authority/公開鍵/fingerprint pinのout-of-band照合と失効手順。
5. 稼働C P25/P44のexact image/kernel Image/DTB hash、source archive実物とfull downstream patch、recipe、Module.symvers/modules間のbuild join。
6. Cの正確なCCCI source/API ioctl structure、shared-memory/DMA/IRQ/event/IPC契約とStage10 userland要求の静的対応。
7. modem-side effectsとREADY前RF/NV作用。実機 daemon/CCCI startは禁止され今回未試験。
8. private QEMU historical logの取得日時・runner environmentの完全記録（mtime以外）。現在の再試験は記録できた。

## 9. 次の実装ゲート

1. 権利者または権限ある管理者から、runtime hash対象の具体的license/use文書（A/B/Cを分離）と資料SHA-256を入手する。
2. attestation trust signerの管理主体、公開鍵、fingerprintをrepo外の独立経路で照合し、有効期間/失効方法を記録する。
3. 稼働C imageの独立保全済みartifactとkernel Image/DTB extraction receipt、正確なsource archive・patches・recipe・config・modulesを入手してhash joinする。現P25候補を取り違えない。
4. exact source/headerとStage10 binariesの静的API matrixを完成し、node presenceとABI compatibilityを別々に評価する。daemon実行なしで不確実ならBLOCKEDのままにする。
5. 根拠文書を人がレビューした後にのみrights/provenance payloadを作成し、管理された鍵で個別署名する。signatureがあっても主張の真実性は資料レビューで判断する。
6. これらがすべてPASSし、別途実機操作を承認するまではC専用bundleを作らず、Cへ接続しない。

## 10. Attestation準備状態

Phase 2 schemaが要求するrights fields（C unit、archive SHA、license/local-execution scope、evidence ID/SHA、reviewer/UTC timestamp）とprovenance fields（kernel release/image SHA/source/config SHA、recipe ID、CCCI API review scope/result、image-source join、reviewer/UTC timestamp）は定義済み。しかしrights文書hash、current kernel image/DTB join、provenance review完了、管理trust anchor signerが揃っていない。証拠payloadや仮署名は作成していない。`attestation`判定は**BLOCKED**。

## 11. Phase 4: RG620T SDK・kernel payload/API差分

所有者提供のRG620T archiveと展開済みindexから、SDK tar、NA firmware ZIP、およびSDK内のFSD/RPC/libccci/libnvram/libfile_op/netagent sourceを特定した。原archiveとSDK tarはSHA-256を独立計算し、FSD/RPC packageだけを選択検査した。vendor payload/sourceを公開repoへ追加していない。個別hash、保存場所、ソース資産一覧は[RG620T SDK crosswalk](CUNIT-MODEM-RG620T-SDK-CROSSWALK-20261208.ja.md)に記録した。

SDKのFSD/RPC ELFとStage10 ELFはGCC stampが同じだが、両者の実行file hashは一致しない。SDKソースのMediaTek proprietary/confidential表示、libccciのlicense metadata/header矛盾、NVRAMの別third-party license要求を確認したため、FSD/RPC/NVRAMの実行・改変・再配布は未許諾のままBLOCKEDとする。AOSP NOTICEの対象fileだけはpackage全体と分離して扱う。

kernelについては、public source commit `56b85307ef8b4b826c1c0172af490e2550a565cf`が対象repo内にあること、private recipe commitが公開GitHub/調査範囲内にないこと、指定archive hashに一致するsource archiveを回収できなかったことを確認した。known signed C P25（`74c1…936e`）からhost-only抽出したkernel Image/DTBはunsigned build proof P25（`6f6e…0820`）とhash/sizeが異なる。したがってreceipt上のsource/config/build情報はcurrent imageにjoinできず、provenanceはBLOCKED。

候補6.18.63 kernel sourceとSDK APIの比較ではFSD state ioctl引数、legacy FS/RPC ioctl namespace、monitor node naming/lifecycleに不一致候補が見つかった。SDKはECCCI stream modeではlegacy ioctlを使わずread/write経路へ分岐するため、現kernelのversion modeとstream framingは未確定。status-node closeから`force_md_stop()`を呼ぶcandidate implementationも確認したため、read-only probeを作ったり実機nodeをopen/closeしたりしていない。Stage10 binaryのsource lineageとcurrent C Imageとのjoinがないため、結論はtarget API mismatch確定ではなく**BLOCKED**である。

QEMU loader smokeはPhase 3の記録を維持し、同一試験を重複実行していない。SDKの追加による新traceはない。MD READYとLTE data-path/MED DMAは別gateとする。Attestation trust anchor、C専用bundle、実機試験の状態は変わらずBLOCKED/作成なし/NOT_TESTED。

## 12. Phase 5: signed P25実体とCCCI candidate crosswalk

保持済みsigned P25 `74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e`をhost-onlyで再hashし、kernel gzip section、Image、64-byte DT prefix込みのDT section、裸DTBを抽出した。既知Image `141b…8ad00`、DTB `a6be…32d91`に再一致し、private independent crypto receiptのP25/Image/DTB hashとも一致した。この結果はsigned artifact/payload identityを固めるが、kernel source identityは示さない。

新たに回収したP25 `BUILD-RECEIPT.json`はsource commit `2982afea6230b0a7264fdfb7af1352ab91e330b0`を記載するが、これはTerminal6 repoのP44 runbook文書commitでありkernel source revisionではない。proto2 manufacturing receipt `1708bc…a8324`はP25 `6f6e…0820`を指しsigning NOT_EXECUTEDと記す。proto2 config `a96a…db9b9`、Module.symvers `a617…c026`、build log `96ed…657f`もsigned payloadへ結合できない。Proto3 candidate treeも別hash/config/DTBであり流用しない。exact source archive `5ef5…c211`とprivate recipe objectはNOT_FOUND。

RG620T SDK source inspectionでFSD/RPCのstream mode分岐を具体化した: `/sys/kernel/ccci/version`最初のbyteを読み、MD1 ECCCI/EDSDA/ECCCI_FSMでstream read/write、その他はlegacy GET_INDEX/SEND ioctlを選ぶ（MD4は常時stream）。candidate Linux 6.18.63 kernelではGET_MD_STATE handlerがpointerへput_userし、SDK FSD sourceはarg=0を渡しreturn値をstateとして解釈する。またcandidate monitorは単独openのみ許しclose時にforce_md_stopを呼ぶ。CCCI filesとhash、ioctl values、struct sizes、ライフサイクルを[Phase 5 P25/CCCI report](CUNIT-MODEM-PHASE5-P25-CCCI-20261208.ja.md)へ記録した。candidate treeとsigned Imageは未結合のためtarget compatibilityはPARTIAL/BLOCKEDのまま。

vendor-free案はREADY前にはread-only event/state consumerに限定する設計とし、exact ABIおよび非破壊close契約を確認するまでコードを追加しない。CCCI initialization/start/MD READY、SIM、registration、PDN、CCMNI、IPv4/IPv6、5G NSA/SAを別々のgateとし、MED DMA/DPMAIFは証拠なくREADY必須にしない。権利・trust anchor、C bundle/device action判定は変わらない。
