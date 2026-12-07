#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Strict proto2 P44 candidate pairing, no signed P25 image in ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
import posixpath
import re
import struct
import zipfile
import tarfile


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


P25_SIGNED_SHA = "74c1c98b31cdba54f71d16f1983fbeff347bb334c5ae7d7f1353cd57f734936e"
KERNEL = "6.18.63-debian-t6-proto2"
MODULE_SHAS = {
    "mt76.ko": "26ffb6bd648a8fa91b424bbcf890710f8695d679d45b372e2e7ba05b68449c2f",
    "mt76-connac-lib.ko": "9f2df583cc73c738f7a186f1ef16faffcb6919bdf915f4ec9cf09a3df1fa05a6",
    "mt7996e.ko": "c87f66f6573d5a4c3d1e829009fc42baf3223f1b0b958c4fc8a549b135e0fecd",
}

def verify_modules_tar(path: Path):
    # Debian's merged-/usr layout requires module archives under usr/lib.
    # A top-level lib/ entry overwrites the rootfs's /lib -> usr/lib symlink
    # when the runbook extracts modules.tar after rootfs.tar.gz.
    prefix = f"usr/lib/modules/{KERNEL}/updates/terminal6-mt76/"
    base = f"usr/lib/modules/{KERNEL}/kernel/"
    meta = f"usr/lib/modules/{KERNEL}/modules."
    base_required = {base + "net/wireless/cfg80211.ko",
                     base + "net/mac80211/mac80211.ko"}
    base_found = set()
    seen = set()
    manifest = False
    with tarfile.open(path, "r:") as tar:
        for entry in tar:
            name = entry.name.removeprefix("./")
            if name.startswith("/") or ".." in name.split("/"):
                raise ValueError("unsafe modules tar path")
            if name == "lib" or name.startswith("lib/"):
                raise ValueError("modules tar must preserve merged-/usr /lib symlink: " + name)
            if entry.isdir():
                continue
            if not entry.isfile():
                raise ValueError("non-regular modules tar entry: " + name)
            if name.startswith(base):
                if not name.endswith(".ko"):
                    raise ValueError("non-module in kernel base tree: " + name)
                if name in base_required:
                    base_found.add(name)
                continue
            if name.startswith(meta):
                continue
            if not name.startswith(prefix):
                raise ValueError("unexpected modules tar entry: " + name)
            filename = name[len(prefix):]
            if filename == "SHA256SUMS":
                if manifest:
                    raise ValueError("duplicate module manifest")
                stream = tar.extractfile(entry)
                if stream is None:
                    raise ValueError("unreadable module manifest")
                expected = {sha + "  " + fname for fname, sha in MODULE_SHAS.items()}
                lines = stream.read().decode("ascii").splitlines()
                if len(lines) != 3 or set(lines) != expected:
                    raise ValueError("module manifest mismatch")
                manifest = True
                continue
            if filename not in MODULE_SHAS or filename in seen:
                raise ValueError("unapproved module or duplicate: " + filename)
            stream = tar.extractfile(entry)
            if stream is None:
                raise ValueError("empty module stream")
            if hashlib.sha256(stream.read()).hexdigest() != MODULE_SHAS[filename]:
                raise ValueError("module SHA mismatch: " + filename)
            seen.add(filename)
    if seen != set(MODULE_SHAS) or not manifest:
        raise ValueError("incomplete pinned 3-module set")
    if base_found != base_required:
        raise ValueError("missing ABI-matched cfg80211/mac80211 for fresh P44")



def _rootfs_resolve(entries, path):
    """Resolve symlinks within the rootfs, including intermediate /sbin and /lib."""
    original = path.lstrip("/")
    pending = original.split("/")
    prefix = []
    for _ in range(64):
        if not pending:
            name = "/".join(prefix)
            member = entries.get(name)
            return name, member
        component = pending.pop(0)
        if component in ("", "."):
            continue
        if component == "..":
            if prefix:
                prefix.pop()
            continue
        name = "/".join(prefix + [component])
        member = entries.get(name)
        if member is None:
            return name, None
        if member.issym() or member.islnk():
            link = member.linkname
            if member.islnk():
                destination = link
            elif link.startswith("/"):
                destination = link
            else:
                destination = posixpath.join(posixpath.dirname(name), link)
            destination = posixpath.normpath("/" + destination.lstrip("/")).lstrip("/")
            prefix = []
            pending = destination.split("/") + pending
        else:
            prefix.append(component)
    raise ValueError("P44_INIT_LINK_LOOP " + original)


