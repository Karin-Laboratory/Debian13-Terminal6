#!/usr/bin/env python3
"""Verify detached Ed25519 attestations against an externally pinned trust file.

The trust file must be provisioned out-of-band and contain key-id -> SHA-256
fingerprint mappings. Signatures authenticate bytes, not the truth of claims.
"""
from __future__ import annotations

import hashlib
import base64
from datetime import datetime
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def canonical_json(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False) + "\n").encode("utf-8")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_object(path: Path) -> dict:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(obj, dict):
        raise ValueError(f"expected JSON object: {path}")
    return obj


def verify_attestation(attestation_path: Path, signature_path: Path,
                       public_key_path: Path, trust_anchor_path: Path,
                       *, expected_kind: str, archive_sha256: str) -> dict:
    if not shutil.which("openssl"):
        raise ValueError("OpenSSL CLI is required for Ed25519 verification")
    att = _read_object(attestation_path)
    trust = _read_object(trust_anchor_path)
    if trust.get("schema") != 1 or not isinstance(trust.get("keys"), dict):
        raise ValueError("invalid externally managed trust anchor file")
    key_id = att.get("key_id")
    pinned = trust["keys"].get(key_id)
    if not isinstance(pinned, str) or len(pinned) != 64:
        raise ValueError("attestation signing key is not trusted")
    try:
        key_bytes = base64.b64decode(public_key_path.read_text(encoding="ascii"), validate=True)
    except (OSError, ValueError) as exc:
        raise ValueError("public key must be base64 raw Ed25519 bytes") from exc
    if len(key_bytes) != 32:
        raise ValueError("Ed25519 public key must contain 32 raw bytes")
    actual_fingerprint = hashlib.sha256(key_bytes).hexdigest()
    if actual_fingerprint != pinned.lower():
        raise ValueError("public key fingerprint does not match external trust anchor")
    payload = att.get("payload")
    if not isinstance(payload, dict):
        raise ValueError("attestation payload must be an object")
    expected = {"schema": 1, "kind": expected_kind, "target_unit": "C",
                "runtime_archive_sha256": archive_sha256}
    for key, value in expected.items():
        if payload.get(key) != value:
            raise ValueError(f"attestation payload {key} mismatch")
    if not isinstance(att.get("signature_algorithm"), str) or att["signature_algorithm"] != "Ed25519":
        raise ValueError("unsupported signature algorithm")
    with tempfile.TemporaryDirectory(prefix="stage10-attestation-") as td:
        data = Path(td) / "payload.json"
        key_der = Path(td) / "public.der"
        data.write_bytes(canonical_json(payload))
        key_der.write_bytes(bytes.fromhex("302a300506032b6570032100") + key_bytes)
        proc = subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin",
                               "-keyform", "DER", "-inkey", str(key_der), "-rawin",
                               "-in", str(data), "-sigfile", str(signature_path)],
                              capture_output=True, check=False)
        if proc.returncode != 0:
            raise ValueError("attestation signature verification failed")
    return payload


def validate_rights_payload(payload: dict, archive_sha256: str) -> None:
    required = ("license_scope", "local_execution_scope", "evidence_id",
                "evidence_sha256", "reviewer", "reviewed_at")
    for name in required:
        if not isinstance(payload.get(name), str) or not payload[name].strip():
            raise ValueError(f"rights attestation requires {name}")
    if payload["runtime_archive_sha256"] != archive_sha256:
        raise ValueError("rights attestation archive hash mismatch")
    if len(payload["evidence_sha256"]) != 64:
        raise ValueError("rights evidence SHA-256 is malformed")
    _validate_utc(payload["reviewed_at"])
    _validate_sha256(payload["evidence_sha256"], "evidence_sha256")


def validate_provenance_payload(payload: dict, archive_sha256: str) -> None:
    required = ("kernel_release", "kernel_image_sha256", "source_archive_sha256",
                "kernel_config_sha256", "build_recipe_id", "ccci_api_review_scope",
                "ccci_api_review_result", "reviewer", "reviewed_at")
    for name in required:
        if not isinstance(payload.get(name), str) or not payload[name].strip():
            raise ValueError(f"provenance attestation requires {name}")
    if payload["runtime_archive_sha256"] != archive_sha256:
        raise ValueError("provenance attestation archive hash mismatch")
    if payload["ccci_api_review_result"] != "complete" or payload.get("image_source_joined") is not True:
        raise ValueError("image/source join or CCCI API review is incomplete")
    for name in ("kernel_image_sha256", "source_archive_sha256", "kernel_config_sha256"):
        _validate_sha256(payload[name], name)
    _validate_utc(payload["reviewed_at"])


def _validate_sha256(value: str, name: str) -> None:
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value.lower()):
        raise ValueError(f"{name} is malformed")


def _validate_utc(value: str) -> None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("reviewed_at must be an ISO-8601 UTC timestamp") from exc
    if parsed.utcoffset() is None or parsed.utcoffset().total_seconds() != 0:
        raise ValueError("reviewed_at must be UTC")
