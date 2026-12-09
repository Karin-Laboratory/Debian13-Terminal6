# SPDX-License-Identifier: MIT
"""Static contract checks for the optional generic SGMII PHY consumer."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "kernel/patches/0003-mtk-ethernet-generic-serdes-phy.patch"
DTS = ROOT / "kernel/mt6990-air-terminal-6-ethernet-test.dts"


class SgmiiGenericPhyLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = PATCH.read_text()
        cls.dts = DTS.read_text()

    def test_optional_phy_is_acquired_at_mac_probe_and_errors_propagate(self):
        self.assertIn('devm_of_phy_optional_get(eth->dev, np, "serdes")', self.patch)
        self.assertIn('if (IS_ERR(mac->serdes))', self.patch)
        self.assertIn('err = PTR_ERR(mac->serdes);', self.patch)
        self.assertIn('goto free_netdev;', self.patch)

    def test_open_orders_init_power_and_dma_and_rolls_back_failures(self):
        open_hunk = self.patch.split('static int mtk_open(struct net_device *dev)', 1)[1]
        self.assertLess(open_hunk.index('err = phy_init(mac->serdes);'),
                        open_hunk.index('err = phy_power_on(mac->serdes);'))
        self.assertLess(open_hunk.index('phy_power_on(mac->serdes);'),
                        open_hunk.index('err = mtk_start_dma(eth);'))
        self.assertIn('phy_exit(mac->serdes);\n+\t\t\tgoto err_disconnect_phy;', open_hunk)
        self.assertIn('phy_power_off(mac->serdes);\n+\t\t\t\tphy_exit(mac->serdes);', open_hunk)
        self.assertIn('err_disconnect_phy:\n+\tphylink_disconnect_phy(mac->phylink);', open_hunk)

    def test_stop_releases_initialized_phy_and_mode_uses_phylink_iface(self):
        self.assertIn('phy_power_off(mac->serdes);', self.patch)
        self.assertIn('phy_exit(mac->serdes);', self.patch)
        self.assertIn('phy_set_mode_ext(mac->serdes, PHY_MODE_ETHERNET, iface)', self.patch)
        self.assertIn('PHY_INTERFACE_MODE_SGMII', self.patch)
        self.assertIn('phy_interface_mode_is_8023z(iface)', self.patch)

    def test_test_dts_binds_consumer_to_gmac_not_sgmiisys(self):
        self.assertIn('&gmac1 {', self.dts)
        self.assertIn('phys = <&air6_sgmii_phy1>;', self.dts)
        self.assertIn('phy-names = "serdes";', self.dts)
        sys_block = self.dts.split('&sgmiisys1 {', 1)[1].split('};', 1)[0]
        self.assertNotIn('phys =', sys_block)

    def test_patch_contains_no_soc_register_write_shortcuts(self):
        for forbidden in ('writel(', 'regmap_write(', 'ioremap('):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.patch)


if __name__ == "__main__":
    unittest.main()