def verify_bootable_proto2_rootfs(path: Path):
    """Reject a rootfs missing executable ARM64 PID1 or its ELF interpreter.

    This is an archive/build safety gate, NOT proof the actual installed P44
    contains the same files or that the P25 switch_root handoff succeeds.
    """
    with tarfile.open(path, "r:gz") as archive:
        entries = {
            member.name.removeprefix("./").rstrip("/"): member
            for member in archive
        }
        resolved, init = _rootfs_resolve(entries, "/sbin/init")
        if init is None or not init.isfile() or not (init.mode & 0o111):
            raise ValueError("P44_INIT_MISSING_OR_NOT_EXECUTABLE")
        stream = archive.extractfile(init)
        if stream is None:
            raise ValueError("P44_INIT_CANNOT_READ_ELF")
        binary = stream.read()
        if len(binary) < 64 or binary[:6] != b"\x7fELF\x02\x01":
            raise ValueError("P44_INIT_NOT_ELF64_LITTLE_ENDIAN")
        if struct.unpack_from("<H", binary, 18)[0] != 183:
            raise ValueError("P44_INIT_NOT_AARCH64")
        phoff = struct.unpack_from("<Q", binary, 32)[0]
        entsize = struct.unpack_from("<H", binary, 54)[0]
        count = struct.unpack_from("<H", binary, 56)[0]
        if not 56 <= entsize <= 256 or count > 128 or phoff + entsize * count > len(binary):
            raise ValueError("P44_INIT_ELF_PROGRAM_HEADER_INVALID")
        interpreter = None
        for number in range(count):
            at = phoff + number * entsize
            if struct.unpack_from("<I", binary, at)[0] == 3:
                off = struct.unpack_from("<Q", binary, at + 8)[0]
                size = struct.unpack_from("<Q", binary, at + 32)[0]
                if not 1 <= size <= 512 or off + size > len(binary):
                    raise ValueError("P44_INIT_ELF_INTERPRETER_INVALID")
                interpreter = binary[off:off + size].rstrip(b"\x00").decode("ascii")
                break
        if not interpreter or not interpreter.startswith("/"):
            raise ValueError("P44_INIT_ELF_INTERPRETER_MISSING")
        ld_path, loader = _rootfs_resolve(entries, interpreter)
        if loader is None or not loader.isfile() or not (loader.mode & 0o111):
            raise ValueError("P44_INIT_INTERPRETER_MISSING_OR_NOT_EXECUTABLE")
        if not resolved.startswith("usr/"):
            raise ValueError("P44_INIT_OUTSIDE_EXPECTED_USR_TREE")
        return {"init_path": resolved, "interpreter_path": ld_path}


