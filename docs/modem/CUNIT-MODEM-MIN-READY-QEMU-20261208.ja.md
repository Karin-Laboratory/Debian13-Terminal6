# C号機 最小RAM runtime・MD READY準備（2026-12-08）

## 結論

現時点でMD READY以前の最小候補は、Stage6/Stage10由来の musl loader とその共有ライブラリ、`ccci_fsd`、`ccci_rpcd_com`、およびSTART要求を出す外部helperとCCCI kernel endpointである。Stage6ではFSD/RPCを動かした状態でCCCI startを行っているため、この2 daemonを除いた比較試験はなく、両方がREADYに必須という因果までは確定していない。

Stage6の記録では最初のSTARTがNVRAM first-boot assert/exceptionとなり、同一個体のRAM上NVRAM関連ファイルを使う初期化処理を実施し、FSD/RPCを再起動してから2回目のSTARTがHS1→HS2→`md1:4` READYに到達した。この経過は「C個体のRAM上NVRAM準備が必要かもしれない」という候補を示すが、初回例外の原因が複数の変更と交絡しているため必要条件とは断定しない。C上で `nvram_daemon` を実行したり永続NVへ触れたりはしていない。

MIPC、RIL、netagent、DMA復元はREADY前の必須条件ではない。Stage6ではこれらの後段処理より先にREADYを確認し、DMA ringがzeroの観測でもREADYへ到達した記録がある。これはLTEデータ通信やDMA受信の正常性を示すものではない。RIL完全再現、netagent完全再現、LTE実通信は今回のREADYゲートから外す。

## 最小候補の依存関係

| 要素 | READY前の役割・根拠 | 今回の状態 |
|---|---|---|
| `ccci_fsd` | Stage6/10のSTART時に稼働。Stage10 wrapperは `ccci_fsd 0 4 100` を使用。FSD filesystem APIとNV関連アクセスを担う。 | ELF・依存関係・隔離起動初期経路を確認。実機Cでは未起動。副作用監査が残る。 |
| `ccci_rpcd_com` | Stage6/10のSTART時に稼働。Stage10 wrapperは `ccci_rpcd_com 0` を使用。 | ELF・依存関係・隔離起動初期経路を確認。実機Cでは未起動。 |
| musl loader/private libs | 両daemonのinterpreterは `/lib/ld-musl-aarch64.so.1`。Debianのglibcやsystem librariesは変更しない。 | archive内の20 ELFについてDT_NEEDED closureを確認。loader smoke test成功。 |
| CCCI node | Stage6 jailの候補は `/dev/ccci_fs`, `/dev/ccci_rpc`, `/dev/ccci_md1_sta`。START helperはchroot外の `/dev/ccci_it` を使った記録。 | exact C device node/APIとの照合前。RAM jailにblock deviceを作らない。 |
| RAM/NV context | Stage6では同一個体由来のNVRAM関連ファイルをRAM上で処理した後に成功。 | 因果・必要ファイル・C向け読書き範囲未確定。別個体のNV/EEPROMは流用しない。 |
| MIPC/RIL/netagent | Stage6のREADY後に行われた状態照会/通信制御の系統。Stage10 netagent archiveの実行個体hashは記録なし。 | READY bundleから除外。 |
| DMA recovery | Stage6記録にDMA ring zeroでREADY到達の観測。 | READY前提にしない。LTE data path課題と分離。 |

FSDの文字列・隔離traceから、jail内では `/data/nvram`、`/mnt/vendor/nvdata`、`/vendor/etc/md` 等へのファイル操作（write/fsync/rename/delete/move/create-dirを含む）を想定すべきである。実行時はjail内のRAMコピーだけを使い、Cのblock deviceや実NV mountを公開しない。RPCも `/dev/block/md1img`、wake-lock sysfs、vendor service library等を探索する。Stage6ではmd1imgにRAM上の通常ファイルを用いた記録があるが、Cで同じファイル構成が要るかは未確認。必要な各sysfs値はread-only取得し、jail内snapshotへ複製する方式を候補とする。

## Debian互換性・symbol調査

