"""Phase 1 tests verifying KAJAL OS repository structure and security invariants."""

import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_configs  # noqa: E402


class TestArchitectureInvariants(unittest.TestCase):
    def test_required_directories_exist(self) -> None:
        required = [
            "boot",
            "kernel",
            "system/security",
            "system/permissions",
            "system/firewall",
            "system/encryption",
            "system/monitoring",
            "system/updates",
            "services/kajal-policy/src",
            "desktop",
            "privacy-center",
            "security-center",
            "applications",
            "installer",
            "recovery",
            "packages",
            "build",
            "tests",
            "documentation",
            "scripts",
        ]
        for rel in required:
            self.assertTrue((REPO_ROOT / rel).is_dir(), f"Missing directory: {rel}")

    def test_required_documentation_exists(self) -> None:
        docs = [
            "README.md",
            "SECURITY.md",
            "CONTRIBUTING.md",
            "documentation/ARCHITECTURE.md",
            "documentation/THREAT_MODEL.md",
            "documentation/SECURITY_ARCHITECTURE.md",
            "documentation/ROADMAP.md",
            "documentation/DEV_ENVIRONMENT.md",
            "documentation/LICENSING_AND_SBOM.md",
            "documentation/STATUS.md",
        ]
        for rel in docs:
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing doc: {rel}")
            self.assertGreater(path.stat().st_size, 100, f"Doc too small/empty: {rel}")

    def test_rust_policy_forbids_unsafe(self) -> None:
        src = (REPO_ROOT / "services/kajal-policy/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn("#![forbid(unsafe_code)]", src)
        self.assertNotIn("Command::new", src)

    def test_all_config_validators_pass(self) -> None:
        for fn in (
            validate_configs.validate_permissions,
            validate_configs.validate_sysctl,
            validate_configs.validate_kargs,
            validate_configs.validate_firewall,
            validate_configs.validate_encryption,
            validate_configs.validate_updates_and_usb,
            validate_configs.validate_containerfile,
        ):
            self.assertEqual(fn(), [], f"{fn.__name__} reported errors")


if __name__ == "__main__":
    unittest.main()
