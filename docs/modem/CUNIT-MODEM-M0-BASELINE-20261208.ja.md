# C-unit Debian modem baseline — M0/M1 (2026-12-08)

This is a read-only baseline for the modem bring-up line. It records the live Linux 6.18.63 Debian state separately from the historical Linux 6.18.44/OpenWrt LTE success. It contains no SIM identifiers, APN credentials, modem firmware, NV/calibration data, or device key material.

## Scope and evidence

- Target: C-unit, Debian 13 arm64, kernel `6.18.63-debian-t6-proto2`, current root on P44, boot slot A (observed in the live kernel command line).
- Commands used were read-only inventory: kernel config, `uname`, `/proc/cmdline`, `lsmod`, `ip -br link/addr`, device/sysfs inventory, `dmesg`, and filtered `journalctl`.
- No modem start/stop/reset, AT or MIPC request, SIM operation, APN change, route change, service change, firmware/NV write, reboot, or radio transmission was performed.
- Do not treat LK loading the modem image as proof that Linux CCCI reached READY.

## Current Linux inventory

| Layer | Observation | Interpretation |
|---|---|---|
| CCCI/ECCCI | `CONFIG_MTK_CCCI_DEVICES=y`, `CONFIG_MTK_ECCCI_DRIVER=y`, `CONFIG_MTK_ECCCI_CCIF=y` | Control-plane driver support is built in. |
| Data plane | `CONFIG_MTK_ECCCI_DATA_PLANE_TYPE=3`, `CONFIG_MTK_NET_CCMNI=y`; CLDMA is unset | The configured path is MediaTek ECCCI/CCIF + DPMAIF/CCMNI, not evidence of USB QMI/MBIM. |
| Platform binding | `driver_modem`, `ccci_hif_ccif`, and `ccci_hif_dpmaif` have bound devices; DPMAIF probe returned success | Driver probe/bind is not modem boot or data-session success. |
| LK handoff | `/sys/kernel/ccci/lk_md` reports LK load enabled/success | This is the pre-Linux handoff result only. |
| Linux modem state | `/sys/kernel/ccci/boot` reports `md1:0` | Linux CCCI is not in the recorded READY state. |
| MEDMCU | Boot log reports MEDMCU probe and SCP-A ready | MEDMCU readiness is separate from modem READY. |
| Interfaces | `ccmni0..ccmni20` exist and are DOWN; ccmni0 counters read zero | Kernel netdev creation is not a packet data session. |
| User space | No modem/RIL/MIPC systemd unit or userspace daemon was found in the filtered service/process inventory | The historical userspace control/runtime is not present as an active Debian service. |
| Firmware | The bounded search of common firmware/vendor locations found no modem-named firmware candidate | This does not prove firmware is absent from all storage; LK reports a successful load. |
| Boot log detail | CCCI/DPMAIF/CCIF setup and port table are logged. The modem control driver logs a missing `scp-sys-md1-main` lookup and dummy MTCMOS path; CCCI state remains `md1:0`. | The lookup warning is recorded as a lead, not established as the cause of the non-READY state. |

The live DT contains modem, CCIF, DPMAIF, MEDMCU and reserved-memory nodes. A reserved-memory node and a bound driver establish wiring/configuration presence, not correct DMA ownership, handshake, or working RF.

## Historical LTE success: what is and is not reusable

The sanitized Stage10 evidence at `openwrt-terminal-6/docs/evidence/lte-stage10.json` records Linux 6.18.44 with OpenWrt userspace and LTE IPv4 bidirectional traffic, ICMP replies, DNS resolution, certificate-validated HTTPS 200, and nonzero receive traffic. Stage 9B required manual DMA restoration; Stage10's successful replay did not. The recorded scope is a successful follow-up replay, not unattended cold boot. IPv6 and NR were explicitly unverified.

The Stage10 source delta in `openwrt-terminal-6/patches/mt6990/0001-preserve-initial-med-dma.patch` preserves the boot's already-configured MED DMA registers across the initial Ethernet FE reset. It is tied to the research kernel baseline and precise MMIO assumptions. It is not a generic Linux patch and is not yet proof that the current Debian kernel has the same reset ordering or register state. The Debian 6.18.63 Ethernet initialization was changed independently for SGMII management; whether its FE reset interacts with modem DMA must be established from the exact running source/build provenance before any port.

The private historical Stage10 package manifest describes CCCI/FSD/RPC/MIPC and netagent components, their musl runtime dependencies, and separate firmware/NV inputs. These are not all available as a clean, rights-cleared Debian source implementation. Prior possession or execution does not grant redistribution rights. This report therefore does not copy or package those binaries or individual provisioning data.

## Control API assessment

