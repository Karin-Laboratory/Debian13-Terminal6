#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Host-only Stage10 daemon loader/syscall smoke test.

The private vendor archive is never committed. The sandbox has an empty private
/dev, no host network, no block/NV/SIM/modem nodes, a read-only root, and a
finite timeout. This does not test CCCI hardware behavior or authorize deploy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile
import tempfile

EXPECTED_ARCHIVE_SHA256 = "f4b80438958896710661bae9d66154a629386af3b84f2f4d7d6b0b5bf357ea7d"
CORE_FILES = {
    "jail/lib/ld-musl-aarch64.so.1": 0o700,
    "jail/lib/libgcc_s.so.1": 0o600,
    "jail/lib/libubox.so.20210516": 0o600,
    "jail/lib/libc.so": 0o600,
    "jail/lib/libuci.so": 0o600,
    "jail/usr/lib/libnvram.so": 0o600,
    "jail/usr/lib/libfile_op.so": 0o600,
    "jail/usr/lib/libccci.so": 0o600,
    "jail/usr/bin/ccci_fsd": 0o700,
    "jail/usr/bin/ccci_rpcd_com": 0o700,
}
PATH_MARKERS = ("/dev/", "/sys/", "/proc/", "/run/", "/tmp/", "/etc/")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def safe_extract_core(archive: Path, root: Path) -> None:
    with tarfile.open(archive, "r:gz") as tf:
        members = tf.getmembers()
        names = [m.name.lstrip("./") for m in members]
        if len(names) != len(set(names)):
            raise ValueError("duplicate archive path")
        for name in names:
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"unsafe archive path: {name}")
        by_name = {m.name.lstrip("./"): m for m in members}
        missing = sorted(set(CORE_FILES) - by_name.keys())
        if missing:
            raise ValueError("required core members missing: " + ", ".join(missing))
        for name, mode in CORE_FILES.items():
            member = by_name[name]
            if not member.isfile():
                raise ValueError(f"core member is not a regular file: {name}")
            target = root / name.removeprefix("jail/")
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(member)
            if src is None:
                raise ValueError(f"cannot read archive member: {name}")
            with src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            target.chmod(mode)


def run_one(root: Path, log, binary: str, *args: str) -> int:
    command = [
        "timeout", "--signal=TERM", "--kill-after=1s", "1s",
        "bwrap", "--unshare-all", "--die-with-parent",
        "--ro-bind", str(root), "/",
        "--tmpfs", "/tmp", "--proc", "/proc",
        "--dev", "/dev", "--tmpfs", "/run", "--chdir", "/",
        "--", "/usr/bin/qemu-aarch64-static", "-strace", "-L", "/",
        binary, *args,
    ]
    try:
        proc = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                              check=False, timeout=5)
        return proc.returncode
    except subprocess.TimeoutExpired:
        return 124


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-archive", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True,
                        help="private log path; do not commit vendor syscall logs")
    args = parser.parse_args()
    archive = args.runtime_archive.resolve()
    log_path = args.log.resolve()
    digest = sha256(archive)
    if digest != EXPECTED_ARCHIVE_SHA256:
        parser.error(f"runtime archive SHA-256 mismatch: {digest}")
    for tool in ("bwrap", "timeout"):
        if shutil.which(tool) is None:
            parser.error(f"missing host tool: {tool}")
    qemu = Path("/usr/bin/qemu-aarch64-static")
    if not qemu.is_file():
        parser.error("missing /usr/bin/qemu-aarch64-static")

    log_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(prefix="stage10-qemu-") as temp:
        root = Path(temp) / "root"
        root.mkdir(mode=0o700)
        for rel in ("dev", "proc", "sys", "run", "tmp", "etc", "var/run"):
            (root / rel).mkdir(parents=True, exist_ok=True)
        (root / "usr/bin").mkdir(parents=True, exist_ok=True)
        safe_extract_core(archive, root)
        emulator = root / "usr/bin/qemu-aarch64-static"
        shutil.copy2(qemu, emulator)
        emulator.chmod(0o755)
        # The root is later mounted read-only; bwrap supplies private /dev,
/proc,/run,/tmp. No CCCI device or block node is created or bind-mounted.
        with log_path.open("w", encoding="utf-8") as log:
            os.chmod(log_path, 0o600)
            log.write("QEMU user-mode; bubblewrap unshare-all; root read-only; "
                      "private empty /dev; no host network or device bind.\n")
            fsd_rc = run_one(root, log, "/usr/bin/ccci_fsd", "0", "4", "100")
            log.write(f"\nFSD_EXIT={fsd_rc}\n")
            rpc_rc = run_one(root, log, "/usr/bin/ccci_rpcd_com", "0")
            log.write(f"\nRPC_EXIT={rpc_rc}\n")

    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    summary = {
        "archive_sha256": digest,
        "scope": "host-only loader/syscall smoke test; no CCCI endpoint",
        "fsd_exit": fsd_rc,
        "rpc_exit": rpc_rc,
        "trace_bytes": log_path.stat().st_size,
        "observed": {
            marker: sum(marker in line for line in lines)
            for marker in (*PATH_MARKERS, "ioctl(", "socket(", "connect(", "bind(")
        },
        "private_log": str(log_path),
    }
    print(json.dumps(summary, indent=2))
    # Timeout is the intended finite stop for FSD's status wait loop.
    return 0 if fsd_rc in (124, 137) and rpc_rc in (0, 1, 255, 124, 137) else 1


if __name__ == "__main__":
    raise SystemExit(main())
