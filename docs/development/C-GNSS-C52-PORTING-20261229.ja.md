# 内蔵GNSSを別のTerminal 6へ移す手順（Debian 13・C52c）

2026-12-29 ｜ 対象は既にDebian slot Aを運用できる機体。**参照版は `auto52c.tgz`**。C号機では通常再起動と完全消灯後の再投入で、自動3D測位・LTE・Tailscale・有線とTailnetのSSHが復帰した。他号機は未試験。移植作業は対象機ごとに以下の順で進める。

| いまの状態 | 次の作業 | 進めない条件 |
|---|---|---|
| 資産を探している | §1でC52cの原本を再現 | NASへのアクセスがない、ハッシュ違い |
| 他号機のDebianが動く | §2で起動基盤と復旧経路を採取、§3で個体差を処理 | 純正B・UARTで回復できない、ABIやDTの根拠が不足 |
| 対象機専用の候補がある | §4でRAM試験、§5で3Dと共存、§6で測位中の正常停止を検証 | GNSS通電の再試行が必要、保護異常、停止を立証できない |
| RAM試験・終了に合格 | §4の永続化を実施、§5・6を通常再起動と完全電源断の双方で検証 | 管理・LTE・ストレージに回帰がある |

根拠は [初測位](https://github.com/Karin-Laboratory/Debian13-Terminal6/blob/main/docs/development/C-GNSS-C52-FIRST-FIX-20261229.ja.md)、[自動起動・失敗例・再現実測](https://github.com/Karin-Laboratory/Debian13-Terminal6/blob/main/docs/development/C-GNSS-C52-AUTO-20261229.ja.md)、[P25設計憲章 v1.4](https://github.com/Karin-Laboratory/Debian13-Terminal6/blob/b99efb8e3b6d6d8894d29d1ebb3cec7a188c4df6/docs/architecture/P25-FOUNDATION-POLICY.ja.md)。実験途中のDraft PRやC49当時の未達記録と区別する。P25は起動・管理・復旧基盤、追加機能はP44。既存の署名・書込み承認は対象機に転用できない。

## 1. まず作業機だけで原本を再生成する

研究用NASの `Terminal_Pi6_C_GNSS_261229/c52-timeout-classification/` を以下の起点とする。GitHubには手順と照合値を掲載する。非公開の研究資産と各機の純正資産が別途必要。初回導入用のP25・P44配布物は含まれない。

| 目的 | 採用するもの |
|---|---|
| C52cの比較原本 | `auto52c.tgz` 内の `c-gnss52/` と `cmodem-radio/c-radio-provenance.sh` を一組で扱う。差分は `inventory.patch` と `order.patch` |
| 再生成用 | 初回版 `auto52a.tgz` と `c52-auto-b-pre.tgz` 内の旧radioファイルから、`c52-autoreplay.tgz` の **build52b → build52c** の順。中間版auto52bの配備は不要 |
| ドライバーとRAM試験の調査 | `c52-ready.tgz` の `porting/gnss52-timeout-classification/`、`porting/gnss52-trial/`、`porting/gnss52-position/` と `ko/conninfra.ko`。アーカイブのSHA-256 `063986e869563bc76d485e99e73f2ac15948962fbcec9f492637d21a8dccca1d` |
| 自動起動と停止の証拠 | `c52c-verified-boot.tgz`、`c52c-cold-verified.tgz` のハッシュは自動起動記録末尾。最終停止の観測用ファイルは§6の `c52c-stop.tgz` |

以下はNASの該当ディレクトリをカレントにして、非rootのLinux作業機で**新しいBashプロセス**から実行する。GNU tar・coreutils・findutils・diffutils・sed・awk・grep・Perlを使用。生成先は表示される一時ディレクトリだけ。比較用の仮の起動値を使う。生成した試験用ファイルを実機に渡さない。

```bash
set -euo pipefail
umask 077
a=$(pwd -P)
sha256sum --strict -c - <<'SUMS'
6a86582fa807793b5e481d51a0c87cbc71496051f3310a45adfd9fa1c60c6a97  auto52a.tgz
9039cf2480e00a90cdbc8a5be9b95acc7f8c12cf7bb8a3357536d045b696a9ab  c52-auto-b-pre.tgz
b38b1fc4e53d98916b4af67421793e038ca63074e44fb0c2b20a8be74548219c  c52-autoreplay.tgz
dec680d38e44b2e51dfaf7457bdd386d8fb056b267841e5183eadebfaa2df5ce  auto52c.tgz
SUMS
work=$(mktemp -d)
echo "$work"
st=$work/.local/state
src=$st/t6-gnss52/auto52a
old=$st/t6-gnss49/next
dst=$st/t6-gnss52/auto52c
mkdir -p "$src" "$old" "$work/ref"
tar --no-same-owner -xzpf "$a/auto52a.tgz" -C "$src"
tar -xOzf "$a/c52-auto-b-pre.tgz" cmodem-radio/c-radio-provenance.sh > "$old/c-radio-provenance.sh"
tar --no-same-owner -xzpf "$a/c52-autoreplay.tgz" -C "$work"
tar --no-same-owner -xzpf "$a/auto52c.tgz" -C "$work/ref"
for rev in b c; do
  HOME="$work" bash "$work/integration/build52$rev.sh" > "$work/build-$rev.log"
done
for d in c-gnss52 cmodem-radio; do
  diff -qr "$work/ref/$d" "$dst/$d"
  (cd "$work/ref" && find "$d" -printf '%m %p\n' | LC_ALL=C sort) > "$work/ref.mode"
  (cd "$dst" && find "$d" -printf '%m %p\n' | LC_ALL=C sort) > "$work/dst.mode"
  cmp "$work/ref.mode" "$work/dst.mode"
done
(cd "$dst/c-gnss52" && sha256sum -c --strict --quiet FILES.sha256)
(cd "$dst/c-gnss52/stages/base" && sha256sum -c --strict --quiet STATIC.sha256)
(cd "$dst" && sha256sum c-gnss52/FILES.sha256 cmodem-radio/c-radio-provenance.sh)
for disk in mmcblk0 mmcblk1; do
  out=$work/check-$disk
  bash "$dst/c-gnss52/stages/render-c52.sh" "$out" "$(printf 'a%.0s' {1..64})" "$disk" > "$work/$disk.log"
  (cd "$out" && sha256sum -c --strict --quiet SHA256SUMS)
  cmp "$out/ko/conninfra.ko" "$dst/c-gnss52/stages/base/ko/conninfra.ko"
done
echo 'C52c reference replay PASS'
```

検証済み。2ツリーの内容・モードが原本と一致し、GNSS側36ファイル、静的マニフェスト、両方の親デバイス名で生成した照合表が合格した。途中の差分は `build-b.log` 等へ出る。終了コード0かつ最後のPASSを確認する。

- `c-gnss52/FILES.sha256` のSHA-256 は `900c126e9ed7167c74b7de34549a407ff2706bec6682f3be4af3c7b3a029339e`
- `cmodem-radio/c-radio-provenance.sh` は `0ae103ca729c14d2112e3b84c9fc9ac4c6018f10512b5516ed45a4a58a82d85e`

ここで確認できるのはC用の起動一式の再生成まで。カーネル・モジュールの再コンパイル、実機での所有者・通電・測位は別途検証する。

## 2. 対象機の基準値と復旧方法を確保する

作業前に管理LAN、認証済みSSH、UARTの受信、予備の純正slot B、現行P25とP44のバックアップ・読戻しを確認する。対象機の既存LTE・Tailnet・AP等のサービス状態も控える。LTE起動前にSSHログインがあると保護停止する構成では、UARTを受信だけにしてLTE起動完了を待つ。以降の読み取り例は既存Debianの管理者用。結果は機体別の非公開台帳で扱う。

```bash
set -euo pipefail
export LC_ALL=C
. /etc/os-release
printf '%s %s\n' "$ID" "$VERSION_ID"
uname -mr
awk '{for(i=1;i<=NF;i++) if($i~/^bootslot=/){n++;print $i;if($i=="bootslot=a")a++}} END{exit !(n==1 && a==1)}' /proc/cmdline
root=$(findmnt -nro SOURCE /)
[[ $root =~ ^/dev/mmcblk[01]p44$ && $(findmnt -nro FSTYPE /) == ext4 ]]
disk=${root%p44}
[[ $(cat /sys/class/block/${disk##*/}/device/type) == MMC ]]
findmnt -nro TARGET,SOURCE,FSTYPE /
findmnt -nro TARGET,SOURCE,FSTYPE -T /run
lsblk -nr -o NAME,PARTLABEL,SIZE "$disk"
sha256sum /sys/kernel/notes
for n in 1 25 38; do
  node=${disk}p$n
  [[ -b $node && ! -L $node && $(cat /sys/class/block/${node##*/}/partition) == "$n" ]]
  sha256sum "$node"
done
cat /proc/sys/kernel/tainted
systemctl is-system-running
systemctl list-unit-files --state=enabled --no-legend --no-pager | awk '{print $1}' | sort
timedatectl show -p NTPSynchronized --value
```

- Cの基準はDebian 13 aarch64、`bootslot=a`、稼働中のrootがP44 ext4 rw、`/var/lib` も同じ領域、`/run` はtmpfs。初期起動時のroot指定だけで親を決めない。Cでは起動間でmmcblk0とmmcblk1が入れ替わった。区画番号・サイズ・PARTNAMEを復旧台帳と照合し、P25が `boot_a` であることを確認する。
- C49署名済みP25は `ee8501f412642103779ac6ad82ea7a525fba667cd9ba4780a2eae4d4df43efc0`、カーネル `6.18.63-debian-t6-proto2`、`/sys/kernel/notes` は `74b5665a1ae7f6a4dbf8f3bc35ab638ea47178edace627f2e8bdb4bdbbdfa786`。Cでのtaint期待値は4096。違いを調べ、名前やvermagicだけで互換と判断しない。
- 対象機のP1・P38・NV・校正・モデムFW・eSIM・SSH鍵・無線設定・Tailnet状態・起動成功印を維持する。他機のP44全体、P1やP38、起動ID、`/run`、保留印を移植しない。ハッシュ差を他機のデータで埋めない。

### B号機で判明した移植上の差分

[B号機での初回適用記録](https://github.com/Karin-Laboratory/Debian13-Terminal6/blob/main/docs/development/B-GNSS-B52-20261229.ja.md) を参照。新しい機体では、次の3点を§2の採取に加える。

- 平常時に `findmnt -nro SOURCE,FSTYPE /run/cmodem-trial/stock` と `systemctl show b-ready-once.service c-ready-once.service -p Id,LoadState,FragmentPath,DropInPaths` で実際の下層とモデムunitを求める。BではP39とb-ready-onceを使用し、Cと純正ファイル3本が異なった。RAM試験のpilot内部と事前検査の両方に同じ対象機の照合値を使う。
- ターゲットの旧P25のハッシュ参照箇所を検索する。Bのカーネル更新では3本に限定された。カーネル版名だけで候補を選ばず、両P25から取り出したカーネル設定・内蔵initramfs・DTB・シンボル名を比較する。MODVERSIONS無効時はCRCの一致で互換性を推定できない。
- 電源断前にもLTE限定で再度往復を試す。Bでは起動時の成功ログと数日後の実測が異なった。NTP未同期、管理サービスの失敗、UARTを開いたSSH終了後の監視消失も別々に記録する。UART受信の確認後、監視が独立して生存していることを再検査する。

## 3. 対象機用に作り直す箇所

| 照合先（原本の `c-gnss52/` 基準） | 対象機での作業 |
|---|---|
| `prechecks.sh` と `stages/base/profile.sha256` | ホスト名、区画、カーネル、起動成功処理、LANの実デバイス、LTE・管理・Tailnet関連30ファイルとその役割を採取。Cの外部LAN2は当該構成で `lan3`。SIM・APN・`ccmni1` 等も実測で決める |
| `stages/base/dt-check.sh`、`worker.sh.in`、`launch.sh.in`、`review.sha256`、`reader` | DT、SPMI、PMIF、PMIC、クロック、電源ドメイン、IRQ、予約メモリと既存ドライバーの所有権を確認。該当ABIで9モジュールと検査用readerの出所・動作を再確認 |
| `order/check.sh`、`order.sh`、`order/session.sh`、`order-verify.sh` | モデムの2プロセス、unit本体・追加設定、マウント元と順序を実機に合わせる。検査スクリプトの埋込みハッシュと独立した再検査側も合わせる |
| `position/`、`health.sh`、`verify-fix.pl` | 純正資産、デバイス名・所有権、pilot内のobserverハッシュ、`position/SHA256SUMS`、cgroup名を確認。旧 `c52-position` と自動版 `c-gnss52-position` を区別 |
| `controller.sh`、timer/service、兄弟ディレクトリの `cmodem-radio/` | systemd、管理経路、起動前の有効unit一覧とLTEの許可条件を対象機に合わせる。CのLTE制御スクリプトを他機へ上書きしない |

**カーネル差がある場合**　C52はC49のP25を維持し、C47由来の8モジュールとC52の `conninfra.ko` を組み合わせた。C49とビルド用カーネルの `Module.symvers` は共に `40bf9e49b138a92dba4abc10a621476cf8f06f0ac518a96d8515b75afa2fcd6e`。C52の `capture45.h` は `bfa7c32a37f35802ee11a03851c7daf63b4ee12624163721d8a134cf3900ec1f`、完成した `conninfra.ko` は `4e45951f9b2da8114542b7830047400e8f0805e3190d87046d37795eb4a67e77`。ビルド条件は `build52.sh` の `ARCH=arm64`、`CROSS_COMPILE=aarch64-linux-gnu-`、`CONFIG_MTK_COMBO_CHIP=6990`、`CONFIG_MTK_COMBO_CHIP_CONSYS_6990=y`。対応するカーネルソース・設定・生成物・全ドライバーソースが必要。ABI差があれば対象機の基盤で再ビルドし、シンボル、DT、実機の段階試験をやり直す。

原本の照合先は同じNASの `../c49-owned-mask/signed.img` と `../modules47/`。後者のうち `conninfra.ko` を除く8本の内容がC52cに一致する。`c52-ready.tgz` にある `notes`、`Module.symvers`、`ko/conninfra.ko` も上記と照合済み。`caller-concurrency-review.txt` と `source-review.txt` のハッシュは `stages/base/review.sha256` に対応する。

**判定変更の範囲**　C52はCFG404の集約bit15を記録に残し、方向別bit12/13で停止する（判定マスク `0xb000 → 0x3000`）。保護解除の強制、ビット消去、新しい電源書込みはない。Cではbit15単独で中断していた経路が通った。他のタイムアウトや過去の異常再起動まで説明できたわけではない。

**照合表の更新順**　意味と出所を確認した変更だけを反映する。timer・service・controllerの確定 → radio側の3ハッシュと許可unit差分 → `profile.sha256` → `STATIC.sha256` → `stages/render-c52.sh` の `STATIC_SHA` → `FILES.sha256`。モジュールを変える場合は先にソースレビュー値と9本の一覧を更新する。P25・notes・過去起動の除外値は複数のスクリプトにある。比較を削除したり、未検証の現状を一括して正解値にしたりしない。

## 4. RAM試験から永続化まで

以下は他号機での推奨順序。Cの実験当時の時系列は自動起動記録を参照。

### 最初の1回を監視下で行う

1. **管理経路を先に確認。** Cでは `c-ready-once`、`c-autoconnect`、`c-tail-arm` がactive/exitedで成功し、`c-tail-ssh.socket` が稼働。LANありでは起動成功と再試行カウンター処理の完了、LANなしでは当該起動のno-carrier記録と `c-mobile-success` 成功を要求する。`c-mobile-success --check-path` はLTE疎通も行う。早期起動専用のガードをTailnet起動後の検査に流用しない。NTP同期と `/run/systemd/timesync/synchronized` も必要。
2. **純正資産を同じ個体から参照。** P26 SquashFSの読み取り専用下層 `/run/cmodem-trial/stock` で `etc/MNL_Config.xml`、`usr/bin/{mnld,mtk_agpsd,gnss}`、`usr/lib/{libgnsshal.so,libmnl_gnss.so.0}` を照合。6件のC基準値は `prechecks.sh` 末尾。RAM上のoverlay、専用のマウント・ネットワーク名前空間を使用する。純正バイナリを配布物に取り込まない。
3. **終了順を先に検証。** §6の順序が成立し、UART監視と復旧が可能な状態で実施する。Cの `commission.sh`、`apply52b.sh`、旧起動の試行印・結果、停止観測スクリプトをそのまま実行しない。
4. **モジュールは同じ起動で各段階1回。** 検証済みの対象機用テンプレートに `/proc/sys/kernel/random/boot_id` を改行込みでハッシュした値と実際のP44親を渡す。`/run/c52trial` にroot所有で展開し、マニフェスト・権限を確認。Cの順序は次の通り。前段の同一bootの成功記録がなければ止める。

```text
check → early → spmi → devres → regmap → pmif → status → parent →
regulator → clock → rails → late → conn → idle → gps → gpscheck → allow
```

5. **電源とデバイスを確認。** ロード順は `spmi`、`spmi-devres`、`regmap-spmi`、`mtk-v2`、`mt6361_gnss45`、`mt6361-regulator`、`mt6685-core`、`conninfra`、`gps_drv`。初回ON後のgen=1 OFF 11/11、ack=0、off-0、runtime suspendedを確認。GPS IRQはda0/1、nd0/1、mb0/1、dmaの7系統。使用ノードは `gpsdl0`、`gpsdl1`、`gps_emi`、`fw_log_gps`。モデムは `md1:4`、`ttyCMIPC9` の実体と未使用を確認する。
6. **純正処理をRAM内で開始。** `position/c49-position-supervisor.sh` と `c52-position-pilot.sh` の制御下でobserverとログ用FIFOを準備。mnld → 1秒待機 → mtk_agpsd → 同じ名前空間で `@mnldinf_basic` を最大55秒待機 → gnss（引数なし）。MIPC9のクロック応答・校正読出し、再ONのgen=2、stage=10、checked=7、gate_rc=0、valid=3、timed=f、wakeの正常解放、START_DONEを確認する。外部AGPS通信の要否は未確定。
7. §5で測位を実証し、§6で**測位中からの停止**を確認する。停止の再現性が取れるまでは自動起動を有効にしない。

### 合格後にP44へ配置する

次表はCの完成時の配置。新しい対象機では、準備した全変更を一組として退避・反映・読戻しできるようにする。既存ファイル、所有者・モード、リンク、従来の有効unit一覧、変更前に存在しなかったパスも控える。

| 配置先 | 用途 |
|---|---|
| `/usr/local/libexec/c-gnss52/` | root:root 0700。§1の同名ツリーを基にした対象機版。内部の実行属性を維持 |
| `/usr/local/libexec/cmodem-radio/c-radio-provenance.sh` | LTE側の対象機専用許可判定。root:root 0700。GNSS側の検査表と同時に更新 |
| `/var/lib/c-gnss52/` | root:root 0700。新規の状態領域。既存なら内容を先に調査 |
| `/etc/systemd/system/c-gnss52-start.{timer,service}` | root:root 0644の通常ファイル。ツリー内の原本と各々cmp。追加設定なし |
| `/etc/systemd/system/timers.target.wants/c-gnss52-start.timer` | 上記timerへのリンク。新規に有効化するのはこの1件だけ |

- LTEの既存有効unit集合と、それに当該timerだけを加えた集合を許可する。後者ではtimer・service・controllerのSHA、リンク先、FragmentPath、DropInPaths、NeedDaemonReloadを検査。初回版ではこの一覧の不一致でLTEが止まり、GNSSも開始できなかった。
- 対象機用のファイル検査と `systemd-analyze verify` に合格後、次の起動分だけ `systemctl --no-reload enable c-gnss52-start.timer`。現bootでは起動しない。`--now` は使わない。serviceは `RefuseManualStart=yes`、`Restart=no`。測位用 `c-gnss52-position.service` は実行時に作るため有効化不要。
- timerは `OnBootSec=320s`、`AccuracySec=1s`。controllerは5秒間隔で最大60回準備を確認し、終了順を設定してから17段階を実行する。通電前に永続ディレクトリ `/var/lib/c-gnss52/pending` を作り、起動健全性の2回合格後だけ通常経路で解除する。測位判定は別に行う。

## 5. 受入試験と症状別の切り分け

以下のコマンドは自動起動版C52c用。初回RAM試験では試験用のパス・unit名で同じ項目を検査する。最初の有効測位から続く観測を早めに採る。次の集計は位置を出力せず、衛星報告を伴う連続した3Dの行を少なくとも2件求める。これは記録窓内の履歴であり、現在のモードは別途確認する。

```bash
set -euo pipefail
cd /usr/local/libexec/c-gnss52
systemctl show c-gnss52-start.service c-gnss52-position.service \
  -p Id,ActiveState,SubState,Result,ExecMainStatus,NRestarts,ConditionResult
sha256sum --strict --quiet -c FILES.sha256
cmp /run/c-gnss/boot /proc/sys/kernel/random/boot_id
bash health.sh c-gnss52-position
test "$(timedatectl show -p NTPSynchronized --value)" = yes
perl verify-fix.pl
awk '
/^new_fix=[0-9]+ / {
  n++
  if ($2=="mode=3" && $3~/^sv_reported=[1-9][0-9]*$/ &&
      $5=="latlon=1" && $6=="altitude=1" && $7=="speed=1") {
    ok++
    split($4,r,"=")
    run=(r[2]+0>1 ? run+1 : 1)
    if (run>best) best=run
  } else run=0
}
END {
  printf "accepted=%d valid_3d_with_sv=%d longest_run=%d\n",n,ok,best
  exit !(best>=2)
}' /run/c-gnss/c52-position.out
```

| 検査 | 合格の根拠 |
|---|---|
| 自動開始 | 17段階完了、保留印なし、startがactive/exitedで成功、positionがactive/running、再試行なし。3プロセス、電源応答とIRQ進行を確認 |
| 3D | 同じ起動の `new_fix` でmode=3が連続し、衛星報告・位置・高度・速度が有効。NMEA_DONE、衛星報告数、起動成功だけでは合格にしない。報告数と測位使用数は別 |
| 現在の測位更新 | `verify-fix.pl` は11列キャッシュを検査。9標本・8増分、間隔750〜1250ms、同期時計との差5秒以内、IRQ増加。座標の形式と範囲、高度・速度の有効フラグを確認。これ単独では3Dを証明できない |
| 共存・保全 | LANとTailnet双方でSSH認証し、同一bootと到達経路を確認。実際のLTEデバイスを指定して少量の往復通信を測位前後に確認。Cの例は `ping -4 -I ccmni1 -c 2 -W 2 1.1.1.1`。既存AP等も検査。systemdの失敗、ext4エラー、異常再起動なし |

**目安**　C号機の完全消灯後はLTE完了265.713秒、Tailnet SSH待受271.464秒、timer発火320.855秒、測位サービス起動389.852秒、起動処理完了419.685秒。観測開始30秒超45秒以内に3D、起動569秒時点で受理139件すべて3D。測位時間の保証値ではない。LAN2とUARTあり。無配線時のC52cや衛星暦を消した状態は未検証。

| 症状 | 最初に確認する箇所 |
|---|---|
| LTEが開始しない | 起動初期のSSH介入、有効unitの差、timerとserviceの読込元・ハッシュ・追加設定。無線をその場で再試行しない |
| timerは発火したが起動しない | ConditionResult、既存pending、当該bootの `/run`、NTP、systemdの未完了job、LTE・Tailnetの成功判定 |
| 段階停止・HAL_TIMEOUT | `/run/c-gnss52-auto/stages.log` と `/run/c52trial/results/` で最終成功段と最初の失敗を特定。MIPC9の所有者、純正6ファイル、HALソケット、電源応答、UART異常も調べる |
| IRQは増えるが3Dが出ない | 時刻同期、衛星報告、視界、モデムの初期化・校正応答を確認。observerのUTC参照窓は15分。窓外は過去の3Dと現在のキャッシュ更新を区別し、最新の3Dが立証できなければ未確認とする |

## 6. 測位中の通常停止と復旧

- `/run/cmodem-trial` 以下のマウントについて、起動順でstock・ram → root、root/proc・root/sys/power・root/dev/block/by-name/md1img_a → c-ready-onceの5関係を確認。追加でroot → proc・sys・md1img_a、sys → powerの4関係を明示。毎bootの一時設定であり、再読込み後には実際にロードされたBefore/Afterを両方向から再検査する。停止順は逆になる。
- **最終版の停止観測は別の一時unit。** NAS `c52c-stop.tgz` SHA-256 `4ae17fd5d9385e30d17478bdf45754c2ad881b24affbae65ee105f67b76bd410`。中の `c52c-stop-observe.service` は `Before=c-gnss52-position.service` かつ `After=c-ready-once.service sys-kernel-debug.mount systemd-journald.service`。旧 `c52-auto-tools.tgz` 内の初回用unitは `c52-position.service` を参照する。最終版の自動起動用には使えない。
- 参照用のSHA-256は `c52c-stop-observe.service` が `8bac80af5affe82e419aaaafdc9fb294ea19f96965b726e079b00a5d2ea2af8e`、`observe-stop.sh` が `96bf9e3b3fb6d14502203fba70b334809e678b12e416da8204f8d9147ea00492`。
- 対象boot・P44親・保留印・結果ファイルを個別に照合する。原本の `observe-stop.sh` は特定の1回専用。対象機版は停止前にoneshotがactive/exitedでRemainAfterExitが有効、実際の順序が **測位サービス終了 → 観測用ExecStop → 純正環境解放** となることを検査する。Cでは停止試験前に再び保留印を置き、`second-halt.txt` を同期し、検証成功時のみ解除した。通常の自動起動に停止観測機能は常駐しない。
- 停止前に3本のGPSファイル記述子と電源onを確認。停止時は3本とも解放、**gen=2** のOFF 11/11、ack=0、off-0、runtime suspended、異常記録なしを確認する。初回のgen=1 OFFだけでは不足。Cの電源断はUARTの完全な `reboot: System halted` と20秒以上の静止後に実施した。停止未確認時は抜かない。
- 失敗時はカーネル・UART、試行印、当該段の結果を非公開で保全する。`pending` の手動消去、同一条件の再通電、個別のGNSS停止・再起動、ドライバー取外し、レジスタ操作は行わない。
- 次回以降の自動起動を抑止する場合のみ `systemctl --no-reload disable c-gnss52-start.timer`。現在の測位や起動済みのtimerは止まらない。復旧時は正常停止と対象機の復旧経路を確保し、対象機自身の退避からGNSS一式・radio・関連unit・有効化状態をまとめて戻す。新規配置分と従前からのファイルを区別し、ハッシュ・権限・起動後の管理とLTEを再確認する。

### 機体ごとの引継ぎ欄

試験のたびに次表を複製し、PASS / FAIL / BLOCKED / NOT_TESTED と実測値を入れる。共有記録に座標、識別子、認証情報、生ログ、純正ファイルは含めない。

| 機体・版・起動条件 | P25・ABI・DT・復旧 | 17段・gen=2・IRQ | 初3D秒・連続数・UTC差 | LTE往復・両SSH・既存機能 | 通常停止・障害・退避先 |
|---|---|---|---|---|---|
| 監視下RAM試験 | | | | | |
| 通常再起動 | | | | | |
| 完全消灯後の再投入 | | | | | |
| 無配線（必要時に別試験） | | | | | |

### B号機への適用で判明した差分

[B52の実機記録](https://github.com/Karin-Laboratory/Debian13-Terminal6/blob/main/docs/development/B-GNSS-B52-20261229.ja.md) も参照。

- 管理中継を再投入するとUSBシリアルの速度設定が戻り得る。起動時の115200をそのまま採用せず、Debian起動後は `stty -F /dev/ttyS0 speed` と中継側を照合する。Bでは移設直後に57600 8N1、その後の自動起動試験を経た通常再起動直前には115200を確認。受信側を確保し、必要時は本体から非機密の短い識別文字を出し、1回分の受信を照合する。UARTからコマンドは投入しない。eMMCの列挙順も変わったため、起動ごとにP44の親を調べ直す。
- timesyncdは稼働だけで判定しない。同期、DBusの応答、時刻源と `timedatectl timesync-status` の3量を照合する。Bではtimesync1のDBus定義2件が欠けていた。対象と同一版の検証済みファイルを復元し、名前解決の可否も確認する。Bのstratum 1で `Root distance: 0 (max: 5s)` を実測した。単位なしは厳密に0のみ許し、負の距離、負の遅延、不明単位、欠落と重複は拒否。参照を挟む2標本で絶対オフセットの最大値、根距離＋往復遅延の半分の最大値、採取幅の半分と11msを合算し、750msを超えたら打ち切る。
- Bではファイル照合28件にtimesyncd設定とDBus定義の3件を加えた。5個のRAM上のunit追加設定でマウントを含む9組の順序を検証。既知のAP生成失敗を残す場合は、起動前から同じ失敗だけが存在し、管理・LTE・使用中のWi-Fiが健全と確認できた機体に限る。CのTailnet検査をBの有線管理検査に機械的に置換して他機へ配らない。
- 初期観測器はUTC基準作成から900秒で新しい測位の採用を終了する。衛星の報告数、測位に使った衛星数、3D判定、キャッシュの連続更新を区別する。有効期限後にキャッシュが更新されていても、3Dの証明には同じ測位周期のモードと各フラグの照合が必要。
- 起動時にLTEが後から有効になる場合、timesyncdはネットワーク確立前の失敗で次の問合せが遅れることがある。Bの修正版はLTE経路と疎通を確認した後、未同期ならtimesyncdのみ1回再同期し、最初の時計補正が大きいときに備えて2回以上の有効な応答と誤差上限を確認する。再起動後の実証状況はB52記録を参照。
- 停止観測の旧版には、短期ログからONが押し出されると短絡評価で正常なOFFも数えない問題がある。古い記録が `journal=1:1:0 ring=0:0:1` だけなら、OFF単独と異常の両方があり得る。過去の結果を正常扱いしない。起動中のON記録、終了時のjournalとリングの時刻範囲、ON/OFF個別件数、重複・明示異常・読み取りエラーを分けて残す。今後の別個体では旧版をそのまま流用しない。
- `systemctl show` で対象タイマーとサービスの有効化、ConditionResult、ActiveState、SubState、Resultを照合する。条件未達による起動スキップでもResult=successと表示された例がある。停止順設定前はNeedDaemonReloadも確認する。

### B52の再起動試験で確認した判定方法

- 完全消灯を確認してから給電し、GNSSを保留した起動で、UARTのslot AとP44、前の起動との相違、GNSSドライバー・プロセス・試行記録がないこと、電源ドメインoff-0、累積通電0ms、接続デバイスなし、ext4正常、P39・LTE・管理経路・時刻を検査した。未バインド時のruntime_statusはBではunsupportedだった。通電試験後の停止時に要求するsuspendedとは条件が違う。
- 当該起動でタイマーの判定が済み、保留条件で実行がスキップされたことを確認してから、停止順序を検査する。systemdの設定再読込で個別条件の結果が0に戻った。再読込前に発火時刻と判定時刻を残し、同じ起動のPID 1のjournalでスキップ理由を照合した。前回の未確認記録は未確認のまま保管。B固有の再試験用スクリプトを別の起動や他機に転用しない。
- 自動起動の実証はその後の独立した通常再起動で行った。GNSSと時刻サービスに手動で介入せず、無線初期化を待った。タイマーはactive/running、調整用のサービスはactive/exited、測位サービスはactive/runningだった。発火後のtimerがelapsedに限定されるという前提は置かない。Bでの時刻照合には次のコマンドを使える。出力する値は起動からのマイクロ秒で、時刻補正の影響を受けない。

```sh
busctl get-property org.freedesktop.systemd1 /org/freedesktop/systemd1/unit/b_2dgnss52_2dstart_2etimer org.freedesktop.systemd1.Timer LastTriggerUSecMonotonic
systemctl show b-gnss52-start.service b-gnss52-position.service -p Id -p ConditionResult -p Result -p ActiveState -p SubState -p NRestarts -p ExecMainStartTimestampMonotonic
```

- `C52_STARTUP_HEALTHY_NO_FIX_ASSUMED` は起動処理の合格を示す。実測は別に、同じ起動の `new_fix` の連番、mode=3、衛星報告が正数、位置・高度・速度のフラグ、2つの連続数の増分を照合する。どちらかが1に戻るか、2D、衛星報告0、フラグ欠落があれば連続は切れる。記録番号の欠落や重複は不整合とする。独立の位置キャッシュ試験の前後に採用件数を取り、その区間の全件を検査すると、過去の3D履歴と現在の時刻更新を混同せずに済む。

- 当初のC52cとB52の時刻修正版は、起動時に読んだUTC基準の作成から900秒までしか `new_fix` を採用しない。期限は衛星受信の停止を意味しない。受信環境が悪いときは特に、15秒ごとの衛星報告、時刻同期中に別途検査した位置キャッシュの新鮮さ、3Dと判定できる記録を区別する。期限切れ後のファイル更新では実行中の観測処理の基準は更新されない。起動中のFIFOやログソケットに読取プログラムを追加しない。

### 長時間に及ぶ受信試験

- B号機の長時間記録版では、初回UTC基準と時刻同期の設定は維持し、同じ起動の新しい時刻交換が確認できたときだけUTCの検証期間を更新する。起動後の `/run/c-gnss/utc-live` には起動識別子と時刻が含まれるのでそのまま共有しない。約15秒ごとの確認で時刻条件が崩れたら採用を保留し、45秒超の発行途絶や900秒超の時刻交換間隔をまたぐ連続測位は数えない。時刻条件の未成立と測位モードの未成立を分けて記録する。
- `c52-position.out` の測位集計は先頭256行まで。以降の検査には `observer-fixes.0` と `observer-fixes.1` を使う。上限は各2048行。置換中は再読し、連番と時刻判定を検査する。記録が切り替わる際に、2ファイルの行数が同じなら各ファイル最初の経過秒も比較する。単に末尾の一行を読む方法では順序が逆転する。
- 実機検査では、旧版・新版とも起動後のサービス状況、タイマー発火時刻、試行記録、LTEの往復、IRQを照合する。長時間記録版は独立した9標本のキャッシュ更新中に、UTC合格、3D、正の衛星報告、位置・高度・速度有効の連続した記録が8〜9回増えることを確認する。同じ時間帯の照合であり、公開用の集計だけから個々の座標や精度を復元することはできない。詳細は[B号機の実測記録](https://github.com/Karin-Laboratory/Debian13-Terminal6/blob/main/docs/development/B-GNSS-B52-20261229.ja.md)を参照。

### C号機での長時間記録版の再現条件

- [C53の変更点と実測](C-GNSS-C53-LONG-20261229.ja.md)を参照。C52cの初回UTC基準だけでは長時間の連続記録を検証できない。長時間記録版では機体固有の実行ファイル検査、純正領域、管理・電源条件を保持し、時刻検査と観測器を一組で更新する。変更前の版は復元できる形で残す。
- その機体で `timedatectl timesync-status` の最大間隔を確認する。Cでは2,048秒を512秒にした。時刻源は維持。同期印と受信数がそろって進み、初回基準を作ってから900秒を過ぎてもUTC判定と連続数が進むことを確認する。同期が保留された区間を連続数に含めない。
- 15分超の連続3Dを判定する場合、最初の有効な3D以後だけを数える。全条件がそろった連続15秒区間を64以上確認し、再読で進行を確認する。Cの通常再起動では自動起動と回線復帰に成功したが30分間測位できず、完全消灯後の再投入で連続3Dの下限990秒を実測した。C号機は設置場所を変更し、B号機は変更していない。C号機の移動時点は未確認のため、電源操作だけの効果は判定できない。再比較では設置場所と向きをそろえ、変更があればその時点を記録する。衛星報告、位置キャッシュの更新、採用した3Dの連続性を分けて判定する。
