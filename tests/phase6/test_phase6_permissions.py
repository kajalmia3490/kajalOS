"""Phase 6 tests: Polkit policy, kajal-permd systemd hardening, and Rust permission manager invariants."""

import pathlib
import unittest
import xml.etree.ElementTree as ET

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestPhase6Permissions(unittest.TestCase):
    def test_polkit_policy_is_valid_xml_and_restricts_remote_inactive(self) -> None:
        tree = ET.parse(REPO_ROOT / "system/permissions/polkit/org.kajalos.permd.policy")
        root = tree.getroot()
        actions = {a.attrib["id"]: a for a in root.findall("action")}
        self.assertIn("org.kajalos.permd.grant", actions)
        self.assertIn("org.kajalos.permd.revoke", actions)
        self.assertIn("org.kajalos.permd.read-history", actions)

        grant_defs = actions["org.kajalos.permd.grant"].find("defaults")
        self.assertEqual(grant_defs.find("allow_any").text, "no")
        self.assertEqual(grant_defs.find("allow_inactive").text, "no")
        self.assertEqual(grant_defs.find("allow_active").text, "auth_admin_keep")

    def test_permd_systemd_unit_hardening(self) -> None:
        unit = (REPO_ROOT / "system/permissions/kajal-permd.service").read_text(encoding="utf-8")
        for expected in (
            "NoNewPrivileges=yes",
            "ProtectSystem=strict",
            "ProtectHome=yes",
            "RestrictAddressFamilies=AF_UNIX",
            "MemoryDenyWriteExecute=yes",
        ):
            self.assertIn(expected, unit)

    def test_permd_rust_forbids_unsafe_and_shell(self) -> None:
        lib = (REPO_ROOT / "services/kajal-permd/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn("#![forbid(unsafe_code)]", lib)
        self.assertNotIn("sh -c", lib)
        self.assertIn("MAX_IPC_LINE_BYTES", lib)


if __name__ == "__main__":
    unittest.main()
