# C号機 Phase 5: signed P25系譜・CCCI API・最小制御面

調査日: 2026-12-08 JST
開始commit: `83c83adb8bda61a4f4ef1c6ac3e34562be561b5b`
対象runtime: Linux `6.18.63-debian-t6-proto2`
範囲: host-only artifact/source inspection。C号機アクセス、device node操作、daemon起動、START/STOP、SIM/NV、radio、rebootは行っていない。

## 1. Phase 5総合判定

| 項目 | 判定 | 理由 |
|---|---|---|
| signed P25回収・SHA | PASS | 保持済みsigned P25を再hashし、`74c1…936e`一致 |
| signed P25 Image/DTB抽出 | PASS | host-only boot-v2抽出値が既知値・独立crypto receiptと一致 |
| proto2 source/config/build receiptとのjoin | BLOCKED | proto2 receiptはunsigned P25 `6f6e…0820`を指しsigning未実施を記録。signed receiptは別source commit `2982afe…`を記録しkernel source/build inputsを特定しない |
| exact DTS/DTB source | NOT_FOUND | signed payloadとhash一致するDTB source/build receiptなし。同じ裸DTB bytesはKVM artifact pairにも存在するがP25向けbuild sourceの証明にはならない |
| exact signed Imageの再現 | NOT_TESTED | matching source/recipe/toolchain/patch setを回収できず、推測再buildはしていない |
| CCCI API crosswalk | PARTIAL | SDK sourceとLinux 6.18.63候補kernel sourceは関数単位で比較。candidate kernel treeとsigned Imageの結合は未証明 |
| vendor-free最小制御面 | PARTIAL | state/READY event observationの狭いAPIは設計可能。Modem STARTに必要な認証・順序・lifecycle根拠と権利確認がなくコード化しない |
| 権利・trust anchor | BLOCKED | Phase 4の判定を維持 |

この作業で回収した signed P25 と payload のhashは、同P25の製造kernel sourceが特定できたことを意味しない。receipt中のsource commit識別子を「kernel source commit」と読み替えない。

## 2. Artifact/receipt crosswalk

### 2.1 signed C P25

保存先: `/home/masataka/private/cunit-p44-acceptance-20261127/github-artifacts/DEBIAN13-CUNIT-420FF1B8-SIGNED-UNTESTED-p25.img`
SHA-256: `74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e`
size: 33,554,432 bytes. P25は読み取り専用で扱い、device writeなし。

boot-v2のkernel sectionと64-byte DT prefixを分けて抽出した。DTB SHAはFDT本体（prefix除外）。

| Payload | Bytes | SHA-256 | 照合 |
|---|---:|---|---|
| kernel gzip section | 9,299,877 | `9db338326e1be57f4636fdbd258ecfd862e9beb637a3491245086801a58b202c` | 再抽出一致 |
| decompressed ARM64 `Image` | 18,921,480 | `141b6750698cb362169cc150974b3464577d6ab5fa98aa941449fc3990c8ad00` | Phase 5 known value一致 |
| full DT section (64-byte prefix + FDT) | 148,817 | `49fc129e2dd7ccc2d2ed4c0c4cac461e33566e2dda164f4ec06d5577baa4286a` | independent pair receiptの`dtb_table_sha256`と一致 |
| raw FDT/DTB | 148,753 | `a6bef90e18c0a16934e6c4196fea60408a1fed08b6ef9b62c7fbe5d7c5632d91` | Phase 5 known valueおよびindependent crypto receiptと一致 |

`cunit-wifi-pair-test-20261120/assets/INDEPENDENT-CRYPTO-RECEIPT.json` SHA-256 `7990002213c03c656bc88f436c7013d033f1f2991211109b8144c84e749dfcb0` は、signed P25 hash、Image hash/size、DTB hashを同一artifactの独立署名検証結果として結び、`signed_body_same_as_unsigned_required=true` / `signed_body_unchanged=true`を記録する。これは署名後にboot payloadが変わっていない証拠であり、どのkernel sourceがpayloadを生成したかの証明ではない。

