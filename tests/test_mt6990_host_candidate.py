# SPDX-License-Identifier: MIT
"""Guard host-only MT6990 build candidate boundaries."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Mt6990CandidateTests(unittest.TestCase):
    def test_phase7a_generic_fragment_is_unchanged(self):
        fragment = ROOT / "kernel/cunit-dev1.fragment"
        self.assertEqual(
            sha256(fragment.read_bytes()).hexdigest(),
            "2861b14e0dbeb86ef36c1bd6a546f0e2df140140a8d83b87155a886245cdaf0b",
        )

    def test_mt6990_profile_has_distinct_release_and_signed_regdb(self):
        text = (ROOT / "kernel/cunit-mt6990-dev1.fragment").read_text()
        self.assertIn('CONFIG_LOCALVERSION="-cunit-mt6990-dev1"', text)
        self.assertIn("CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y", text)
        self.assertIn("CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y", text)

    def test_conservative_dts_leaves_unverified_consumers_disabled(self):
        text = (ROOT / "kernel/mt6990-air-terminal-6.dts").read_text()
        self.assertIn("/dts-v1/;", text)
        self.assertIn('#include "mt6990.dtsi"', text)
        self.assertIn("&eth {", text)
        self.assertIn("gmac1: mac@1", text)
        self.assertIn('phy-mode = "2500base-x";', text)
        self.assertIn("&sgmiisys1 { status = \"disabled\"; };", text)
        self.assertIn("&mmc0 { status = \"disabled\"; };", text)

    def test_ethernet_is_separate_opt_in_candidate(self):
        base = (ROOT / "kernel/mt6990-air-terminal-6.dts").read_text()
        experiment = (ROOT / "kernel/mt6990-air-terminal-6-ethernet-test.dts").read_text()
        self.assertIn('status = "disabled";', base)
        self.assertIn("&gmac1 {", experiment)
        self.assertIn('status = "okay";', experiment)
        self.assertIn("SGMII1", experiment)

    def test_provider_matrix_marks_missing_mt6990_core_providers(self):
        matrix = (ROOT / "docs/modem/CUNIT-PHASE7D-PROVIDER-MATRIX.tsv").read_text()
        for compatible in (
            "mediatek,mt6990-topckgen",
            "mediatek,mt6990-pinctrl",
            "mediatek,mt6990-scpsys",
            "mediatek,mt6990-mmc",
            "mediatek,mt6990-eth",
            "mediatek,mt6990-pcie",
        ):
            with self.subTest(compatible=compatible):
                row = next(line for line in matrix.splitlines() if compatible in line)
                self.assertIn("MISSING", row)

    def test_provider_matrix_does_not_claim_mt7996_board_integration(self):
        matrix = (ROOT / "docs/modem/CUNIT-PHASE7D-PROVIDER-MATRIX.tsv").read_text()
        row = next(line for line in matrix.splitlines() if line.startswith("Wi-Fi\t"))
        self.assertIn("PARTIAL", row)
        self.assertIn("PCIe host provider is missing", row)

    def test_provider_matrix_keeps_eccci_rights_gate_closed(self):
        matrix = (ROOT / "docs/modem/CUNIT-PHASE7D-PROVIDER-MATRIX.tsv").read_text()
        row = next(line for line in matrix.splitlines() if line.startswith("CCCI/ECCCI\t"))
        self.assertIn("RIGHTS_BLOCKED", row)
        report = (ROOT / "docs/modem/CUNIT-PHASE7D-MT6990-PROVIDER-INTEGRATION-20261209.ja.md").read_text()
        self.assertIn("コピー、適用、compileしていない", report)

    def test_manifest_keeps_external_inputs_outside_repository(self):
        manifest = (ROOT / "kernel/SOURCE-MANIFEST.tsv").read_text()
        self.assertIn("4f24ec8183c5495a312ec5f1109164d7b770a770", manifest)
        self.assertIn("Transient build input only", manifest)
        self.assertIn("redistribution review pending", manifest)

    def test_prune_fragment_keeps_mtk_and_drops_unrelated_platform_families(self):
        text = (ROOT / "kernel/cunit-mt6990-prune.fragment").read_text()
        self.assertIn("# CONFIG_NET_VENDOR_BROADCOM is not set", text)
        self.assertIn("# CONFIG_WLAN_VENDOR_ATH is not set", text)
        self.assertNotIn("# CONFIG_NET_VENDOR_MEDIATEK is not set", text)
        self.assertNotIn("# CONFIG_WLAN_VENDOR_MEDIATEK is not set", text)
        self.assertIn("# CONFIG_DRM is not set", text)
        self.assertIn("# CONFIG_MEDIA_SUPPORT is not set", text)
        self.assertIn("# CONFIG_ARCH_RENESAS is not set", text)
        self.assertNotIn("# CONFIG_ARCH_MEDIATEK is not set", text)

    def test_eccci_inventory_is_metadata_only_and_covers_98_files(self):
        inventory = ROOT / "docs/modem/CUNIT-PHASE7C-ECCCI-98-FILE-INVENTORY.tsv"
        rows = inventory.read_text().splitlines()
        self.assertEqual(len(rows) - 1, 98)
        self.assertIn("git_blob_sha1", rows[0])
        self.assertIn("sha256", rows[0])
        self.assertEqual(sum("\tGPL-2.0\t" in row for row in rows[1:]), 89)
        self.assertIn("UNKNOWN; no file-level license/copyright statement", "\n".join(rows))

    def test_module_pruner_keeps_allowlist_and_disables_other_modules(self):
        script = ROOT / "scripts/kernel/prune-mt6990-modules.py"
        with TemporaryDirectory() as temp:
            temp = Path(temp)
            config = temp / "kernel.config"
            allow = temp / "allow.txt"
            output = temp / "disabled.fragment"
            config.write_text("CONFIG_GOOD=m\nCONFIG_EXTRA=m\nCONFIG_OTHER=y\n")
            allow.write_text("GOOD\n")
            result = subprocess.run(
                [sys.executable, str(script), str(config), str(allow), str(output)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("disabled_modules=1", result.stdout)
            self.assertEqual(output.read_text().splitlines()[-1], "# CONFIG_EXTRA is not set")

    def test_module_pruner_rejects_missing_allowlisted_symbol(self):
        script = ROOT / "scripts/kernel/prune-mt6990-modules.py"
        with TemporaryDirectory() as temp:
            temp = Path(temp)
            config = temp / "kernel.config"
            allow = temp / "allow.txt"
            output = temp / "disabled.fragment"
            config.write_text("CONFIG_GOOD=y\n")
            allow.write_text("GOOD\n")
            result = subprocess.run(
                [sys.executable, str(script), str(config), str(allow), str(output)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