- ModemManager, oFono, NetworkManager, libqmi and libmbim cannot be selected merely because they are common on Debian: the observed hardware interface is the integrated MediaTek CCCI/CCIF/DPMAIF path.
- The prior vendor stack indicates an MIPC/RIL userspace control path, but no live C-unit Debian request ABI, daemon, or protocol contract has been demonstrated here.
- The kernel's presence of CCCI nodes, CCMNI devices, or tty-channel entries is not permission to issue guessed ioctls, write sysfs controls, or send AT/MIPC commands.
- A Debian-native implementation should prefer a documented, rights-cleared control API. If the only viable API is vendor MIPC/RIL, first establish licensing/use rights and a read-only status contract; then isolate it behind a small service/CLI. Do not introduce an Android compatibility layer by default.

## Phase gates

| Gate | Status | Evidence / next requirement |
|---|---|---|
| M0 — current kernel/config/DTS/devices/state inventory | PARTIAL | Config, bound drivers, state and interface inventory obtained. Full exact source/build provenance, reserved-memory/DMA crosswalk and control-node mapping remain to be matched. |
| M1 — Stage9B/10 success asset recovery | PARTIAL | Public sanitized evidence and Stage10 DMA delta reviewed. The full reproducible kernel/userspace/firmware/provisioning set and distribution rights are not available from the public repo. |
| M2 — control stack selection | BLOCKED | No demonstrated Debian-compatible modem control endpoint or cleared userspace transport yet. |
| M3 — modem/SIM/network registration | NOT_TESTED | Linux state `md1:0`; no control request or SIM operation performed. |
| M4 — LTE IPv4 data | NOT_TESTED | No session, address, route, DNS or packet test on C Debian. Historical Stage10 success is not current Debian proof. |
| M5 — IPv6 / NR NSA / NR SA | NOT_TESTED | Independent gates after LTE IPv4. |
| M6 — systemd service/autoreconnect | NOT_TESTED | Do not enable automatic data connection before bounded, manually verified connect/disconnect behavior. |
| M7 — router mode | NOT_TESTED | Separate project; no forwarding, NAT, DHCP/RA or AP enablement in this phase. |

## Next safe work

1. In the modem branch, pin and compare the exact Debian kernel source, config, DTB and module build provenance against Stage10's recorded source identities. Use source and build manifests, not module-name similarity.
2. Map live DT reserved-memory and CCCI/DPMAIF/CCIF resources to that exact source, recording addresses only in an access-controlled engineering record if they are device-sensitive.
3. Inventory the Debian rootfs packages and candidate control software without installing or starting anything. Confirm licensing for any vendor-derived component before reuse or redistribution.
4. Determine an authorized SIM is physically present and identify its permitted APN/contract outside public logs. Start testing only under the user's SIM/contract authorization and record any possible data charges.
5. Before any modem start or session test, prepare an interface-scoped routing plan/table and verify that Ethernet/WR management remains the preferred default route. Capture before/after routes and interface counters; do not allow cellular DHCP/RA or default route to leak into the isolated experiment LAN.
6. Begin live control testing with a bounded state/status query only after the exact interface and API are documented. Treat MD READY, SIM READY, network registration, PDN, address assignment and end-to-end traffic as distinct gates.

## Conclusion

M0 found that the 6.18.63 kernel includes and binds the integrated modem transport drivers, while Linux CCCI remains at `md1:0`, all CCMNI interfaces are down, and no modem userspace service is active. The immediate gap is therefore beyond basic kernel symbol/config availability. It is not yet justified to call the modem booted or to select a generic QMI/MBIM client. Historical Stage10 LTE IPv4 is strong guidance, but current Debian LTE remains NOT_TESTED.


## OSS fit assessment

| Candidate | Fit to observed C-unit interface | Decision |
|---|---|---|
| ModemManager | Its documented device discovery is based on recognized control ports and protocol-specific plugins. No QMI/MBIM control device or compatible CCCI plugin has been demonstrated on this Debian boot. | Do not assume it can manage this integrated CCCI modem. Re-evaluate only if an actual supported AT/control port and plugin match are established. [Port and device detection](https://modemmanager.org/docs/modemmanager/port-and-device-detection/), [WWAN device types](https://modemmanager.org/docs/modemmanager/wwan-device-types/). |
| libqmi/libmbim | No QMI/MBIM endpoint is known; the kernel config and DT show the MediaTek CCCI/CCIF/DPMAIF family. | Not applicable on current evidence. |
| oFono | No CCCI/MIPC driver or compatible modem backend has been identified in the current Debian image. | Not selected pending evidence of a supported backend. |
| NetworkManager/systemd-networkd | These can configure an interface after a data session provides IP, route and DNS parameters; they do not perform this modem's CCCI startup/registration by themselves. | Consider networkd or a narrowly scoped routing manager only after PDN control is established. |
| atinout / raw AT | Requires a known, usable AT serial endpoint and safe command contract. The current inventory did not map a verified AT endpoint. | Do not send AT to guessed CCCI/tty nodes. |
| Historical MediaTek/Quectel MIPC/RIL | Prior vendor stack evidence exists, but no compatible Debian service/API or redistribution clearance is established. | Candidate for private rights review and ABI inventory; do not copy it into the public branch yet. |
