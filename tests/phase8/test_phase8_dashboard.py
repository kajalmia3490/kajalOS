"""Phase 8 tests: Privacy Center 12-section coverage, strict real-state policy, and Vite build output."""

import pathlib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestPhase8PrivacyCenter(unittest.TestCase):
    def test_all_twelve_dashboard_sections_exist(self) -> None:
        app = (REPO_ROOT / "privacy-center/src/App.tsx").read_text(encoding="utf-8")
        required_labels = [
            "1. Security Overview",
            "2. Application Permissions",
            "3. Network Activity",
            "4. Camera Activity",
            "5. Microphone Activity",
            "6. File Access History",
            "7. Encryption Status",
            "8. Firewall Status",
            "9. System Integrity",
            "10. Security Events",
            "11. Privacy Settings",
            "12. Security Recommendations",
            "13. Customization Studio",
        ]
        for label in required_labels:
            self.assertIn(label, app)

    def test_customization_panel_uses_allowlist_and_no_token_persistence(self) -> None:
        pr_ts = (REPO_ROOT / "privacy-center/src/githubPr.ts").read_text(encoding="utf-8")
        panel = (REPO_ROOT / "privacy-center/src/CustomizationPanel.tsx").read_text(encoding="utf-8")
        self.assertIn("ALLOWED_CUSTOM_FILES", pr_ts)
        self.assertIn("isAllowedCustomFile", pr_ts)
        self.assertNotIn("localStorage.setItem", pr_ts)
        self.assertNotIn("localStorage.setItem", panel)
        self.assertNotIn("sessionStorage.setItem", panel)
        self.assertNotIn("ghp_", pr_ts)

    def test_no_fake_security_scores_or_mock_data(self) -> None:
        for rel in ("privacy-center/src/App.tsx", "privacy-center/src/types.ts", "privacy-center/src/recommendations.ts"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("98%", text)
            self.assertNotIn("100% Protected", text)
            self.assertNotIn("Math.random", text)

    def test_unconnected_snapshot_defaults_to_unavailable_and_telemetry_off(self) -> None:
        types_ts = (REPO_ROOT / "privacy-center/src/types.ts").read_text(encoding="utf-8")
        self.assertIn("bridgeConnected: false", types_ts)
        self.assertIn("telemetryOptIn: false", types_ts)
        self.assertIn('selinux: { status: "unavailable"', types_ts)


if __name__ == "__main__":
    unittest.main()