- C runtime候補はAArch64 musl ABIであり、Debian上の直接起動ではinterpreter/library pathが合わない。glibcやシステムライブラリは置換しない。
- 併設したprivate musl loader/libsまたは最小OpenWrt userspace RAM chrootが候補。最短経路は、Debian kernelを維持してRAM chrootを使う方式。
- 回収archiveの20 ELFすべてでDT_NEEDED名がarchive内に存在することを確認した。FSDは `libnvram.so`, `libfile_op.so`, `libubox.so.20210516`, `libgcc_s.so.1`, `libc.so`、RPCは `libccci.so`, `libuci.so`, `libubox.so.20210516`, `libgcc_s.so.1`, `libc.so` を要求する。
- 表示された `GLIBC_2.0` version needはFSD/RPC自身ではなく `libgcc_s.so.1` に対するもの。回収archive内の同梱 `libgcc_s.so.1` が `GLIBC_2.0` version definitionを提供しており、Debian glibcへの依存を意味しない。これはreadelf上のversion need/definition照合であり、すべての実行時symbol bindingを実機相当環境で証明したものではない。
- AArch64 trivial dynamic probeは同梱musl loader経由でQEMU実行成功。vendor daemonの完全初期化やC kernel ABIの成功を意味しない。
- vendor sourceが回収できず、ライセンス/利用権の根拠も得られていないためglibc向け再buildは未実施。公開branchへvendor binaryを置いていない。

## 隔離QEMU/strace試験

追試用scriptは `scripts/modem/qemu-stage10-isolated-smoke.py`。archive SHA-256 `f4b80438958896710661bae9d66154a629386af3b84f2f4d7d6b0b5bf357ea7d` を検証し、必要な10 core filesだけを一時rootへ抽出する。bubblewrapで全namespaceを分離し、read-only root、private `/dev`、tmpfs `/run`/`/tmp`、host network/device/block/NV/SIM/modem nodeなし、有限timeoutでQEMU user-mode `-strace` を実行する。

今回の実測ではFSD/RPCともmusl依存をloadし、最初の `/sys`/ `/dev` endpoint探索まで到達後、隔離環境にCCCI endpointがないためexit 255となった。traceは8675 bytes。初期経路でioctl/socket/connect/bindは観測しなかった。この結果はloader解決と初期file accessの検証に限る。daemon機能、CCCI API、READY、C固有副作用は未検証であり、exit 255をdaemon不具合とは解釈しない。

実験用の通常ファイルをdevice nodeの代わりに置いた別試験はioctl semanticsが異なり、RPCが異常終了したため、結論・受入判定から除外する。再現手順でも行わない。

## Kernel provenance / CCCI API

Cの製造receiptはkernel release `6.18.63-debian-t6-proto2`、source commit `56b85307ef8b4b826c1c0172af490e2550a565cf`、private recipe `e1254a5cf45131c2200dd12656971e28a2895429`、retained source archive SHA `5ef5e2b440e73b0bea651e1a1bccf8d355c5758d715ff38b737d0109e5b9c211`、config SHA `a96a7d4f563f828df8b81a1f305c24e37443c1c63be149cf6c894772aacdb9b9`を示す。build proofは6.18.44 base commit `1efe5d048a391de3ead2804b2e7f86376c356cc5`と6.18.63 target commit `1cdda838e8475edf89b73ff0cc952005dd0b1fa7`を記録する。

入手できた6.18.63 source tree/config候補はreceiptのconfig/source archive SHAと一致しないため、便利な参照ソースであって稼働imageと完全に対応したソース証明ではない。これを使ったAPI調査では、CCCI FSMはGATED状態の検証、`ccci_md_pre_start`、HS1通知、`ccci_md_start`、HS1待機、runtime data準備/送信、HS2待機を経てREADYへ進む。START ioctlの成功は要求受付でありREADYの証明ではない。候補header上の ioctl は `GET_MD_STATE=_IOR('C',1,unsigned)`、`DO_STOP_MD=_IO('C',12)`、`DO_START_MD=_IO('C',13)`。ただしCの正確なbuilt source対応とuser helper binary再対応は未完了であり、今回targetにはSTART ioctlを発行していない。

6.18.44のStage10 DMA patchを6.18.63へ移植する根拠はない。Stage6 ring-zero READYの事実と矛盾させず、READY課題とDMA data-path課題を分ける。MMIO推測書込みや6.18.44 moduleの流用は行わない。

## C専用RAM chrootの製造状態

C向けのdeployable bundleはまだ製造していない。利用権/使用許諾と現在のC kernelに対する正確なAPI対応が確認できていないため、依頼条件「権限と互換性が確認できたruntimeのみ」に達していない。秘密・権利未確認vendor payloadを公開repositoryへ入れないため、branchには実行用payloadを含めず、追試scriptとこの評価だけを記録した。private host側にはfile hashesとscopeを記した `CUNIT-READY-CORE-CANDIDATE.json` があり、statusは `NOT_BUILT_RIGHTS_AND_EXACT_TARGET_PROVENANCE_UNCONFIRMED`。それはbundleでもC実機投入物でもない。