`cunit-p44-acceptance-20261127/github-artifacts/BUILD-RECEIPT.json` SHA `1f857d5ca095ff01af18ee2484c5d8ab3b2802585cf1f81678637116e1fcaa1e` はP25 SHA、kernel release、P44 ZIPを記録し、`source_commit=2982afea6230b0a7264fdfb7af1352ab91e330b0`を記す。このcommitは対象Terminal6 repoの `dot/cu25-p44-dual-lan-20261125` branch上の文書変更で、kernel source commitではない。receiptはImage/DTB input hashes、kernel config、Module.symvers、全downstream patch、toolchainを特定しない。

同P25の64-byte DT prefix + FDT sectionは、unsigned wifi pair manifest上でKVM baseline artifactから保持されたDTB sectionとしても同じhashを持つ。binary payloadの再利用元候補を示すが、P25 build recipe、DTS source、kernel Imageとの同一buildを示さない。

### 2.2 proto2 unsigned build proofとの分離

`/home/masataka/private/debian13-proto2-build-20261112/meta/MANUFACTURING-RECEIPT.json` SHA-256 `1708bc1b3633d9a914c324848f0cc2d76fd6998fe1b1e3dee88e6fe3403a8324` は、prototype 2のunsigned P25 `6f6e1a07414b1e2f19bb3b8d5b501a78c4fe028621e97f8ac44a360a9d150820`を記録し、`signing=NOT_EXECUTED`と明示する。

| 項目 | proto2 unsigned proof | later signed P25 |
|---|---|---|
| P25 SHA | `6f6e1a07414b1e2f19bb3b8d5b501a78c4fe028621e97f8ac44a360a9d150820` | `74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e` |
| Image SHA | `b267b233501f76f62f747ed14c1b30b8d0ae01543f71adf87b7181b0640b7dde` | `141b6750698cb362169cc150974b3464577d6ab5fa98aa941449fc3990c8ad00` |
| DTB SHA | `f9f24ba152d6714626b6c79c205cf190b3875629ef60d73357c769d2d2ea10e3` | `a6bef90e18c0a16934e6c4196fea60408a1fed08b6ef9b62c7fbe5d7c5632d91` |
| kernel config SHA | `a96a7d4f563f828df8b81a1f305c24e37443c1c63be149cf6c894772aacdb9b9` | signed artifact receiptに記録なし |
| Image bytes | 18,962,440 | 18,921,480 |
| DTB bytes | 148,765 | 148,753 |

したがって signed P25をproto2 build receipt/source/config/Module.symversへ接続しない。以前に未検出だったsigned P25と独立payload crypto receiptは実体回収済みだが、製造系譜は未解決のまま。

### 2.3 近傍kernel build assets

| file | SHA-256 | signed P25 relation |
|---|---|---|
| proto2 `build-proof/kernel.config` | `a96a7d4f563f828df8b81a1f305c24e37443c1c63be149cf6c894772aacdb9b9` | unsigned proofと一致するconfig。signed Imageとのjoinなし |
| proto2 `build-proof/Module.symvers` | `a617c314fbc43c41c11e11b4b4529d2d99ba56e9a495518569913b2a0df7c026` | unsigned build proofの10,263 rows。signed P25との同一build証明なし |
| proto2 `build-proof/kernel-build.log` | `96ed881517cdbc57817623121c5c772ccb5fc276f87fe37a9f9f27dcb594657f` | proto2 build log。完全なinvocation/toolchain lockとsigned payload joinなし |
| proto2 manufacturing receipt | `1708bc1b3633d9a914c324848f0cc2d76fd6998fe1b1e3dee88e6fe3403a8324` | `56b853…`、private recipe `e1254…`、expected archive SHA `5ef5…`を記録するが、signed P25を指さない |

