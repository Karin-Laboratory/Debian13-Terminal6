# C号機モデム Stage10 runtime回収・Debian互換性評価（2026-12-08）

## 対象と安全境界

ローカル開発資産、Stage9B/Stage10記録、非公開アーカイブをホスト上で読み取り調査した。実機への転送、デーモン起動、CCCI ioctl、AT/MIPC要求、SIM操作、網登録、route変更、無線送信、再起動、slot操作、firmware/NV書込みは行っていない。C号機のEthernet、SSH、Wi-Fi、JP規制設定は変更していない。

## Stage10成功環境から回収したもの

| 項目 | 確認結果 |
|---|---|
| CCCI/MIPC runtime | 非公開Stage10/Test26/Stage6 archiveを回収。runtime archive SHA-256は `f4b80438958896710661bae9d66154a629386af3b84f2f4d7d6b0b5bf357ea7d`。5つのローカル保管系統で同一hash。公開リポジトリへbinaryは複製していない。 |
| 実行物 | `ccci_fsd`, `ccci_rpcd_com`, `mipc_wan_cli`、musl loader、共有ライブラリ群、診断物を確認。Stage10系の旧kernel moduleは6.18.44向けのためC候補から除外。 |
| netagent | `mtk_netagent`, `libnetagent.so`, `libstdc++.so.6`, UCI設定を含むarchiveのhashは `a680e028f12df27582a6f4e887487a60881438005f3bfa5d6fcf27b3cd70af7a`。これはStage6 lineage候補としてhash確認済みだが、Stage10実行ログに実行物のarchive hashがなく、実行個体との完全一致は未証明。 |
| Stage10 package | B号機用P25/P26とEEPROM/calibrationを含む部分的なdraft package。C号機へのimage・EEPROM流用は禁止。個体別unlock helper/credentialは記録対象外。 |

## 依存関係と実行順序

Stage10の実績から再構成した順序は、(1) RAM jail準備、(2) FSD起動、(3) RPC起動、(4) 条件を照合したCCCI START、(5) CCCI状態を有限回pollしてREADY/exceptionを識別、(6) MIPC制御と必要なnetagent、(7) PDN後にCCMNIへ個体の応答値とhost routeを設定、である。Stage10 LTE成功時点ではFSD/RPCが既に動作し、CCCIは `md1:4`、LTE IPv4、ICMP、DNS、TLS検証済みHTTPSが確認された。Stage10の再起動後自動接続、IPv6、NRは未確認。

| コンポーネント | ELF/依存関係・API evidence | 未確定事項 |
|---|---|---|
| `ccci_fsd` | AArch64 ELF、interpreter `/lib/ld-musl-aarch64.so.1`。libnvram、libfile_op、libubox、libgcc_s、libcを要求。 | C号機上での副作用、永続領域への書込み条件、C用device node map。 |
| `ccci_rpcd_com` | AArch64/musl。libccci、libuci、libubox、libgcc_s、libcを要求。Stage10 wrapperはccci_fs/rpc/md1_staとttyCMIPC3/6を許可。 | Cの正確なRPC node/API・local socket一覧。 |
| CCCI START/STOP | Stage10 helperはREADY前の状態とdaemon数をガードし、READY/exceptionを有限poll。stop helperは失敗状態だけに限定。 | Cでの正確な状態遷移・対応driver sourceの照合。既存helperをCで実行する許可はない。 |
| MIPC | `mipc_wan_cli`はmipc_msg、ql_at、json-c、ubus/ubox、alsa等を要求。Stage10ではREADY後に状態照会とdata callを実施。 | 全メッセージschema、C用設定、実際のsocket一覧。 |
| RIL | 回収したStage6 runtime archiveに独立したRIL daemonは確認できない。Stage10成功記録の短い経路はMIPC CLIとAT helper。 | RIL binary/sourceのlineage、利用・再配布権。現段階の必須要件にしない。 |
| netagent | 別archiveに含まれる。Stage10実行ログにUCI警告があるが、記録されたLTE通信は成功。 | 正確なStage10実行archive hashと、最初のMD READYに必要かどうか。 |
| NVRAM | Stage10にはnvram_daemonとRAM jail準備がある。NVRAM daemonはmodem-side effectsを持ち得る。 | C固有layout、安全なread-only境界、永続性、副作用。Cでは未承認・未監査のため実行対象外。 |
| IPC/device jail | Stage10はRAM上のchrootと許可nodeのbind mountを利用。block deviceはjailに置かない。boot状態はRAM snapshot。 | 全ソケットとサービス間IPCの完全な記録はない。 |

Stage10のMIPC timeoutはjail内 `/sys/kernel/ccci/boot` の通常ファイルsnapshotが `md1:0` のままだったことに起因し、実sysfsのread-only値 `md1:4` でRAM snapshotを更新後に応答した。これはsysfsへの書込みではない。

## Debian互換方式