権利確認後にbundleを作る場合も、Cから回収した固有データだけを対象者の明示許可の下でRAM用に取得し、BのP25/P26、EEPROM、NV、credential、旧kernel moduleを除外する。Cのblock deviceはchrootへ公開せず、各daemonを起動・観測・停止・ログ回収で分離する。

## 実機試験ゲートと停止条件

| Gate | 実施内容 | 今回 |
|---|---|---|
| A. RAM chroot展開 | CのRAM filesystemだけへ展開。block device bindなし、manifest照合、容量記録。 | NOT_TESTED（Cには未展開） |
| B. musl実行環境 | musl loader/private librariesをchroot内から起動。 | PARTIAL（ホストQEMU probeはPASS、C上は未試験） |
| C. FSD/RPC | node allowlistと同一個体RAM dataを準備後、個別起動・ログ観測。 | NOT_TESTED |
| D. CCCI/MD READY | 対象unit/kernel/state確認後に、別途許可されたbounded START。Finite pollingで `md1:4`。自動retryなし。 | NOT_TESTED |
| E. MIPC | READY後に読み取り専用status問い合わせ。 | NOT_TESTED |
| F. SIM READY | modem/SIM状態確認。SIM操作や個体unlockを伴う場合は別承認。 | NOT_TESTED |
| G. 網登録 | 規制・契約・無線条件を確認後、独立承認とbounded observation。 | NOT_TESTED |
| H. LTE IPv4 | 個別ccmni host routeのみ。default route/rules、forwarding/NAT、隔離LANを変えない。 | NOT_TESTED |

**実機試験に必要な承認案：** まずC個体向けのライセンス/利用根拠とreceipt対応source/APIを確定する。続いて「C号機・現在起動中のDebian・RAM filesystemのみ・指定hashの最小runtime・指定nodeだけ・FSD/RPC起動/停止・modem START一回・最大待機時間・UARTでの停止/復旧」を明記したbounded試験の承認を得る。READY以前に自動RF送信が起こり得るか、modem firmwareの挙動が確認できなければ、start段階に進まず、ユーザー空間daemon起動のみを先に評価する。SIM/網登録/LTEはこの承認に含めず別ゲートとする。

今回、C device上のdaemon起動、START ioctl、NV/device writes、network/radio actionは行っていない。CのEthernet/SSH/Wi-Fi/JP regulatory状態も変更していない。


## 2026-12-08 追補: 抽出root再現試験とRAM-root builder

抽出済みcompat-stage10 treeを直接入力にできる `scripts/modem/qemu-stage10-root-smoke.py` を追加した。実行前にREADY候補10ファイルのSHA-256を個別検査し、必要なものだけを一時rootにコピーする。追試結果はprivate log `QEMU-ROOT-SMOKE-20261208.log` に保存した。

| 観測 | 結果 |
|---|---|
| manifest対象ファイル | 10/10 SHA一致 |
| FSD/RPC exit | 255 / 255（隔離rootにCCCI endpointがないため） |
| trace | 8673 bytes |
| ioctl/socket/connect/bind | 各0 |
| host network/device/block/NV/SIM/modem接続 | なし |

Traceから、両daemonはmusl依存を解決した後、FSDは `/dev/kmsg`、`/sys/kernel/ccci/version`、`/dev/ccci_md1_sta` を探索した。RPCは `/sys/kernel/ccci/version` と `/dev/ccci_rpc` を探索した。FSDは隔離された `/proc/<pid>/oom_score_adj` を書込みopenしようとした。対象はbubblewrap private procであり、ホストprocess stateには接続していない。この発見をdaemon副作用台帳に加える。実機ではendpoint探索以降の副作用は未観測で、特にFSD/RPC越しにmodem NVへ要求が届く可能性を排除できない。

`scripts/modem/build-cunit-ready-ramroot.py` は10ファイルの個別hash検証、固定mode、決定的tar.gz、bundle内SHA manifestを実装した。device node、block device、個体NV/EEPROM、START helper、MIPC/RIL/netagentは含めない。pack前にC向けローカル利用権の根拠と、image/source結合およびCCCI API review完了receiptの両方を要求する。現存資料は後者の `image_source_joined` を満たさず、利用権根拠も確認できないため、builderの入力ゲートは拒否を確認した。したがってC専用bundle自体は作成していない。権利・provenance未確認のruntimeを「完成bundle」として扱わない。

### 更新した受入判定