def verify_owner_neutral_rootfs(path: Path):
    """Check the actual tar archive, not merely builder source code."""
    required = {
        "etc/systemd/system/terminal6-firstboot.service",
        "etc/systemd/system/terminal6-authcheck.service",
        "etc/ssh/sshd_config.d/60-terminal6-secure.conf",
        "etc/systemd/system/ssh.service.d/10-terminal6-provisioned.conf",
        "etc/modprobe.d/terminal6-proto2-wifi.conf",
        "usr/local/sbin/terminal6-proto2-wifi-start",
        "usr/local/sbin/terminal6-management-start",
        "usr/local/sbin/terminal6-proto2-wifi-start",
        "usr/local/sbin/terminal6-p44-firstboot",
        "etc/systemd/system/terminal6-management.service",
        "usr/lib/firmware/mediatek/mt7996/SOURCE.txt",
        "usr/lib/firmware/mediatek/mt7996/FIRMWARE-SHA256SUMS",
        "usr/lib/firmware/mediatek/mt7996/LICENSES/LICENCE.mediatek",
    }
    firmware_shas = {
        "mt7996_wa.bin": "9df39dc262aec716594d2a46a3b6d6da58afbb85a015c2f94bf467db7a764d12",
        "mt7996_wm.bin": "ba5b800e560a7940f1c51db0f99ab4dc249389f6e1a9e4e863f62ff28cc5ff50",
        "mt7996_dsp.bin": "c2d9e048cc1ce29d472f5bb342445a41bdb2d11c5c904bc904a498ae60ece3f7",
        "mt7996_rom_patch.bin": "b0e5d7794d5101268a6d4bcba31bef8d8b908104ec4d7bec439b95d5fb888f3f",
    }
    firmware_prefix = "usr/lib/firmware/mediatek/mt7996/"
    firmware_found = {}
    firmware_manifest_ok = False
    firmware_source_ok = False
    firmware_license_sha = "a90d3f66704d85889945fec5525ea77622549da83aced1aac99828383f8f1805"
    found = set()
    with tarfile.open(path, "r:gz") as tar:
        for entry in tar:
            name = entry.name.removeprefix("./")
            if name.startswith("/") or ".." in name.split("/"):
                raise ValueError("unsafe path in rootfs tar")
            if name.startswith("root/.ssh/") or name.startswith("etc/dropbear/dropbear_"):
                raise ValueError("owner credential or host key in rootfs")
            if name.startswith("etc/ssh/ssh_host_"):
                raise ValueError("shared SSH host identity in rootfs")
            if name in {"var/lib/terminal6/firstboot-complete",
                        "var/lib/terminal6/firstboot-auth-verified"}:
                raise ValueError("preprovisioned firstboot marker")
            if (name.startswith("lib/firmware/mediatek/mt7996/") or name.startswith("usr/lib/firmware/mediatek/mt7996/")) and "eeprom" in name.lower():
                raise ValueError("embedded device calibration data")
            if name.startswith(firmware_prefix) and name[len(firmware_prefix):] in firmware_shas:
                stream = tar.extractfile(entry)
                if stream is None or hashlib.sha256(stream.read()).hexdigest() != firmware_shas[name[len(firmware_prefix):]]:
                    raise ValueError("pinned MT7996 firmware hash mismatch: " + name)
                firmware_found.add(name[len(firmware_prefix):])
            if name == firmware_prefix + "FIRMWARE-SHA256SUMS":
                stream = tar.extractfile(entry)
                expected = "".join(f"{sha}  {file}\n" for file, sha in firmware_shas.items()).encode()
                firmware_manifest_ok = stream is not None and stream.read() == expected
            if name == firmware_prefix + "SOURCE.txt":
                stream = tar.extractfile(entry)
                expected = (
                    "source=linux-firmware commit 7438c82a12576f158391fe6e213569aad9a6ebd2\n"
                    "path=mediatek/mt7996\n"
                    "license=LICENSES/LICENCE.mediatek\n"
                    "calibration=not included; read from this unit stock P39 at runtime\n"
                ).encode()
                firmware_source_ok = stream is not None and stream.read() == expected
            if name == firmware_prefix + "LICENSES/LICENCE.mediatek":
                stream = tar.extractfile(entry)
                if stream is None or hashlib.sha256(stream.read()).hexdigest() != firmware_license_sha:
                    raise ValueError("MediaTek firmware license hash mismatch")
            if name == "etc/machine-id" and (not entry.isfile() or entry.size):
                raise ValueError("shared machine-id")
            if name == "etc/shadow":
                if not entry.isfile():
                    raise ValueError("invalid root shadow")
                stream = tar.extractfile(entry)
                if stream is None:
                    raise ValueError("unreadable root shadow")
                roots = [line for line in stream.read().decode().splitlines()
                         if line.startswith("root:")]
                if len(roots) != 1 or roots[0].split(":")[1] != "":
                    raise ValueError("root must have no preset password")
            if name in required:
                found.add(name)
    missing = required - found
    if missing:
        raise ValueError("missing portable P44 firstboot/wifi entries: " + repr(sorted(missing)))
    if firmware_found != set(firmware_shas):
        raise ValueError("missing pinned MT7996 firmware files: " + repr(sorted(set(firmware_shas) - firmware_found)))
    if not firmware_manifest_ok or not firmware_source_ok:
        raise ValueError("pinned MT7996 source/hash metadata mismatch")
    verify_bootable_proto2_rootfs(path)

