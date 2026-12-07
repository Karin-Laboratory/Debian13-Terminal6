#!/bin/sh
# SPDX-License-Identifier: MIT
# P44 management datapath initializer for the current 6.18.63 C-unit ABI.
# It deliberately does not wait for any external LAN carrier.
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
umask 077
here=/run/terminal6
bb=$here/busybox
probe=/sys/module/test24_path_probe/parameters
log() { logger -t terminal6-management -- "$*" 2>/dev/null || :; echo "$*"; }
fail() { log "FAIL=$1"; exit 1; }
[ "$(id -u)" = 0 ] || fail NOT_ROOT
[ -x "$bb" ] && [ -f "$here/MODULE-SHA256SUMS" ] || fail INITRAMFS_MODULE_BUNDLE_MISSING
(cd "$here" && "$bb" sha256sum -c MODULE-SHA256SUMS) >/dev/null || fail INITRAMFS_MODULE_SHA

loaded=0
for name in test23_netsys_fixedlink test23_mdio_switch test24_path_probe; do
  [ ! -d "/sys/module/$name" ] || loaded=$((loaded+1))
done
case "$loaded" in
  0)
    for name in eth1 lan2 lan3; do
      [ ! -e "/sys/class/net/$name" ] || fail "UNEXPECTED_NETDEV_$name"
    done
    "$bb" insmod "$here/test23_netsys_fixedlink.ko" mac_id=1 || fail NETSYS_LOAD
    "$bb" insmod "$here/test23_mdio_switch.ko" mac_id=1 cpu_port=5 || fail DSA_LOAD
    "$bb" insmod "$here/test24_path_probe.ko" writes=N || fail SGMII_PROBE_LOAD
    ;;
  3) ;;
  *) fail PARTIAL_INIT_MODULE_SET ;;
esac
for name in eth1 lan2 lan3; do
  [ -e "/sys/class/net/$name" ] || fail "NETDEV_MISSING_$name"
done
[ -r "$probe/writes" ] && [ -r "$probe/value" ] || fail SGMII_READBACK_UNAVAILABLE
case "$(cat "$probe/writes")" in N|0) ;; *) fail SGMII_WRITE_GATE_NOT_CLOSED ;; esac

read_reg() {
  printf '%s\n' "$1" > "$probe/space"
  printf '%s\n' "$2" > "$probe/reg"
  value=$(cat "$probe/value")
  printf '%s' "$value" | tr 'ABCDEF' 'abcdef'
}
all_match=1
for item in \
  3:0x20:0x31120009 \
  3:0x24:0x001000fa \
  7:0x70:0x0201c101 \
  7:0x3028:0x00008a01 \
  7:0x3080:0x00000030 \
  7:0x3040:0x30000000; do
  old_ifs=$IFS; IFS=:; read -r space reg expected <<EOF_ITEM
$item
EOF_ITEM
  IFS=$old_ifs
  actual=$(read_reg "$space" "$reg")
  [ "$actual" = "$expected" ] || all_match=0
done

if [ "$all_match" -eq 0 ]; then
  # The driver only writes the SGMII1 init sequence when the readback differs.
  # The trap closes the module's write gate even if the one-shot init fails.
  gate_closed=0
  close_gate() {
    [ "$gate_closed" -eq 1 ] && return 0
    printf 'N\n' > "$probe/writes" || :
    gate_closed=1
  }
  trap 'close_gate' EXIT HUP INT TERM
  printf 'Y\n' > "$probe/writes" || fail SGMII_WRITE_GATE_OPEN
  printf '1\n' > "$probe/phy_init" || fail SGMII_INIT_FAILED
  close_gate
  trap - EXIT HUP INT TERM
  for item in \
    3:0x20:0x31120009 \
    3:0x24:0x001000fa \
    7:0x70:0x0201c101 \
    7:0x3028:0x00008a01 \
    7:0x3080:0x00000030 \
    7:0x3040:0x30000000; do
    old_ifs=$IFS; IFS=:; read -r space reg expected <<EOF_ITEM
$item
EOF_ITEM
    IFS=$old_ifs
    actual=$(read_reg "$space" "$reg")
    [ "$actual" = "$expected" ] || fail "SGMII_READBACK_MISMATCH_$space-$reg"
  done
  log SGMII1_INIT_APPLIED
else
  log SGMII1_ALREADY_CONFIGURED_NO_REGISTER_WRITES
fi
case "$(cat "$probe/writes")" in N|0) ;; *) fail SGMII_WRITE_GATE_LEFT_OPEN ;; esac

# Raise every management-capable DSA port. Carrier may be absent now and
# arrive later; carrier is not a prerequisite for NETSYS/SGMII initialization.
"$bb" ip link set eth1 up || fail CPU_PORT_UP
"$bb" ip link set lan2 up || fail LAN2_UP
"$bb" ip link set lan3 up || fail LAN3_UP
lan2_carrier=$(cat /sys/class/net/lan2/carrier 2>/dev/null || echo unknown)
lan3_carrier=$(cat /sys/class/net/lan3/carrier 2>/dev/null || echo unknown)
log "DEBIAN13_T6_MANAGEMENT_HARDWARE_READY lan2_carrier=$lan2_carrier lan3_carrier=$lan3_carrier"