| 方式 | 評価 |
|---|---|
| Debianで直接実行 | 不適。ELF interpreterとOpenWrt musl/ABIライブラリがDebian標準パスにない。Debian glibc/system librariesは置換しない。 |
| 私有musl loader/libs併設 | 技術的には成立可能。プロセスごとにprivate loader/rootを使う。ただしkernel API、device node、設定、NV、起動順序は別途必要。 |
| 最小OpenWrt userspace chroot | 最短候補。Stage10で実績のあるRAM jail方式をDebian kernel上に構成する。B専用ガードやdevice allowlistをそのままCへ流用しない。 |
| glibc向け再ビルド | vendor source未回収のため不可。 |
| Debian native adapter | 後段候補。documented/権利確認済みCCCI/MIPC APIが必要。現時点ではQMI/MBIMを前提としない。 |

ホスト上で20個のAArch64 ELFについてinterpreter/DT_NEEDEDを検査し、archive内で依存名がすべて解決することを確認した。bundled musl loaderを使う単純なAArch64動的probeはqemu-aarch64上で成功した。これはloaderのsmoke testであり、vendor daemon実行やC kernel ABIを検証した結果ではない。2つのdaemonにlibgcc_sのGLIBC_2.0 version needが見えるため、vendor symbol/version bindingは依然未実証。

## Kernel provenanceとDMA判断

C Debianの製造receiptは、kernel `6.18.63-debian-t6-proto2`、source commit `56b85307ef8b4b826c1c0172af490e2550a565cf`、private recipe `e1254a5cf45131c2200dd12656971e28a2895429`、source archive SHA-256 `5ef5e2b440e73b0bea651e1a1bccf8d355c5758d715ff38b737d0109e5b9c211`、config SHA-256 `a96a7d4f563f828df8b81a1f305c24e37443c1c63be149cf6c894772aacdb9b9`を記録する。build proofのstable base/targetはそれぞれ6.18.44 commit `1efe5d048a391de3ead2804b2e7f86376c356cc5`、6.18.63 commit `1cdda838e8475edf89b73ff0cc952005dd0b1fa7`。稼働Cは6.18.63を報告する。Imageと全 proprietary patch/source setを独立に結び付ける監査は未完了。

Stage10のMT6990 FE-reset patchはinitial reset前後で既存MED DMA設定を扱い、Stage8の実機時系列はreset後のregister消失を支持する。Stage10では手動DMA復元なしでLTE通信が成立した。一方Stage6/Test26の記録はringがzeroでもMD READYに到達しており、DMAはCCCI control-plane READYの単独条件と証明されていない。6.18.63上のFE reset順序・初期register状態との比較がないため、patchは移植せず、必要とも断定しない。CのCCCI state machine、DPMAIF、MED DMA、DTS/reserved-memory/IRQ、`scp-sys-md1-main`、MTCMOSの完全なproprietary source crosswalkも未完了。ログ上のlookup failure/dummy MTCMOSと `md1:0` の因果はUNKNOWN。推測MMIO書込み・旧module流用は禁止する。

## 次段階の候補と復旧境界

ホスト限定のruntime cloneは `/home/masataka/private/cunit-modem-debian13-20261208/compat-stage10` にあり、原archiveは未変更。これは候補であり、まだC用bundleではない。B用P25/P26/EEPROM、旧module、unlock credential、SIM/NV情報は除外する。

C上の起動/停止スクリプトは未作成・未実行。C固有のruntime権利、NVRAM副作用、node/API、source/state machineを確認後に、UART/SSH/Wi-Fi/Ethernetのbaseline、block-deviceなしのRAM jail、最小node allowlist、FSD/RPC起動とログ観測を準備する。CCCI START、SIM/個体lock解除、RF/網登録、data callは別ゲートで、各々明示的な対象・上限・復旧手順が確認されるまで実施しない。LTE経路試験は将来、ccmni専用のaddress/host routeだけを使い、default route/ip rule、forwarding/NAT、実験VLANを変更しない。volatile trialで状態異常があればSTOPを推測実行せずUARTと承認済み復旧経路を保つ。

今回target変更はないためrollback対象はない。

## 判定

- Stage9B/Stage10 asset recovery: PASS（ホスト上の共通runtimeと記録を特定）
- ELF/dependency inspection: PASS（static dependency closure）、PARTIAL（vendor symbols/device API）
- musl compatibility smoke test: PASS（probe only）
- C-ready private runtime: PARTIAL（C個体化・権利・NV/node監査前）
- 6.18.44/6.18.63 kernel provenance: PARTIAL（receipt/hash/commit特定、full image-to-patched-source auditは未完）
- RIL/netagent exact execution lineage: PARTIAL
- C modem start procedure: BLOCKED（C-specific side effects/API and explicit live-test gate outstanding）
- C modem READY/SIM/registration/PDN/LTE: NOT_TESTED
- C device changes: NONE


## 2026-12-08 追補: 最小READY候補と隔離QEMU

Stage6の成功系列、musl symbol version調査、QEMU/strace実測、READY前後のゲートは [最小runtime・MD READY準備記録](CUNIT-MODEM-MIN-READY-QEMU-20261208.ja.md) を参照。

追補調査では、FSD/RPCに見えた `GLIBC_2.0` version needは同梱 `libgcc_s.so.1` が提供するversion definitionと照合した。これはDebian glibcへの依存を意味しない。一方、daemon全体のtarget symbol bindingやC kernel ABIは未検証であり、実機互換性の証明ではない。