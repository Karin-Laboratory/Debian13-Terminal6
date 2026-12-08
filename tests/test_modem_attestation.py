import base64
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.modem import attestation


class AttestationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.archive = "a" * 64
        subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(self.root / "sk")], check=True)
        der = subprocess.run(["openssl", "pkey", "-in", str(self.root / "sk"), "-pubout", "-outform", "DER"], check=True, capture_output=True).stdout
        self.raw = der[-32:]
        self.key = self.root / "pub.b64"
        self.key.write_text(base64.b64encode(self.raw).decode())
        self.trust = self.root / "trust.json"
        self.trust.write_text(json.dumps({"schema": 1, "keys": {"test": hashlib.sha256(self.raw).hexdigest()}}))
        self.payload = {"schema": 1, "kind": "rights", "target_unit": "C",
                        "runtime_archive_sha256": self.archive,
                        "license_scope": "local", "local_execution_scope": "host test",
                        "permission_scope": "local_execution_and_local_test",
                        "evidence_id": "document-1", "evidence_sha256": "b" * 64,
                        "reviewer": "reviewer", "reviewed_at": "2026-12-08T00:00:00Z"}
        self.att = self.root / "att.json"
        self.sig = self.root / "sig"
        self.write_attestation()

    def tearDown(self):
        self.tmp.cleanup()

    def write_attestation(self):
        obj = {"key_id": "test", "signature_algorithm": "Ed25519", "payload": self.payload}
        self.att.write_text(json.dumps(obj))
        data = self.root / "payload"
        data.write_bytes(attestation.canonical_json(self.payload))
        subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", str(self.root / "sk"), "-rawin", "-in", str(data), "-out", str(self.sig)], check=True)

    def verify(self, archive=None):
        return attestation.verify_attestation(self.att, self.sig, self.key, self.trust,
                                              expected_kind="rights", archive_sha256=archive or self.archive)

    def test_valid_signature(self):
        self.assertEqual(self.verify(), self.payload)

    def test_invalid_signature_rejected(self):
        self.sig.write_bytes(b"x" * 64)
        with self.assertRaisesRegex(ValueError, "signature"):
            self.verify()

    def test_tampered_json_rejected(self):
        obj = json.loads(self.att.read_text())
        obj["payload"]["license_scope"] = "redistribution"
        self.att.write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError, "signature"):
            self.verify()

    def test_evidence_hash_mismatch_rejected(self):
        self.payload["evidence_sha256"] = "not-a-hash"
        with self.assertRaisesRegex(ValueError, "evidence SHA"):
            attestation.validate_rights_payload(self.payload, self.archive)

    def test_wrong_unit_rejected(self):
        obj = json.loads(self.att.read_text())
        obj["payload"]["target_unit"] = "B"
        self.att.write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError, "target_unit"):
            self.verify()

    def test_archive_mismatch_rejected(self):
        with self.assertRaisesRegex(ValueError, "runtime_archive_sha256"):
            self.verify("c" * 64)

    def test_untrusted_key_rejected(self):
        self.trust.write_text('{"schema":1,"keys":{}}')
        with self.assertRaisesRegex(ValueError, "not trusted"):
            self.verify()

    def test_incomplete_provenance_rejected(self):
        with self.assertRaisesRegex(ValueError, "kernel_release"):
            attestation.validate_provenance_payload({"runtime_archive_sha256": self.archive}, self.archive)


if __name__ == "__main__":
    unittest.main()
