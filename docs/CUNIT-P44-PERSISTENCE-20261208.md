# C-unit P44 persistence source changes (2026-12-08)

This change extends the portable Debian 13 P44 source for the 6.18.63 proto2 kernel. It does not alter P25, kernel trust keys, regdb signing, or boot slot state.

## Management initialization

`scripts/terminal6-management-start.sh` initializes the SGMII1 path before any carrier-dependent work. It verifies the existing module bundle, loads only the pinned current-kernel modules when none are loaded, rejects partial module sets, and reads six known SGMII registers through `test24_path_probe`. Matching values skip initialization. A mismatch allows the driver's one-shot initialization only while its explicit write gate is open; a trap closes the gate and all values are read back. It raises eth1, lan2 and lan3 without waiting for carrier, leaving link detection and hotplug to systemd-networkd. This covers lan2-only, lan3-only, both disconnected and cable insertion by design; physical testing of all four cases is still required.

The service is ordered before systemd-networkd and SSH. It is a oneshot and does not change bridge or firewall policy. There is no retry loop that would rewrite registers repeatedly.

## Wi-Fi firmware

The P44 rootfs builder now fetches the four operational files from pinned linux-firmware commit `7438c82a12576f158391fe6e213569aad9a6ebd2` and checks every expected SHA-256 plus the MediaTek license SHA-256. It adds `SOURCE.txt`, `FIRMWARE-SHA256SUMS`, and `LICENSES/LICENCE.mediatek`. No EEPROM/calibration file is packaged. The Wi-Fi startup script validates this set first, then stages it with EEPROM read from that device's stock P39 into `/run`; existing P26 and separately provisioned firmware paths remain as compatibility fallback. A checksum mismatch fails closed. `package-proto2-p44.py` inspects the resulting rootfs archive, rejects EEPROM entries, verifies all four blob digests, metadata, license, and required service scripts.

The Wi-Fi oneshot applies `iw reg set JP` after the trusted firmware/PHY startup, so a restart or next boot reapplies Japan's regulatory domain. The builder adds hostapd but disables its unit. It installs example AP network/hostapd configs under `/usr/share/terminal6/wifi`, not active systemd paths. No AP or RF transmission is enabled by this change.

## Validation and deployment boundary

The source test suite covers the carrier-independent ordering contract, idempotent register gate, firmware commit and hashes, per-unit calibration ordering, and rootfs package validation. The actual C-unit current-boot management candidate was separately run from `/run`: matching registers were detected, no writes occurred, and the gate remained `N` with lan2 down and lan3 up. It was not installed persistently. The full `lan2-only`, no-cable and hotplug hardware cases remain untested.

The current P44 firmware files on C were independently read and already matched all four fixed upstream hashes. `terminal6-proto2-wifi.service` still fails at runtime because the persistent source metadata is absent. Japan regulatory configuration remains blocked by invalid/mismatched signed regulatory data; AP/client association, address lease, and RF communication must not be claimed or enabled based on PHY capability alone.

The build-source change does not automatically authorize applying normal files to the currently running P44, booting again, or setting slot A success. The owner-facing diff, exact runtime deployment bundle and rollback material are maintained in the separate WR9500N work record.