- Host ELF dependency/symbol inspection: **PASS**（archive dependency closure、同梱libgcc_s version definition確認）
- Host QEMU musl load / early syscall path: **PASS**（endpointなしのloader/初期化smokeに限定）
- FSD/RPC kernel API動作: **NOT_TESTED**
- RAM-root packer: **PASS**（構文検査、help、欠落rights evidence拒否の確認）
- C専用bundle: **BLOCKED**（利用権とexact image/source/API joinが不足）
- 実機RAM展開、FSD/RPC起動、MD READY: **NOT_TESTED**
- MIPC、SIM、網登録、LTE IPv4: **NOT_TESTED**

次の実機試験案はA/BまでをCの `/run` 等RAM領域で行い、FSD/RPC起動前にdaemonのmodem-side effect、C node major/minor、service既存状態、RAM内に閉じるデータ配置、UART復旧手順を確認する。DのSTARTはC用helperと稼働kernel APIの一致を証明し、READY前のRF/網登録副作用を確定した後の独立承認対象とする。今回はCに接続・転送・起動していない。

## 2026-12-08 Phase 2: attestation、packer、QEMU記録の証拠状態

### 署名付きattestationと外部trust anchor

`scripts/modem/attestation.py` はrightsとprovenanceを別々のEd25519署名付きJSONとして検証する。正規化JSON payloadだけを署名対象とし、署名なし・改ざん・C以外のunit・対象runtime archive hash不一致・未知key id・外部pinと公開鍵fingerprint不一致を拒否する。trust anchorファイルはCLIで指定し、`key_id -> SHA-256(raw Ed25519 public key)`を持つ。公開repo内の値だけでは信頼鍵を追加できず、実運用時は管理された外部経路からpinを別途照合する必要がある。テスト鍵は各testの一時dirで生成し、fixture外に保存しない。

Rights payloadにはlicense scope、local execution/test scope、根拠資料id/hash、reviewer/UTC確認日時を要求する。provenance payloadには対象C/runtime hash、kernel release、kernel image/source archive/config SHA-256、recipe id、image-source join、CCCI API review scope/result、reviewer/UTC確認日時を要求する。署名は本人/鍵によるpayload承認の真正性のみを示す。許諾の有効性、資料の実在、image/source対応やAPI判断の真実性は独立に資料とレビューで確認する。

この公開checkoutには管理されたtrust anchor、rights根拠資料の実体/hash、実機kernel image hashを結び付けた有効provenance署名がない。したがって現C号機の署名検証・trust anchor・provenance gateは **BLOCKED**。bundleは作成しない。不足値は補っていない。

### Packerの出力保護

出力先と親ディレクトリのsymlink（danglingを含む）を拒否し、親が実directoryであることを確認する。ランダム名の同一directory一時ファイルを`O_EXCL|O_NOFOLLOW`で作成し、内容と親directoryをfsyncする。完成ファイルは`link(2)`でno-clobber公開し、既存出力との競合を拒否する。既存bundleはopen/replaceしない。公開後にtarを再読込し、manifest、許可されたpath集合、各内容のsize/hashを再検証する。異常なら既に公開された完成物は保持される（破損した可能性がある出力を自動削除・上書きしない）。

### QEMU試験記録の照合

`qemu-stage10-isolated-smoke.py` はarchive直読込み、`qemu-stage10-root-smoke.py` は展開済みroot tree入力の別runnerである。8675 bytesはisolated runner、8673 bytesは旧root runnerに対応するprivate logである。Phase 3でprivate logのSHA-256、mtime、各syscall件数を再計算し、root runnerのhistorical script hashはGit `dd0ca9c`と一致した。isolated historical script hashはpublic Git blobに一致を確認できていない。historical host OS/QEMU/bubblewrap versionは記録されていない。両者は別の試験記録として維持し、同一試験の値へ統一しない。

| runner | 実行日時 | script SHA-256 | 入力archive SHA-256 | 環境 | exit | trace | syscall集計 | 限界 |
|---|---|---|---|---|---|---|---|---|
| `qemu-stage10-isolated-smoke.py` | 2026-12-08 09:28:11 JST（log mtime） | `9825349b44b774b53307383f80b9183728726bce35a3f77db5dd2867b1606e39` | `f4b80438958896710661bae9d66154a629386af3b84f2f4d7d6b0b5bf357ea7d` | QEMU AArch64 user-mode、bubblewrap `--unshare-all`、read-only root、private `/dev`、host network/device/block/NV/SIM/modem bindなし、有限timeout（private log header） | FSD 255 / RPC 255 | 8675 bytes; SHA-256 `13d9fb2de49823b3c1888303fdc6235192357f2902d5ea8fb2a353b2cfb73ab9` | open/openat/read/write/writev/ioctl/socket/connect/bind = 0/41/8/0/1/0/0/0/0 | endpointなし。255は隔離下のCCCI endpoint不在結果で、daemon成功を意味しない |
| `qemu-stage10-root-smoke.py` | 2026-12-08 09:52:40 JST（log mtime） | `adecd1f571e000b6d48285c1ed64ec9961fd7251c66bf7b5ef6506144b1c76c7`（Git `dd0ca9c`と一致） | 展開済みtree、各file hashはcandidate manifestで確認。archive digestは直接入力せず | QEMU AArch64 user-mode、bubblewrap `--unshare-all`、read-only root、private `/dev`、host network/device/block/NV/SIM/modem bindなし、1秒 timeout + harness 5秒 | FSD 255 / RPC 255 | 8673 bytes; SHA-256 `46eb7164feb2b871b35cc8b96bc02dbf1e7416865a02186409c51599d77c2407` | open/openat/read/write/writev/ioctl/socket/connect/bind = 0/41/8/0/1/0/0/0/0 | endpointなし。255はdaemon機能成功ではない。input treeからarchive provenanceは再構成できない |