expected source archive SHA `5ef5e2b440e73b0bea651e1a1bccf8d355c5758d715ff38b737d0109e5b9c211`一致の実archive、private recipe commit object/repository、signed build runのkernel Image input/output receiptは今回のlocal/GitHub調査でも未発見。proto3 source archive SHA `81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71`、config `b164811ae1a5246c694b641323f96e2e8f1842342529aea8e858dddb80f9887d`、DTB `f9f24ba…`はproto2証拠と異なる。proto3のconfig/log/DTBやsigned outputをproto2/signed C P25の製造系譜に流用しない。

### 2.4 Source/recipe conclusion

- `56b85307ef8b4b826c1c0172af490e2550a565cf`はpublic source repoのcommitで、proto2 receiptのpublic source integration revisionである。kernel upstream base stable commitsは`1efe5d048a391de3ead2804b2e7f86376c356cc5`と`1cdda838e8475edf89b73ff0cc952005dd0b1fa7`とreceipt周辺記録にある。
- `e1254a5cf45131c2200dd12656971e28a2895429`はprivate recipe識別子としてreceiptにあるが、Git object/treeとrecipe本体は回収できていない。
- signed P25側の`2982afe…`はP44 runbook文書commitでありkernel source identityではない。
- toolchainの厳密な実体/digest、full downstream patch set、署名前後の同じunsigned P25 artifact、signed Image build intermediateはNOT_FOUND。
- 既知signed Image/DTBの逆算再構築は行わない。実測hashと異なるunsigned proofは別系譜として保存する。

## 3. CCCI source crosswalk（candidate only）

### 3.1 Evidence identity and binding

SDK selected source root: `/tmp/rg620t-phase4-inspect/T830/mtk/package/`。SDK original ZIP SHA `86c5a9c3018fe4653e567f04bbfef2619a213653f665d26dedd6e40657f0301d`、SDK tar SHA `71cb137873f272f657f6924800065eb015838b934f2c9bc4293c1bbbe3dedff6`。

- SDK FSD `ccci_fsd/src/ccci_fsd.c`: `42b44ede39e9f67dd15c54792e62ae40b5b9e8c98020ffb074769f4f8b008af8`.
- SDK FSD platform header declarations: recorded CCCI header SHA `e4bd3eafa3607ff2fc1bf0a30c92b643f49e3435ea6830a7e7023cd5a8be550a`.
- SDK RPC `ccci_rpcd_com/src/ccci_rpcd.c`: `2ba5fde9bd5c1e7129cb86f766724635b1c8fdcbfd3c88beb06cefd790ca36c5`.
- Stage10 FSD binary SHA `d24cadb7eb047f56e531be07af6096e75e6fcc6df018fb596394b56b37b9d95f`; RPC `ab6322bc2bcdf7a5dd3c48252455d031a44d6cbdf18726b1a6afb71919ccb07f`. Static strings confirm node/version paths, not full ioctl call arguments or selected stream branch. Stage10 binary-to-SDK source equivalence is not established.
- candidate kernel source root `/home/masataka/private/debian13-proto3-build-20261112/kernel/drivers/misc/mediatek/eccci/`; this 6.18.63 tree/config differs from proto2 receipt and is not joined to signed P25. Every kernel conclusion below is candidate-only.
- candidate `ccci_fsm_ioctl.c` SHA `2051c95d7c7306d8a3268072660cfcbba074638914cdccba422df4adbef281bf`; `ccci_fsm_monitor.c` SHA `a95642a158154ff2084d81183042956df9d16b6c722d3b3dab6b3ab0d1670a30`; `fsm/ccci_fsm.c` SHA `74a158ec6eac270ad30f958f6b69a25c6767867fd258b107e0d319a0fc478bab`; `port_cfg.c` SHA `425984139b6ddf23c3f3e33ba603f94b65529ebf2f936d062500b60a337adc56`; `port_char.c` SHA `2a89ce88f51613ee29ce412a711ebbf008140b5a265c3e27596b26fecc6406d7`; `port_rpc.c` SHA `b0ebe1f885783a524ca7b1fac26d45f1c200c60f5d88c8adaa6de2883b9931b6`; `inc/ccci_core.h` SHA `eaf9695caf58121c50eecaf9a1e1ee95f373612941dcd91a3dcf0b8b8d2aab5d`.

