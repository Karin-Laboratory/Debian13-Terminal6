# SPDX-License-Identifier: MIT
"""Guard host-only MT6990 build candidate boundaries."""
from hashlib import sha256
from pathlib import Path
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

    def test_manifest_keeps_external_inputs_outside_repository(self):
        manifest = (ROOT / "kernel/SOURCE-MANIFEST.tsv").read_text()
        self.assertIn("4f24ec8183c5495a312ec5f1109164d7b770a770", manifest)
        self.assertIn("Transient build input only", manifest)
        self.assertIn("redistribution review pending", manifest)


if __name__ == "__main__":
    unittest.main()