歴史runのhost OS/QEMU/bubblewrap versionはlogに保存されていない。現在のroot runnerは実行時に10個すべてのfile hash、script hash、trace hash/size、日時、環境隔離条件、open/read/write/ioctl/socket/connect/bind集計、exit codeをsummaryへ出す。isolated runnerは別のarchive抽出試験である。Phase 3でprivate archive/logのローカル所在を発見し、両runnerを再実行した。run別hash/時刻/環境は [Phase 3証拠台帳](CUNIT-MODEM-EVIDENCE-INVENTORY-20261208.ja.md) を参照する。exit 255は今回も隔離rootにCCCI endpointがないためで、daemon機能成功を意味しない。

### FSD/RPC副作用台帳

| 分類 | QEMU隔離環境で記録された観測 | C実機 |
|---|---|---|
| 読み取り | musl依存load後の初期path探索。正確な成功read内容はprivate trace再検証不可 | 未確認 |
| 書込み | FSDがprivate `/proc/<pid>/oom_score_adj`をwrite openしようとした | 未確認 |
| ioctl | 既存trace集計0 | 未確認 |
| socket/connect/bind | 既存trace集計各0 | 未確認 |
| NV関連ファイル操作 | FSD/RPC後続NV操作は観測範囲外。過去Stage6記録は同一個体RAM上data準備に言及 | 未確認。modem-side effect不明 |
| sysfs操作 | FSD `/sys/kernel/ccci/version`探索 | 未確認 |
| device nodeアクセス | FSD `/dev/kmsg`、`/dev/ccci_md1_sta`探索。RPC `/dev/ccci_rpc`探索 | 未確認 |
| プロセス管理 | daemon起動と有限timeout下の終了を実施。host processへの接続なし | 未確認 |

この台帳は初期隔離試験で見えた試行を記録する。daemon起動後にCCCIを介してmodem側へ届く操作・NV効果・READY/RF挙動は未確定であり、実機起動を許可する証拠ではない。

### Phase 2 gate

| 項目 | 判定 | 根拠 |
|---|---|---|
| Attestation署名検証 | BLOCKED | 検証器とsynthetic test実装。対象用署名証拠なし |
| Trust anchor管理 | BLOCKED | 外部pin対応実装あり。管理されたpinの提供・照合なし |
| provenance照合 | BLOCKED | fail-closed照合あり。image/source/APIの真正な対象receipt不足 |
| packer安全性 | synthetic suite実行結果参照 | bundle作成の権利gateは未通過 |
| QEMU再現試験 | PASS（隔離loader smokeに限定） | Phase 3でarchive直読込みrunnerとextracted-root runnerを再実行。FSD/RPC各255、ioctl/socket/connect/bind各0。機能成功ではない |
| 副作用台帳 | PARTIAL | 隔離初期観測を記録。実機の副作用は未確認 |
| 自動テスト | 実行結果参照 | `test_modem_*.py`。bundle fixtureは人工的小ファイルでvendor payloadなし |
| C専用bundle | 作成しない | 権利/provenance gate未達 |
| C号機実機試験 | NOT_TESTED | この作業では対象機器へ接続しない |

synthetic packer suiteのPASSはruntime利用権や実機安全性の承認ではない。

### Phase 3による追記訂正

Phase 2記録時点で「private archive/logがこのhostに存在しない」とした記述は誤りだった。資産は公開repo外の `/home/masataka/private/cunit-modem-debian13-20261208/` とStage10 package保存先に存在していた。Phase 3でarchive SHA-256、private traceのサイズ/SHA-256とrunner、QEMU再実行結果を確認し、差替えではなく上記証拠台帳へ追記した。vendor payload/traceは公開repoへ追加していない。