### 3.2 API matrix

The ioctl sizes below are Linux generic ioctl encoded sizes; legacy FS/RPC requests encode size 4 although userspace passes a pointer to an 8-byte request struct. `fs_stream_msg_t` / `rpc_stream_msg_t` each contain two 32-bit values `{length,index}` and are 8 bytes under the SDK ABI. Encoded ioctl size is not the pointer payload size.

| API | SDK userland source and behavior | Candidate 6.18.63 source | Compatibility / target bind |
|---|---|---|---|
| MD state | `ccci_fsd.c:get_modem_status()` invokes `ioctl(DeviceFd, CCCI_IOC_GET_MD_STATE, 0)` and uses ioctl return as state. `_IOR('C',1,unsigned int)` = `0x80044301`, direction READ, encoded size 4. | `inc/ccci_core.h`; `fsm/ccci_fsm_ioctl.c:ccci_fsm_ioctl()` uses `put_user(state, (unsigned int __user *)arg)` and returns copy status (0 or `-EFAULT`), not state value. | **MISMATCH if paired**: null arg is not a valid output pointer; successful return is status, not state. SDK FSD source vs Stage10 ELF relation is unproven; candidate source vs signed Image is unbound. |
| State monitor path | FSD/RPC open `/dev/ccci_md1_sta` with `O_RDWR` and read `struct md_status_event`; SDK header layout has timestamp, md_id, event, reason[32] and ABI-dependent `timeval`. | `fsm/ccci_fsm_monitor.c` names nodes `ccci_monitor`, `ccci2_monitor`, `ccci3_monitor`; `port/port_cfg.c` places monitor first in char-port table. No generated alias to `ccci_md1_sta` identified. | **BLOCKED**: node alias and event struct ABI are not joined. Do not open/close. |
| Monitor simultaneous open | FSD and RPC each request their own status FD. | `dev_char_open()` returns `-EBUSY` when `usage_cnt` is nonzero. | Candidate permits one open; two daemons conflict if they share a node. Actual alias/start order/FD sharing unknown. |
| Monitor close | Daemon lifecycle closes FD on shutdown/exit. | `dev_char_close()` decrements count, drains event skb queue, then calls `force_md_stop(monitor_ctl)`. Candidate `fsm/ccci_fsm.c` implements that stop request. | **Not passive**: close may request modem stop. No live node operation performed. |
| FS endpoint | `/dev/ccci_fs`; legacy `GET_INDEX=_IO('K',1)`=`0x4b01` (NONE,size0), returns slot index or negative errno. `SEND=_IOR('K',2,unsigned int)`=`0x80044b02` (READ,size4); passes pointer to 8-byte `{length,index}`. | `port_cfg.c` configures `ccci_fs` generic char port. `port_char.c` implements read/write and generic FSM ioctl dispatch; no `K` namespace handlers found. | Legacy ioctl path incompatible with inspected candidate absent another compatibility layer. |
| FS stream mode | `ccci_get_version()` reads one byte from `/sys/kernel/ccci/version`; open failure defaults to SDK `ECCCI`. MD IDs 0/1/2 use stream for `ECCCI`, `EDSDA`, `ECCCI_FSM`; otherwise legacy. MD4 always stream. Stream uses read/write CCCI header plus FS op ID/payload and buffer slots. | Candidate generic char port implements read/write. Packet buffer definitions are in `inc/ccci_bm.h` and `port/port_char.c`. | **Plausible only**: exact sysfs value and framing vs signed Image are not bound. |
| RPC endpoint | `/dev/ccci_rpc`; legacy `GET_INDEX=_IO('R',1)`=`0x5201`, return slot index/negative errno. `SEND=_IOR('R',2,unsigned int)`=`0x80045202`, passes 8-byte `{length,index}` pointer with encoded size4. | `port_cfg.c` defines `ccci_rpc`; `port_char.c` and `port_rpc.c` handle stream RPC through char port. No `R` legacy ioctl handlers found. | Legacy path mismatch candidate; stream packet/slot framing needs conformance proof. |
| start/control ioctl | `_IO('C',11)` and `DO_START_MD=_IO('C',13)` are control requests, distinct from GET state. | `fsm/ccci_fsm_ioctl.c` checks commands and caller identity; monitor forwards ioctl to FSM. | No control ioctl invoked. Accepted START request is not READY evidence. |

