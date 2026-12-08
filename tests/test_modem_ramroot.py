import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest

SCRIPT = Path(__file__).parents[1] / "scripts/modem/build-cunit-ready-ramroot.py"
spec = importlib.util.spec_from_file_location("ramroot", SCRIPT)
ramroot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ramroot)


class RamrootTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.src = self.root / "runtime"
        self.src.mkdir()
        self.files = dict(ramroot.FILES)
        ramroot.FILES = {name: (hashlib.sha256(name.encode()).hexdigest(), mode)
                         for name, (_, mode) in self.files.items()}
        self.populate()

    def tearDown(self):
        ramroot.FILES = self.files
        self.tmp.cleanup()

    def populate(self):
        for name in self.files:
            path = self.src / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(name.encode())

    def test_normal_input_and_manifest_round_trip(self):
        out = self.root / "out.tar.gz"
        result = ramroot.deterministic_bundle(self.src, out)
        self.assertTrue(out.is_file())
        self.assertEqual(ramroot.validate_bundle(out, result["manifest"]["files"])["files"], result["manifest"]["files"])

    def test_hash_mismatch_rejected(self):
        (self.src / "usr/bin/ccci_fsd").write_text("modified")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            ramroot.deterministic_bundle(self.src, self.root / "out")

    def test_missing_file_rejected(self):
        (self.src / "usr/bin/ccci_fsd").unlink()
        with self.assertRaises(ValueError):
            ramroot.deterministic_bundle(self.src, self.root / "out")

    def test_symlink_and_dangling_symlink_rejected(self):
        victim = self.src / "usr/bin/ccci_fsd"
        victim.unlink()
        victim.symlink_to("../../lib/libc.so")
        with self.assertRaisesRegex(ValueError, "symlink"):
            ramroot.deterministic_bundle(self.src, self.root / "out")
        victim.unlink()
        victim.symlink_to("missing")
        with self.assertRaisesRegex(ValueError, "symlink"):
            ramroot.deterministic_bundle(self.src, self.root / "out")

    def test_existing_output_and_symlink_rejected_unchanged(self):
        out = self.root / "out"
        out.write_bytes(b"keep")
        with self.assertRaises(ValueError):
            ramroot.deterministic_bundle(self.src, out)
        self.assertEqual(out.read_bytes(), b"keep")
        link = self.root / "link"
        link.symlink_to(out)
        with self.assertRaises(ValueError):
            ramroot.deterministic_bundle(self.src, link)
        self.assertTrue(link.is_symlink())

    def test_symlinked_output_parent_rejected(self):
        real = self.root / "real"
        real.mkdir()
        parent = self.root / "parent"
        parent.symlink_to(real, target_is_directory=True)
        with self.assertRaises(ValueError):
            ramroot.deterministic_bundle(self.src, parent / "out.tar.gz")

    def test_concurrent_output_race_has_one_winner(self):
        out = self.root / "race.tar.gz"
        barrier = threading.Barrier(2)
        results = []
        def run():
            barrier.wait()
            try:
                ramroot.deterministic_bundle(self.src, out)
                results.append("ok")
            except ValueError:
                results.append("refused")
        ts = [threading.Thread(target=run) for _ in range(2)]
        for t in ts: t.start()
        for t in ts: t.join()
        self.assertCountEqual(results, ["ok", "refused"])
        self.assertEqual(list(self.root.glob(".race.tar.gz.*.tmp")), [])

    def test_failed_publish_leaves_no_temp(self):
        out = self.root / "failure.tar.gz"
        original = ramroot.validate_bundle
        ramroot.validate_bundle = lambda *_: (_ for _ in ()).throw(ValueError("verify failure"))
        try:
            with self.assertRaisesRegex(ValueError, "verify failure"):
                ramroot.deterministic_bundle(self.src, out)
        finally:
            ramroot.validate_bundle = original
        self.assertEqual(list(self.root.glob(".failure.tar.gz.*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
