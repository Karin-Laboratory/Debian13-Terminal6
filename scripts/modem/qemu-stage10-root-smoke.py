#!/usr/bin/env python3
"""Run archived FSD/RPC from an extracted runtime tree in an isolated QEMU jail.

This is a host-only loader/syscall smoke test. It never creates device nodes or
binds host devices, block storage, NV, SIM, modem control, or host networking.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
import platform
import re

EXPECTED = {
    "lib/ld-musl-aarch64.so.1": "4bb3307ec4870e28990e402fe345f431ae8edb3b6438c25d06c029670a535319",
    "lib/libgcc_s.so.1": "528ea74dae6fb569829886caacf4ff32510a520936d251714142758edfd6624c",
    "lib/libubox.so.20210516": "61e15d41536ecb6e9e426a12a45d7720334b17715e57305aebabaa2a5c1f7f78",
    "lib/libc.so": "4bb3307ec4870e28990e402fe345f431ae8edb3b6438c25d06c029670a535319",
    "lib/libuci.so": "001c1e245f7138dea554e6ce070dca500d978c2f2225dc24311c97391cc737be",
    "usr/lib/libnvram.so": "ee5973c17fe3fb2877cc1664ea2d87cc2f432c8adf650ab2c91d25604a4568dc",
    "usr/lib/libfile_op.so": "8eb7be48afe35f69a18ec9ae7d8892d183b4fd9931cf0d5d2029b6b3ea08a2cf",
    "usr/lib/libccci.so": "ad46c969a66bb4a183defc7c3e9c05db8b85a8736b720babb1eab04db378a438",
    "usr/bin/ccci_fsd": "d24cadb7eb047f56e531be07af6096e75e6fcc6df018fb596394b56b37b9d95f",
    "usr/bin/ccci_rpcd_com": "ab6322bc2bcdf7a5dd3c48252455d031a44d6cbdf18726b1a6afb71919ccb07f",
}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def checked_file(root: Path, rel: str) -> Path:
    current = root
    for part in Path(rel).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"symlink in runtime path: {rel}")
    if not current.is_file() or not current.resolve().is_relative_to(root):
        raise ValueError(f"missing/out-of-root runtime file: {rel}")
    return current


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--runtime-root", type=Path, required=True,
                   help="extracted compat-stage10/jail directory")
    p.add_argument("--log", type=Path, required=True,
                   help="private host log file; do not commit vendor traces")
    a = p.parse_args()
    src = a.runtime_root.resolve(strict=True)
    if not src.is_dir():
        p.error("runtime root must be a directory")
    bad = []
    for rel, expected in EXPECTED.items():
        try:
            f = checked_file(src, rel)
            if digest(f) != expected:
                bad.append(f"SHA-256 mismatch: {rel}")
        except ValueError as exc:
            bad.append(str(exc))
    if bad:
        p.error("runtime verification failed: " + "; ".join(bad))
    for tool in ("bwrap", "timeout"):
        if not shutil.which(tool):
            p.error(f"missing host tool: {tool}")
    qemu = Path("/usr/bin/qemu-aarch64-static")
    if not qemu.is_file():
        p.error("missing /usr/bin/qemu-aarch64-static")

    a.log.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(prefix="cunit-ready-qemu-") as td:
        root = Path(td) / "root"
        root.mkdir(mode=0o700)
        for d in ("dev", "proc", "sys", "run", "tmp", "etc", "var/run", "lib", "usr/bin", "usr/lib"):
            (root / d).mkdir(parents=True, exist_ok=True)
        for rel in EXPECTED:
            out = root / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(checked_file(src, rel), out)
            out.chmod(0o700 if rel.endswith(("ld-musl-aarch64.so.1", "ccci_fsd", "ccci_rpcd_com")) else 0o600)
        emu = root / "usr/bin/qemu-aarch64-static"
        shutil.copy2(qemu, emu)
        emu.chmod(0o755)
        command_base = [
            "timeout", "--signal=TERM", "--kill-after=1s", "1s",
            "bwrap", "--unshare-all", "--die-with-parent",
            "--ro-bind", str(root), "/", "--tmpfs", "/tmp",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/run",
            "--chdir", "/", "--",
            "/usr/bin/qemu-aarch64-static", "-strace", "-L", "/",
        ]
        a.log.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with a.log.open("w", encoding="utf-8") as log:
            os.chmod(a.log, 0o600)
            log.write("host-only QEMU; all namespaces unshared; read-only root; private /dev; no host network/device binds\n")
            results = {}
            for name, binary, args in (
                ("fsd", "/usr/bin/ccci_fsd", ["0", "4", "100"]),
                ("rpc", "/usr/bin/ccci_rpcd_com", ["0"]),
            ):
                cmd = command_base + [binary] + args
                try:
                    proc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT,
                                          check=False, timeout=5)
                    rc = proc.returncode
                except subprocess.TimeoutExpired:
                    rc = 124
                results[name] = rc
                log.write(f"\n{name.upper()}_EXIT={rc}\n")
    text = a.log.read_text(encoding="utf-8", errors="replace")
    summary = {
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "script_sha256": digest(Path(__file__).resolve()),
        "runtime_archive_sha256": None,
        "execution_environment": {
            "host_platform": platform.platform(),
            "python": platform.python_version(),
            "bubblewrap": shutil.which("bwrap"),
            "qemu": str(qemu),
            "network_namespace": "unshare-all; no host networking",
            "device_policy": "private /dev; no host devices or block devices",
            "root_policy": "read-only root; private tmpfs /tmp and /run",
            "timeout_seconds": 1,
        },
        "scope": "host-only loader/syscall smoke; no CCCI endpoints",
        "runtime_files_verified": len(EXPECTED),
        "runtime_file_sha256": {rel: digest(checked_file(src, rel)) for rel in EXPECTED},
        "exit_codes": results,
        "trace_bytes": a.log.stat().st_size,
        "ioctl_calls": text.count("ioctl("),
        "socket_calls": text.count("socket("),
        "connect_calls": text.count("connect("),
        "bind_calls": text.count("bind("),
        "private_log": str(a.log),
        "trace_sha256": digest(a.log),
        "syscall_counts": {
            name: len(re.findall(rf"\b{name}\(", text))
            for name in ("open", "openat", "read", "write", "ioctl", "socket", "connect", "bind")
        },
        "limitations": "QEMU user-mode early path only; no CCCI endpoint; exit 255 is expected isolation behavior, not daemon success",
    }
    summary["runtime_archive_sha256"] = "not available: extracted-tree input"
    print(json.dumps(summary, indent=2))
    # No endpoint means early failure/timeout is expected; this harness checks
    # that the isolated invocation and loader path are reproducible.
    return 0 if all(rc in (1, 124, 137, 255) for rc in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
