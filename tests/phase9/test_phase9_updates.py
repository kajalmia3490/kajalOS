"""Phase 9 tests: immutable update policy, Polkit actions, and kajal-updated anti-downgrade invariants."""

import pathlib
import tomllib
import unittest
import xml.etree.ElementTree as ET

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestPhase9ImmutableUpdates(unittest.TestCase):
    def test_update_policy_requires_signatures_pinned_digests_and_no_downgrade(self) -> None:
        cfg = tomllib.loads((REPO_ROOT / "system/updates/update-policy.toml").read_text(encoding="utf-8"))
        u = cfg["updates"]
        self.assertEqual(u["backend"], "bootc")
        self.assertTrue(u["require_signed_images"])
        self.assertTrue(u["require_pinned_sha256_digest"])
        self.assertFalse(u["allow_downgrade"])
        self.assertTrue(cfg["recovery"]["allow_atomic_rollback"])

    def test_updated_polkit_policy_is_valid_and_restricts_remote(self) -> None:
        tree = ET.parse(REPO_ROOT / "system/updates/polkit/org.kajalos.updated.policy")
        actions = {a.attrib["id"]: a for a in tree.getroot().findall("action")}
        self.assertIn("org.kajalos.updated.check", actions)
        self.assertIn("org.kajalos.updated.stage", actions)
        self.assertIn("org.kajalos.updated.rollback", actions)
        for action in actions.values():
            defs = action.find("defaults")
            self.assertEqual(defs.find("allow_any").text, "no")
            self.assertEqual(defs.find("allow_inactive").text, "no")

    def test_kajal_updated_forbids_unsafe(self) -> None:
        src = (REPO_ROOT / "services/kajal-updated/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn("#![forbid(unsafe_code)]", src)
        self.assertIn("DowngradeRejected", src)


if __name__ == "__main__":
    unittest.main()