Ioctl numbers derive from SDK macros and generic Linux `_IOC` encoding. They describe source semantics, not Stage10 branch selection or the actual C Image ABI.

### 3.3 What SDK source resolves

- FSD stream decision is conditional: it reads one byte from `/sys/kernel/ccci/version`; if open fails helper defaults to `ECCCI` and chooses stream for MD1. RPC has corresponding threshold logic.
- In stream mode FSD/RPC use `read`/`write`; legacy GET_INDEX/SEND slot ioctls are used only when `stream_support==0` (MD4 is forced stream).
- This SDK source does not prove Stage10 ELF was built from it. SDK and Stage10 executable hashes differ and no source build join exists.
- Candidate kernel source reports `ccci_monitor` and close->force-stop. It does not establish signed P25 node naming/lifecycle without source/Image join.

## 4. Vendor-independent minimal control-plane design

The first independent Debian-native component can be a **read-only monitor consumer**, not a modem starter:

1. Consume a documented, already-authorized kernel state/event source.
2. Report `CCCI_DRIVER_PRESENT`, `MD_STATE`, event timestamp and source identity; distinguish driver presence, MD READY and missing event source.
3. Do not send START/STOP/reset, FS/RPC messages, NVRAM, MIPC, SIM or network commands.
4. Avoid musl/chroot/vendor libraries. Debian glibc C/Rust suffices for `open/read/poll/ioctl` once a lawful exact ABI is available.
5. Synthetic pipe/socketpair/fake ioctl tests can verify parser and timeout only, never modem compatibility.

No code was added: target ABI and lifecycle are unproven, and the candidate monitor close path may stop MD. A non-destructive state interface or corrected close contract is required before a client owns its FD lifecycle.

### READY prerequisites and independent data path

| Stage | Gate/evidence | State |
|---|---|---|
| 1. CCCI driver init | exact source/Image/DTB/config identity; CCIF/DPMAIF probe, reserved memory/DMA/IRQ contracts | BLOCKED |
| 2. Modem start | authorized start path, caller identity, side effects, order, stop/recovery design | BLOCKED; no START |
| 3. MD READY | validated event/state ABI and handshake result beyond ioctl acceptance | BLOCKED; no device activity |
| 4. SIM recognition | separate SIM service/protocol and data handling | NOT_TESTED |
| 5. Network registration | RAT/PLMN/operator policy and lawful RF gate | NOT_TESTED |
| 6. PDN establishment | APN/auth context and session evidence | NOT_TESTED |
| 7. CCMNI interface | binding, MTU, route and packet counters | NOT_TESTED |
| 8. IPv4 | separate approved packet/route/DNS test | NOT_TESTED |
| 9. IPv6 | separate approved addressing/route test | NOT_TESTED |
| 10. 5G NSA/SA | modem, firmware, operator, region capability and RF/network gate | NOT_TESTED |

MED DMA/DPMAIF/CCMNI belong to post-READY data-plane investigation unless exact source proves earlier dependence. No such evidence was established.

## 5. Vendor dependency reduction