def package(rootfs: Path, modules: Path, p25: Path, kernel_release: Path, output: Path, source: str):
    for name, path in (("rootfs", rootfs), ("modules", modules), ("p25", p25), ("release", kernel_release)):
        if not path.is_file() or not path.stat().st_size:
            raise ValueError("missing required artifact: " + name)
    if p25.stat().st_size != 33554432:
        raise ValueError("P25 MUST be exactly 32 MiB")
    if digest(p25) != P25_SIGNED_SHA:
        raise ValueError("SIGNED P25 hash differs from C-unit boot-proven SHA")
    verify_modules_tar(modules)
    verify_owner_neutral_rootfs(rootfs)
    if not re.fullmatch(r"[0-9a-f]{40}", source):
        raise ValueError("source must be exact 40-char commit ID")
    if output.exists():
        raise ValueError("refuse overwrite " + str(output))
    release = kernel_release.read_text().strip()
    if release != KERNEL or "\n" in release:
        raise ValueError("invalid kernel.release")
    inputs = {"rootfs.tar.gz": rootfs, "modules.tar": modules}
    items = {name: {"sha256": digest(file), "bytes": file.stat().st_size}
             for name, file in inputs.items()}
    manifest = {
        "schema": "cunit-p44-install-v1",
        "installation_method": "B_MANUAL_EXTERNAL_PREBOOT_NO_INSTALLER",
        "charter_version": "1.4",
        "status": "PROTO2_P44_CANDIDATE_HARDWARE_NOT_TESTED_NO_PUBLIC_BINARY_RIGHTS",
        "source_commit": source,
        "kernel_release": release,
        "p25_signed_boot_tested": {"sha256": digest(p25), "bytes": p25.stat().st_size},
        "files": items,
        "install_constraints": {
            "requires_empty_ext4_p44": True,
            "requires_physical_isolated_lan": True,
            "preserve_existing_data": True,
            "host_keys_generated_per_device": True,
            "empty_password_must_never_remain_after_setup": True,
        },
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    sums = "".join(f"{items[name]['sha256']}  {name}\n" for name in sorted(inputs)).encode()
    # Manual Method B requires no special installer; include a human-readable
    # inspection and extraction guide within the delivery container.
    manual = (Path(__file__).resolve().parents[1] / "docs/CUNIT-P44-PROTO2-PORTABLE-RUNBOOK.ja.md").read_bytes()
    contents = {
        "MANUAL-INSTALL.ja.md": manual,
        "manifest.json": manifest_bytes,
        "SHA256SUMS": sums,
        "kernel.release": (release + "\n").encode(),
        "INSTALL-STATUS.txt": b"PROTO2 P44 CANDIDATE NOT HARDWARE ACCEPTED; no public binary rights confirmed.\n",
    }
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_STORED, allowZip64=True) as z:
        for name in sorted(contents):
            info = zipfile.ZipInfo(name, (2026, 11, 18, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_STORED
            z.writestr(info, contents[name])
        for name in sorted(inputs):
            info = zipfile.ZipInfo(name, (2026, 11, 18, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_STORED
            with z.open(info, "w", force_zip64=True) as dest, inputs[name].open("rb") as src:
                for block in iter(lambda: src.read(1024 * 1024), b""):
                    dest.write(block)
    with zipfile.ZipFile(output, "r") as z:
        if z.testzip() is not None:
            raise ValueError("ZIP CRC fail")
        decoded = json.loads(z.read("manifest.json"))
        if decoded != manifest:
            raise ValueError("ZIP manifest mismatch")
        for name in inputs:
            h = hashlib.sha256(z.read(name)).hexdigest()
            if h != items[name]["sha256"]:
                raise ValueError("ZIP internal SHA mismatch")
    print("CUNIT_P44_INSTALL_ZIP_PACKED_AND_INDEPENDENTLY_REOPENED")
    print("P44_INSTALL_ZIP_BYTES", output.stat().st_size)
    print("P44_INSTALL_ZIP_SHA256", digest(output))
    print("PAIR_P25_SHA256", manifest["p25_signed_boot_tested"]["sha256"])


def main():
    p = argparse.ArgumentParser()
    for name in ("rootfs", "modules", "p25", "kernel_release", "output", "source"):
        p.add_argument("--" + name.replace("_", "-"), required=True)
    args = p.parse_args()
    package(Path(args.rootfs), Path(args.modules), Path(args.p25),
            Path(args.kernel_release), Path(args.output), args.source)


if __name__ == "__main__":
    main()
