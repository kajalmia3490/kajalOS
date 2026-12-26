"""Phase 11 tests: hardware compatibility docs, i18n/a11y profile, and hw_probe output."""

import pathlib
import sys
import tomllib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import hw_probe  # noqa: E402


class TestPhase11Hardware(unittest.TestCase):
    def test_a11y_and_i18n_profile_defaults(self) -> None:
        cfg = tomllib.loads((REPO_ROOT / "desktop/accessibility-and-i18n.toml").read_text(encoding="utf-8"))
        self.assertEqual(cfg["locale"]["default_lang"], "en_US.UTF-8")
        self.assertGreaterEqual(len(cfg["locale"]["supported_keyboards"]), 5)
        self.assertTrue(cfg["accessibility"]["at_spi_enabled"])
        self.assertTrue(cfg["accessibility"]["keyboard_navigation_required"])

    def test_hardware_compatibility_doc_notes_nvidia_signing_caveat(self) -> None:
        doc = (REPO_ROOT / "documentation/HARDWARE_COMPATIBILITY.md").read_text(encoding="utf-8")
        self.assertIn("module.sig_enforce=1", doc)
        self.assertIn("NVIDIA", doc)
        self.assertIn("bare-metal testing is pending", doc)

    def test_hw_probe_returns_real_non_empty_schema(self) -> None:
        data = hw_probe.probe_hardware()
        self.assertEqual(data["schema_version"], "1.0.0")
        self.assertIn("arch", data)
        self.assertIsInstance(data["drm_cards"], list)


if __name__ == "__main__":
    unittest.main()