| Layer | Strategy | Gate |
|---|---|---|
| Debian monitor/status client | implement independently after stable non-destructive API definition | exact ABI, alias, close semantics |
| FSD/NVRAM service | do not execute/rebuild proprietary SDK sources without written local-use/rebuild rights | rights plus NVRAM request semantics |
| RPC daemon | do not reuse; establish whether READY needs it | source/right proof and dependency map |
| MIPC/netagent/RIL | keep outside MD READY minimal scope; likely later control/data orchestration | exact runtime lineage and API rights |
| generic OSS | use exact source revision/license-cleared dependencies only | source/hash/license join |
| musl compatibility root | not needed for new native monitor; relevant only if vendor executable is later authorized | no present need |

Only individually identified NOTICE-covered AOSP files may be separated from proprietary CCCI integration. Do not copy proprietary source into a purported clean-room adapter; derive only from public/lawful interfaces and independently documented contracts.

## 6. 次に必要な製造資産

1. The exact unsigned P25 that signed to `74c1…936e`, or signed receipt that identifies pre-sign P25 SHA and proves signature-only transformation.
2. Kernel source archive/tree SHA, commit(s), full ordered private patch series, `.config`, compiler/linker/toolchain/container digests, full invocation/environment, `Module.symvers`, `vmlinux`/`Image` input/output hashes and build log.
3. DTS and every included DTSI hash, `dtc` version/flags, generated DTB SHA and byte-identical relation to extracted signed FDT.
4. Join of kernel/DTB outputs to pre-sign P25 sections, then signature receipt from pre-sign P25 to `74c1…936e`.
5. Modules archive and vermagic/build ID/hash list bound to same build.
6. After join, compare Stage10 binary ABI (or exact source) against exact kernel ioctl, stream framing, node alias and lifecycle. Keep device tests separately authorized.

## 7. Rights and search scope

Phase 4 rights findings remain unchanged: MediaTek confidential/proprietary FSD/RPC/NVRAM notices, `libccci` metadata/header conflict, and missing Stage10 runtime rights. No SDK vendor source was built, modified or copied to target repo.

Searched permitted host paths under `/home/masataka/private`, `/home/masataka/projects`, `/home/masataka/wr9500n`, local build proof and Git objects/branches plus relevant public repo/Actions metadata. NAS was not accessed because supplied project network policy forbids NAS and unrelated LAN hosts. Exact proto2 archive SHA, private recipe object/tree, full signed P25 source binding, signed Image build intermediate and a matching DTS source were **NOT_FOUND** within inspected authorized sources; this does not prove no backup exists elsewhere.

## 8. Phase 5検証記録

- Recomputed SHA-256 for signed/unsigned P25s, proto2 config, `Module.symvers`, build log, receipts, candidate CCCI source, SDK sources and Stage10 FSD/RPC binaries.
- Extracted signed/unsigned boot-v2 sections host-only. Signed Image/DTB matched known values and independent crypto receipt; unsigned values remain separate.
- Proto2 config hash matched its recorded expected value; Module.symvers has 10,263 rows. No signed-P25 module/vermagic set bound to this Image was found.
- Static SDK ioctl/stream branch and candidate FSM/port/monitor source reviewed. No compile, module load, ioctl call or node operation.
- No QEMU loader smoke repeated. No fake endpoint test added and no implementation code added because target semantics/lifecycle remain unresolved.
- No device or NAS access.

## 9. 次の実装ゲート

製造担当者から§6のpre-sign artifact、signature-only receipt、kernel Image/DTB source inputs/build environment一式を回収する。揃うまではproto2/proto3 candidateでtarget CCCI compatibilityを確定しない。並行してrights holderからFSD/RPC/NVRAM利用・改変の書面許諾を得る。source join後、Debian monitor clientのnon-destructive close contractを解決し、synthetic-only ABI parser testsを作る。その後もMD READY試験は独立承認ゲートとし、SIM・registration・PDN・data path・RFへ自動拡大しない。
