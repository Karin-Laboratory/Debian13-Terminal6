#!/usr/bin/env python3
"""Build a deterministic, payload-free-in-repo C ready-core RAM-root bundle.

The private vendor runtime is an input only. Packing is refused until both a
local-use rights attestation and exact C image/source/API provenance receipt
are supplied. This tool never creates device nodes or includes C NV/EEPROM.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import tempfile

ARCHIVE_SHA256 = "f4b80438958896710661bae9d66154a629386af3b84f2f4d7d6b0b5bf357ea7d"
KERNEL = "6.18.63-debian-t6-proto2"
SOURCE_SHA256 = "5ef5e2b440e73b0bea651e1a1bccf8d355c5758d715ff38b737d0109e5b9c211"
CONFIG_SHA256 = "a96a7d4f563f828df8b81a1f305c24e37443c1c63be149cf6c894772aacdb9b9"
FILES = {
    "lib/ld-musl-aarch64.so.1": ("4bb3307ec4870e28990e402fe345f431ae8edb3b6438c25d06c029670a535319", 0o755),
    "lib/libgcc_s.so.1": ("528ea74dae6fb569829886caacf4ff32510a520936d251714142758edfd6624c", 0o644),
    "lib/libubox.so.20210516": ("61e15d41536ecb6e9e426a12a45d7720334b17715e57305aebabaa2a5c1f7f78", 0o644),
    "lib/libc.so": ("4bb3307ec4870e28990e402fe345f431ae8edb3b6438c25d06c029670a535319", 0o644),
    "lib/libuci.so": ("001c1e245f7138dea554e6ce070dca500d978c2f2225dc24311c97391cc737be", 0o644),
    "usr/lib/libnvram.so": ("ee5973c17fe3fb2877cc1664ea2d87cc2f432c8adf650ab2c91d25604a4568dc", 0o644),
    "usr/lib/libfile_op.so": ("8eb7be48afe35f69a18ec9ae7d8892d183b4fd9931cf0d5d2029b6b3ea08a2cf", 0o644),
    "usr/lib/libccci.so": ("ad46c969a66bb4a183defc7c3e9c05db8b85a8736b720babb1eab04db378a438", 0o644),
    "usr/bin/ccci_fsd": ("d24cadb7eb047f56e531be07af6096e75e6fcc6df018fb596394b56b37b9d95f", 0o755),
    "usr/bin/ccci_rpcd_com": ("ab6322bc2bcdf7a5dd3c48252455d031a44d6cbdf18726b1a6afb71919ccb07f", 0o755),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON evidence {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"evidence must be a JSON object: {path}")
    return value


def checked_file(root: Path, rel: str) -> Path:
    current = root
    for part in PurePosixPath(rel).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"symlink in runtime path: {rel}")
    if not current.is_file() or not current.resolve().is_relative_to(root):
        raise ValueError(f"missing/out-of-root runtime file: {rel}")
    return current


def validate_evidence(rights: dict, provenance: dict) -> None:
    expected_rights = {
        "target_unit": "C",
        "source_archive_sha256": ARCHIVE_SHA256,
        "permission_scope": "local_execution_and_local_test",
    }
    for key, value in expected_rights.items():
        if rights.get(key) != value:
            raise ValueError(f"rights evidence {key} must equal {value!r}")
    for key in ("rights_basis", "evidence_reference", "reviewed_by"):
        if not isinstance(rights.get(key), str) or not rights[key].strip():
            raise ValueError(f"rights evidence requires nonempty {key}")

    expected_provenance = {
        "target_unit": "C",
        "kernel_release": KERNEL,
        "source_archive_sha256": SOURCE_SHA256,
        "config_sha256": CONFIG_SHA256,
        "image_source_joined": True,
        "ccci_api_review_complete": True,
    }
    for key, value in expected_provenance.items():
        if provenance.get(key) != value:
            raise ValueError(f"C provenance {key} must equal {value!r}")


def deterministic_bundle(source: Path, destination: Path) -> dict:
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError("runtime root must be a directory")
    if destination.exists():
        raise ValueError(f"refusing to overwrite existing output: {destination}")
    manifest_files = []
    with tempfile.TemporaryDirectory(prefix="cunit-ready-root-") as tmp:
        root = Path(tmp) / "root"
        root.mkdir(mode=0o700)
        for rel, (expected, mode) in FILES.items():
            src = checked_file(source, rel)
            actual = sha256(src)
            if actual != expected:
                raise ValueError(f"SHA-256 mismatch for {rel}: {actual}")
            out = root / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out)
            out.chmod(mode)
            manifest_files.append({"path": rel, "mode": f"{mode:04o}", "size": out.stat().st_size, "sha256": actual})
        manifest = {
            "schema": 1,
            "status": "HOST_ASSEMBLED_NOT_DEVICE_TESTED",
            "target_unit": "C",
            "kernel_release": KERNEL,
            "files": manifest_files,
            "device_nodes": [],
            "block_devices": [],
            "per_unit_nv_or_eeprom": "excluded",
            "start_helper": "excluded; must remain outside chroot and separately reviewed",
            "mipc_ril_netagent": "excluded; post-READY gates",
        }
        (root / "READY-CORE-MANIFEST.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        temp_out = destination.with_suffix(destination.suffix + ".tmp")
        with temp_out.open("wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
                with tarfile.open(fileobj=gz, mode="w|", format=tarfile.PAX_FORMAT) as tf:
                    for item in sorted(root.rglob("*")):
                        rel = item.relative_to(root).as_posix()
                        info = tf.gettarinfo(str(item), arcname=rel)
                        info.uid = info.gid = 0
                        info.uname = info.gname = "root"
                        info.mtime = 0
                        if item.is_file():
                            with item.open("rb") as data:
                                tf.addfile(info, data)
                        else:
                            tf.addfile(info)
        os.replace(temp_out, destination)
    return {"bundle": str(destination), "size": destination.stat().st_size, "sha256": sha256(destination), "manifest": manifest}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runtime-root", type=Path, required=True)
    p.add_argument("--rights-evidence", type=Path, required=True)
    p.add_argument("--c-provenance", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    try:
        validate_evidence(read_json(a.rights_evidence), read_json(a.c_provenance))
        result = deterministic_bundle(a.runtime_root, a.output)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
