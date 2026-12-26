"""Phase 10 tests: USB no-automount udev, AIDE baseline, Firefox privacy policy, and threat monitoring."""

import json
import pathlib
import tomllib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestPhase10AdvancedSecurity(unittest.TestCase):
    def test_udev_disables_usb_storage_automount(self) -> None:
        rule = (REPO_ROOT / "system/monitoring/udev/80-kajal-usb-no-automount.rules").read_text(encoding="utf-8")
        self.assertIn('ENV{ID_BUS}=="usb"', rule)
        self.assertIn('ENV{UDISKS_AUTO}="0"', rule)

    def test_aide_covers_kajal_policies(self) -> None:
        aide = (REPO_ROOT / "system/monitoring/aide/kajal-aide.conf").read_text(encoding="utf-8")
        self.assertIn("/etc/kajal-os/", aide)
        self.assertIn("/etc/containers/policy.json", aide)
        self.assertIn("sha512", aide)

    def test_threat_policy_honesty_and_telemetry_off(self) -> None:
        pol = tomllib.loads((REPO_ROOT / "system/monitoring/threat-monitoring-policy.toml").read_text(encoding="utf-8"))
        self.assertFalse(pol["malware_scanning"]["signature_scanner_detects_all_malware"])
        self.assertFalse(pol["privacy_tools"]["telemetry_default_enabled"])
        self.assertTrue(pol["usb_security"]["disable_usb_storage_automount"])

    def test_firefox_policies_disable_telemetry_and_enforce_https(self) -> None:
        pol = json.loads((REPO_ROOT / "applications/browser/firefox-policies.json").read_text(encoding="utf-8"))["policies"]
        self.assertTrue(pol["DisableTelemetry"])
        self.assertEqual(pol["HttpsOnlyMode"], "force_enabled")
        self.assertTrue(pol["EnableTrackingProtection"]["Value"])

    def test_kajal_threatd_forbids_unsafe(self) -> None:
        src = (REPO_ROOT / "services/kajal-threatd/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn("#![forbid(unsafe_code)]", src)


if __name__ == "__main__":
    unittest.main()
