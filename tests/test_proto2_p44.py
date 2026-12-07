#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Device-free source and negative acceptance gates for proto2 P44."""
import importlib.util
import io
import pathlib
import hashlib
import struct
import tarfile
import tempfile
import unittest
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]

def read(path):
    return (ROOT / path).read_text(encoding="utf-8")

def packager():
    spec = importlib.util.spec_from_file_location("proto2_pkg", ROOT / "scripts/package-proto2-p44.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

class Proto2SourceTests(unittest.TestCase):
    def test_wifi_own_calibration_precedes_load(self):
        script = read("scripts/proto2-wifi-start.sh")
        for token in ("part rootfs_a", "part rootfs_b", "PARTNAME=$wanted",
                      "MT7990_EEPROM.bin", "OWN_EEPROM_ID", "RUN_NOT_TMPFS",
                      "DRIVER_ALREADY_LOADED_WITHOUT_PHY", "sha256sum -c SHA256SUMS",
                      'mount --bind "$stage" "$target"'):
            self.assertIn(token, script)
        self.assertLess(script.index("mount --bind"), script.index('insmod "$mods/mt7996e.ko"'))
        self.assertNotIn("rmmod ", script)
        self.assertNotIn("iw reg set", script)

    def test_wifi_p26_ext4_is_not_a_fatal_prerequisite(self):
        script = read("scripts/proto2-wifi-start.sh")
        self.assertIn("ROOTFS_A_NOT_SQUASHFS_SKIPPED", script)
        self.assertIn("FIRMWARE_SOURCE_THIS_UNIT_STOCK_B", script)
        self.assertIn("FIRMWARE_SOURCE_OWNER_PRIVATE", script)
        self.assertIn("PRIVATE_FIRMWARE_SHA", script)
        self.assertIn("FIRMWARE_SOURCE_NOT_FOUND_NO_P26_FORMAT_ASSUMPTION", script)
        self.assertIn("blkid -p -o value -s TYPE", script)
        self.assertNotIn("ROOTFS_A_RO_MOUNT", script)
        self.assertLess(script.index('mount -t squashfs -o ro "$(part rootfs_b)"'),
                        script.index('if [ "$(blkid'))
        self.assertIn('umount "$stock"', script)

    def test_wifi_pinned_firmware_source_keeps_unit_eeprom(self):
        script = read("scripts/proto2-wifi-start.sh")
        builder = read("scripts/build-proto2-p44-rootfs.sh")
        packager_source = read("scripts/package-proto2-p44.py")
        self.assertIn("7438c82a12576f158391fe6e213569aad9a6ebd2", script)
        self.assertIn("FIRMWARE_SOURCE_PINNED_LINUX_FIRMWARE", script)
        self.assertIn("FIRMWARE-SHA256SUMS", builder)
        self.assertIn("LICENCE.mediatek", builder)
        self.assertIn("calibration=not included", builder)
        self.assertIn("ExecStartPost=/usr/sbin/iw reg set JP", builder)
        self.assertIn("firmware_shas", packager_source)
        self.assertIn("MediaTek firmware license hash mismatch", packager_source)
        self.assertIn("pinned MT7996 source/hash metadata mismatch", packager_source)
        self.assertLess(script.index('cp "$oem" "$stage/$name"'),
                        script.index('insmod "$mods/mt7996e.ko"'))

    def test_management_init_is_carrier_independent_and_idempotent(self):
        script = read("scripts/terminal6-management-start.sh")
        service = read("scripts/terminal6-management.service")
        for reg in ("3:0x20:0x31120009", "3:0x24:0x001000fa",
                    "7:0x70:0x0201c101", "7:0x3028:0x00008a01",
                    "7:0x3080:0x00000030", "7:0x3040:0x30000000"):
            self.assertIn(reg, script)
        self.assertIn("SGMII1_ALREADY_CONFIGURED_NO_REGISTER_WRITES", script)
        self.assertIn("Before=systemd-networkd.service", service)
        init = script.split("# Raise every management-capable DSA port.")[0]
        self.assertNotIn("/carrier", init)
        self.assertNotIn("sleep ", init)
        self.assertIn('ip link set lan2 up', script)
        self.assertIn('ip link set lan3 up', script)

    def test_slot_a_success_misc_patch_is_exact_and_idempotent(self):
        mod = self._slot_module()
        before = bytearray(b"\x5a" * mod.MISC_BYTES)
        before[mod.CTRL_OFFSET:mod.CTRL_OFFSET + 10] = bytes.fromhex("0f040000000e00010000")
        after, changed = mod.patch_misc(bytes(before))
        self.assertTrue(changed)
        self.assertEqual(after[mod.CTRL_OFFSET:mod.CTRL_OFFSET + 10],
                         bytes.fromhex("0f000100000e00010000"))
        self.assertEqual([i for i in range(len(before)) if before[i] != after[i]],
                         [mod.CTRL_OFFSET + 1, mod.CTRL_OFFSET + 2])
        again, changed = mod.patch_misc(after)
        self.assertFalse(changed)
        self.assertEqual(again, after)

    def test_slot_a_success_unknown_layout_fails_closed(self):
        mod = self._slot_module()
        data = bytearray(mod.MISC_BYTES)
        data[mod.CTRL_OFFSET:mod.CTRL_OFFSET + 10] = bytes.fromhex("0f040000000e00010000")
        for offset, value in ((mod.CTRL_OFFSET, 0x00),
                              (mod.CTRL_OFFSET + 5, 0x0f),
                              (mod.CTRL_OFFSET + 7, 0x00),
                              (mod.CTRL_OFFSET + 1, 0x00)):
            mutated = bytearray(data)
            mutated[offset] = value
            with self.assertRaises(RuntimeError):
                mod.patch_misc(bytes(mutated))
        with self.assertRaises(RuntimeError):
            mod.patch_misc(bytes(data[:4096]))

    @staticmethod
    def _slot_module():
        spec = importlib.util.spec_from_file_location(
            "proto2_slot_a_success", ROOT / "scripts/proto2-slot-a-success.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_slot_a_success_service_requires_owner_arming(self):
        rootfs = read("scripts/build-proto2-p44-rootfs.sh")
        validator = read("scripts/proto2-slot-a-success.py")
        self.assertIn("terminal6-slot-a-success.service", rootfs)
        self.assertIn("ConditionPathExists=/etc/terminal6/authorize-slot-a-success", rootfs)
        self.assertIn("ALLOW_CUNIT_PROTO2_SLOT_A_SUCCESS_V1", validator)
        self.assertIn("CURRENT_BOOT_EEPROM_ACK_MISSING", validator)
        self.assertIn("CURRENT_BOOT_OTP_ACK_MISSING", validator)
        self.assertIn("UNEXPECTED_BOOT_A_SHA", validator)
        self.assertIn("SLOT_A_SUCCESS_READY_DRY_RUN_ONLY", validator)
        self.assertNotIn("enable terminal6-slot-a-success.service", rootfs)

    def test_private_modules_exactly_pinned(self):
        script = read("scripts/prepare-proto2-wifi-modules.sh")
        module = packager()
        self.assertEqual(len(module.MODULE_SHAS), 3)
        for sha in module.MODULE_SHAS.values():
            self.assertIn(sha, script)
        self.assertIn("--json isPrivate", script)
        private = read("scripts/fetch-proto2-private-baseline.sh")
        self.assertIn("442014649e3e384535919fad40e19d2993464f20f1059c77fa4741c017a66abb", private)
        self.assertIn("74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e", private)
        self.assertNotIn("MT7990_EEPROM.bin", script)
        self.assertIn("net/wireless/cfg80211.ko", script)
        self.assertIn("net/mac80211/mac80211.ko", script)
        self.assertIn("depmod -b", script)
        package_source = read("scripts/package-proto2-p44.py")
        self.assertIn("base_required", package_source)
        self.assertIn("missing ABI-matched cfg80211/mac80211", package_source)

    def test_modules_archive_preserves_merged_usr_lib_symlink(self):
        module = packager()
        original = module.MODULE_SHAS.copy()
        fixture_payloads = {
            "mt76.ko": b"fixture mt76",
            "mt76-connac-lib.ko": b"fixture connac",
            "mt7996e.ko": b"fixture mt7996e",
        }
        module.MODULE_SHAS = {name: hashlib.sha256(data).hexdigest()
                              for name, data in fixture_payloads.items()}
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                archive = root / "modules.tar"
                entries = {
                    f"lib/modules/{module.KERNEL}/kernel/net/wireless/cfg80211.ko": b"cfg80211",
                    f"lib/modules/{module.KERNEL}/kernel/net/mac80211/mac80211.ko": b"mac80211",
                    **{f"lib/modules/{module.KERNEL}/updates/terminal6-mt76/{name}": data
                       for name, data in fixture_payloads.items()},
                    f"lib/modules/{module.KERNEL}/modules.dep": b"",
                    f"lib/modules/{module.KERNEL}/updates/terminal6-mt76/SHA256SUMS":
                        "".join(f"{module.MODULE_SHAS[n]}  {n}\n" for n in fixture_payloads).encode(),
                }
                stage = root / "stage"
                for name, data in entries.items():
                    path = stage / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                subprocess.run(["tar", "--transform=s,^lib,usr/lib,",
                                "-cf", str(archive), "-C", str(stage), "lib"],
                               check=True, capture_output=True, text=True)
                module.verify_modules_tar(archive)

                target = root / "rootfs"
                (target / "usr/lib").mkdir(parents=True)
                (target / "usr/lib/aarch64-linux-gnu").mkdir()
                loader = target / "usr/lib/aarch64-linux-gnu/ld-linux-aarch64.so.1"
                loader.write_bytes(b"ELF loader fixture")
                (target / "usr/lib/ld-linux-aarch64.so.1").symlink_to(
                    "aarch64-linux-gnu/ld-linux-aarch64.so.1")
                (target / "lib").symlink_to("usr/lib")
                subprocess.run(["tar", "-xf", str(archive), "-C", str(target)],
                               check=True, capture_output=True, text=True)
                self.assertTrue((target / "lib").is_symlink())
                self.assertTrue((target / "lib/ld-linux-aarch64.so.1").is_file())
                self.assertTrue((target / f"lib/modules/{module.KERNEL}/modules.dep").is_file())

                legacy = root / "legacy.tar"
                with tarfile.open(legacy, "w") as tar:
                    item = tarfile.TarInfo("lib")
                    item.type = tarfile.DIRTYPE
                    item.mode = 0o755
                    tar.addfile(item)
                    item = tarfile.TarInfo(f"lib/modules/{module.KERNEL}/modules.dep")
                    item.size = 0
                    tar.addfile(item, io.BytesIO(b""))
                with self.assertRaisesRegex(ValueError, "preserve merged-/usr"):
                    module.verify_modules_tar(legacy)
        finally:
            module.MODULE_SHAS = original

    def test_firstboot_owner_neutral(self):
        rootfs = read("scripts/build-proto2-p44-rootfs.sh")
        first = read("scripts/p44-firstboot.sh")
        for token in ("passwd -d root", "PermitEmptyPasswords no", "192.168.1.1:22",
                      "-F -E -B -j -k", "terminal6-proto2-wifi.service",
                      "blacklist mt7996e", "ssh.socket",
                      "ConditionPathExists=/var/lib/terminal6/firstboot-complete"):
            self.assertIn(token, rootfs)
        for token in ("verify-start", "firstboot-auth-verified", "firstboot-complete",
                      "systemctl stop terminal6-firstboot.service",
                      "systemctl start ssh.service"):
            self.assertIn(token, first)
        self.assertNotIn('install -m 0600 "$auth"', rootfs)
        self.assertNotIn("terminal6-public-management", rootfs)

    @staticmethod
    def _synthetic_arm64_init():
        binary = bytearray(192)
        binary[:6] = b"\x7fELF\x02\x01"
        struct.pack_into("<H", binary, 18, 183)
        struct.pack_into("<Q", binary, 32, 64)
        struct.pack_into("<H", binary, 54, 56)
        struct.pack_into("<H", binary, 56, 1)
        interpreter = b"/lib/ld-linux-aarch64.so.1\x00"
        struct.pack_into("<I", binary, 64, 3)
        struct.pack_into("<Q", binary, 72, 128)
        struct.pack_into("<Q", binary, 96, len(interpreter))
        binary[128:128 + len(interpreter)] = interpreter
        return bytes(binary)

    @staticmethod
    def _write_init_tar(path, include_loader=True, include_init=True):
        directory = ["usr", "usr/sbin", "usr/lib", "usr/lib/systemd"]
        links = {"sbin": "usr/sbin", "lib": "usr/lib"}
        if include_init:
            links["usr/sbin/init"] = "../lib/systemd/systemd"
        with tarfile.open(path, "w:gz") as archive:
            for name in directory:
                entry = tarfile.TarInfo("./" + name)
                entry.type = tarfile.DIRTYPE
                entry.mode = 0o755
                archive.addfile(entry)
            for name, target in links.items():
                entry = tarfile.TarInfo("./" + name)
                entry.type = tarfile.SYMTYPE
                entry.linkname = target
                archive.addfile(entry)
            content = Proto2SourceTests._synthetic_arm64_init()
            entry = tarfile.TarInfo("./usr/lib/systemd/systemd")
            entry.size = len(content)
            entry.mode = 0o755
            archive.addfile(entry, io.BytesIO(content))
            if include_loader:
                entry = tarfile.TarInfo("./usr/lib/ld-linux-aarch64.so.1")
                entry.mode = 0o755
                entry.size = 4
                archive.addfile(entry, io.BytesIO(b"ELF!"))

    def test_p44_init_archive_merged_usr_and_interpreter(self):
        module = packager()
        with tempfile.TemporaryDirectory() as temp:
            rootfs = pathlib.Path(temp) / "rootfs.tar.gz"
            self._write_init_tar(rootfs)
            state = module.verify_bootable_proto2_rootfs(rootfs)
            self.assertEqual(state["init_path"], "usr/lib/systemd/systemd")
            self.assertEqual(state["interpreter_path"], "usr/lib/ld-linux-aarch64.so.1")

    def test_p44_init_archive_rejects_missing_interpreter_and_init(self):
        module = packager()
        with tempfile.TemporaryDirectory() as temp:
            rootfs = pathlib.Path(temp) / "rootfs.tar.gz"
            self._write_init_tar(rootfs, include_loader=False)
            with self.assertRaisesRegex(ValueError, "P44_INIT_INTERPRETER_MISSING"):
                module.verify_bootable_proto2_rootfs(rootfs)
            self._write_init_tar(rootfs, include_init=False)
            with self.assertRaisesRegex(ValueError, "P44_INIT_MISSING"):
                module.verify_bootable_proto2_rootfs(rootfs)

    def test_native_builder_checks_real_init_chroot_execution(self):
        rootfs = read("scripts/build-proto2-p44-rootfs.sh")
        self.assertIn('chroot "$out" /usr/lib/systemd/systemd --version', rootfs)
        self.assertIn("P44_INIT_NATIVE_ARM64_CHROOT_EXEC_PASS", rootfs)

    def test_wrong_p25_rejected_without_zip(self):
        module = packager()
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            p25 = root / "P25.img"
            with p25.open("wb") as f:
                f.truncate(33554432)
            rootfs = root / "rootfs.tar.gz"
            rootfs.write_bytes(b"fixture")
            mods = root / "modules.tar"
            with tarfile.open(mods, "w"):
                pass
            release = root / "kernel.release"
            release.write_text("6.18.63-debian-t6-proto2\n")
            with self.assertRaisesRegex(ValueError, "SIGNED P25 hash"):
                module.package(rootfs, mods, p25, release, root / "P44.zip", "a" * 40)
            self.assertFalse((root / "P44.zip").exists())

    def test_legacy_lib_modules_tar_rejected(self):
        module = packager()
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / "modules.tar"
            with tarfile.open(path, "w") as file:
                blob = b"untrusted"
                entry = tarfile.TarInfo("lib/modules/6.18.63-debian-t6-proto2/updates/terminal6-mt76/evil.ko")
                entry.size = len(blob)
                file.addfile(entry, io.BytesIO(blob))
            with self.assertRaisesRegex(ValueError, "preserve merged-/usr"):
                module.verify_modules_tar(path)

if __name__ == "__main__":
    unittest.main()
