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
import uuid
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from attestation import (validate_provenance_payload, validate_rights_payload,
                         verify_attestation)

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


def validate_evidence(args: argparse.Namespace) -> None:
    rights = verify_attestation(args.rights_attestation, args.rights_signature,
                                args.rights_public_key, args.trust_anchors,
                                expected_kind="rights", archive_sha256=ARCHIVE_SHA256)
    provenance = verify_attestation(args.provenance_attestation, args.provenance_signature,
                                    args.provenance_public_key, args.trust_anchors,
                                    expected_kind="provenance", archive_sha256=ARCHIVE_SHA256)
    validate_rights_payload(rights, ARCHIVE_SHA256)
    validate_provenance_payload(provenance, ARCHIVE_SHA256)
    if rights.get("permission_scope") != "local_execution_and_local_test":
        raise ValueError("rights permission_scope does not authorize local execution/test")
    if provenance.get("kernel_release") != KERNEL:
        raise ValueError("provenance kernel release does not match target")
    if provenance.get("source_archive_sha256") != SOURCE_SHA256:
        raise ValueError("provenance source archive hash does not match target receipt")
    if provenance.get("kernel_config_sha256") != CONFIG_SHA256:
        raise ValueError("provenance kernel config hash does not match target receipt")


def fsync_directory(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def validate_bundle(path: Path, expected_files: list[dict]) -> dict:
    with tarfile.open(path, "r:gz") as tf:
        members = {m.name: m for m in tf.getmembers()}
        manifest_member = members.get("READY-CORE-MANIFEST.json")
        if manifest_member is None or not manifest_member.isfile():
            raise ValueError("completed bundle has no regular manifest")
        manifest_data = tf.extractfile(manifest_member)
        if manifest_data is None:
            raise ValueError("cannot reread completed bundle manifest")
        manifest = json.load(manifest_data)
        if manifest.get("files") != expected_files:
            raise ValueError("completed bundle manifest file list mismatch")
        expected_names = {"READY-CORE-MANIFEST.json", *(f["path"] for f in expected_files)}
        actual_files = {name for name, member in members.items() if member.isfile()}
        actual_dirs = {name for name, member in members.items() if member.isdir()}
        expected_dirs = {str(parent) for name in expected_names
                         for parent in PurePosixPath(name).parents if str(parent) != "."}
        if actual_files != expected_names or actual_dirs != expected_dirs or any(
                not (m.isfile() or m.isdir()) for m in members.values()):
            raise ValueError("completed bundle contains missing or unexpected entries")
        for item in expected_files:
            stream = tf.extractfile(members[item["path"]])
            if stream is None:
                raise ValueError(f"cannot reread {item['path']}")
            h = hashlib.sha256()
            size = 0
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                size += len(block)
                h.update(block)
            if h.hexdigest() != item["sha256"] or size != item["size"]:
                raise ValueError(f"completed bundle content mismatch: {item['path']}")
        return manifest


def deterministic_bundle(source: Path, destination: Path) -> dict:
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError("runtime root must be a directory")
    parent = destination.parent.absolute()
    if parent.exists() and parent.is_symlink():
        raise ValueError("output parent must not be a symlink")
    parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    parent = parent.resolve(strict=True)
    if not parent.is_dir():
        raise ValueError("output parent must be a directory")
    destination = parent / destination.name
    if destination.is_symlink() or destination.exists():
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
            "runtime_archive_sha256": ARCHIVE_SHA256,
            "provenance": {
                "kernel_image_sha256": "verified by signed provenance attestation",
                "source_archive_sha256": SOURCE_SHA256,
                "kernel_config_sha256": CONFIG_SHA256,
                "build_recipe_id": "verified by signed provenance attestation",
                "ccci_api_review": "verified complete by signed provenance attestation",
            },
            "files": manifest_files,
            "device_nodes": [],
            "block_devices": [],
            "per_unit_nv_or_eeprom": "excluded",
            "start_helper": "excluded; must remain outside chroot and separately reviewed",
            "mipc_ril_netagent": "excluded; post-READY gates",
        }
        (root / "READY-CORE-MANIFEST.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        temp_out = parent / f".{destination.name}.{uuid.uuid4().hex}.tmp"
        fd = os.open(temp_out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            raw = os.fdopen(fd, "wb")
        except Exception:
            os.close(fd)
            temp_out.unlink(missing_ok=True)
            raise
        try:
            with raw:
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
                raw.flush()
                os.fsync(raw.fileno())
        except BaseException:
            temp_out.unlink(missing_ok=True)
            raise
        try:
            _publish_and_verify(temp_out, destination, parent, manifest_files, manifest)
        except BaseException:
            temp_out.unlink(missing_ok=True)
            raise
    return {"bundle": str(destination), "size": destination.stat().st_size, "sha256": sha256(destination), "manifest": manifest}


def _publish_and_verify(temp_out: Path, destination: Path, parent: Path,
                        manifest_files: list[dict], manifest: dict) -> None:
    try:
        os.link(temp_out, destination, follow_symlinks=False)
    except FileExistsError as exc:
        temp_out.unlink(missing_ok=True)
        raise ValueError(f"refusing to overwrite existing output: {destination}") from exc
    temp_out.unlink()
    fsync_directory(parent)
    checked_manifest = validate_bundle(destination, manifest_files)
    if checked_manifest != manifest:
        raise ValueError("completed bundle manifest differs from generated manifest")
    fsync_directory(parent)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runtime-root", type=Path, required=True)
    p.add_argument("--rights-attestation", type=Path, required=True)
    p.add_argument("--rights-signature", type=Path, required=True)
    p.add_argument("--rights-public-key", type=Path, required=True)
    p.add_argument("--provenance-attestation", type=Path, required=True)
    p.add_argument("--provenance-signature", type=Path, required=True)
    p.add_argument("--provenance-public-key", type=Path, required=True)
    p.add_argument("--trust-anchors", type=Path, required=True,
                   help="externally managed key-id to raw public-key SHA-256 pins")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    try:
        validate_evidence(a)
        result = deterministic_bundle(a.runtime_root, a.output)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
