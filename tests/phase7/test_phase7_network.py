"""Phase 7 tests: DoT config, netd Polkit policy, kajal-netd invariants, and live nft blocklist syntax."""

import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestPhase7NetworkSecurity(unittest.TestCase):
    def test_resolved_dot_enables_dot_and_disables_llmnr_mdns(self) -> None:
        cfg = (REPO_ROOT / "system/firewall/resolved-dot.conf").read_text(encoding="utf-8")
        self.assertIn("DNSOverTLS=yes", cfg)
        self.assertIn("LLMNR=no", cfg)
        self.assertIn("MulticastDNS=no", cfg)

    def test_netd_polkit_policy_is_valid_and_restricts_remote(self) -> None:
        tree = ET.parse(REPO_ROOT / "system/firewall/polkit/org.kajalos.netd.policy")
        actions = {a.attrib["id"]: a for a in tree.getroot().findall("action")}
        self.assertIn("org.kajalos.netd.lockdown", actions)
        self.assertIn("org.kajalos.netd.modify-rules", actions)
        self.assertIn("org.kajalos.netd.wireguard", actions)
        for action in actions.values():
            defs = action.find("defaults")
            self.assertEqual(defs.find("allow_any").text, "no")
            self.assertEqual(defs.find("allow_inactive").text, "no")

    def test_netd_rust_forbids_unsafe_and_shell(self) -> None:
        src = (REPO_ROOT / "services/kajal-netd/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn("#![forbid(unsafe_code)]", src)
        self.assertNotIn("sh -c", src)

    @unittest.skipUnless(
        os.name == "posix" and shutil.which("nft") is not None,
        "Requires Linux with nftables (nft) installed",
    )
    def test_live_nft_validates_generated_blocklist_syntax(self) -> None:
        sample = (
            "table inet kajal_blocklist\n"
            "delete table inet kajal_blocklist\n"
            "table inet kajal_blocklist {\n"
            "  chain output_block {\n"
            "    type filter hook output priority -10; policy accept;\n"
            "    ip daddr { 198.51.100.42 } drop\n"
            "    ip6 daddr { 2001:db8::1 } drop\n"
            "  }\n"
            "}\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".nft", delete=False) as tf:
            tf.write(sample)
            path = tf.name
        try:
            res = subprocess.run(["nft", "-c", "-f", path], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
