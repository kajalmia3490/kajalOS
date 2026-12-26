"""Unit tests for KAJAL OS permission policy schema & no-ambient-allow guarantees."""

import json
import pathlib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestPolicySchema(unittest.TestCase):
    def setUp(self) -> None:
        self.schema = json.loads((REPO_ROOT / "system/permissions/schema.json").read_text(encoding="utf-8"))
        self.policy = json.loads((REPO_ROOT / "system/permissions/default-policy.json").read_text(encoding="utf-8"))

    def test_schema_locks_default_decision_to_deny(self) -> None:
        self.assertEqual(self.schema["properties"]["default_decision"]["const"], "deny")
        self.assertFalse(self.schema["additionalProperties"])

    def test_all_nine_permissions_declared_with_honesty_notes(self) -> None:
        expected = {
            "camera",
            "microphone",
            "location",
            "filesystem",
            "network",
            "bluetooth",
            "usb",
            "screen_recording",
            "clipboard",
        }
        self.assertEqual(set(self.policy["permissions"].keys()), expected)
        for perm, meta in self.policy["permissions"].items():
            self.assertIn(meta["default_mode"], {"deny", "ask_every_time"}, f"{perm} must not default to allow")
            self.assertTrue(meta.get("honesty_note"), f"{perm} should document enforcement honesty note")

    def test_no_fake_preinstalled_app_grants(self) -> None:
        self.assertEqual(self.policy["applications"], [])


if __name__ == "__main__":
    unittest.main()
