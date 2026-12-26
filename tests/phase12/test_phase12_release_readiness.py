"""Phase 12 tests: international release documentation, CycloneDX SBOM generation, and secret-free repo scan."""

import pathlib
import re
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import generate_sbom  # noqa: E402


class TestPhase12ReleaseReadiness(unittest.TestCase):
    def test_all_release_docs_exist_and_non_empty(self) -> None:
        required_docs = [
            "README.md",
            "SECURITY.md",
            "CONTRIBUTING.md",
            "documentation/ARCHITECTURE.md",
            "documentation/THREAT_MODEL.md",
            "documentation/SECURITY_ARCHITECTURE.md",
            "documentation/ROADMAP.md",
            "documentation/DEV_ENVIRONMENT.md",
            "documentation/LICENSING_AND_SBOM.md",
            "documentation/HARDWARE_COMPATIBILITY.md",
            "documentation/INSTALLATION_GUIDE.md",
            "documentation/PRIVACY_POLICY.md",
            "documentation/RELEASE_NOTES.md",
            "documentation/STATUS.md",
        ]
        for rel in required_docs:
            p = REPO_ROOT / rel
            self.assertTrue(p.is_file(), f"Missing release doc: {rel}")
            self.assertGreater(p.stat().st_size, 200, f"Release doc unexpectedly short: {rel}")

    def test_cyclonedx_sbom_contains_all_rust_crates_and_privacy_center(self) -> None:
        bom = generate_sbom.generate_sbom(None)
        self.assertEqual(bom["bomFormat"], "CycloneDX")
        self.assertEqual(bom["specVersion"], "1.5")
        names = {c["name"] for c in bom["components"]}
        for expected in (
            "kajal-policy",
            "kajal-audit-schema",
            "kajal-sandbox",
            "kajal-permd",
            "kajal-netd",
            "kajal-updated",
            "kajal-threatd",
            "kajal-privacy-center",
        ):
            self.assertIn(expected, names)

    def test_repo_contains_no_committed_private_keys_or_password_hashes(self) -> None:
        scan_dirs = ("boot", "kernel", "system", "services", "desktop", "applications", "installer", "recovery", "build", "scripts", "privacy-center/src")
        for rel_dir in scan_dirs:
            base = REPO_ROOT / rel_dir
            if not base.exists():
                continue
            for path in base.rglob("*"):
                if not path.is_file() or "target" in path.parts or "out" in path.parts or "node_modules" in path.parts:
                    continue
                if path.suffix in {".png", ".jpg", ".qcow2", ".iso", ".pp"}:
                    continue
                text = path.read_text(encoding="utf-8", errors="ignore")
                self.assertNotIn("BEGIN PRIVATE KEY", text, f"Private key found in {path}")
                self.assertNotIn("BEGIN RSA PRIVATE KEY", text, f"RSA private key found in {path}")
                self.assertNotRegex(text, re.compile(r"\$6\$[A-Za-z0-9./]{8,}"), f"Password hash found in {path}")


if __name__ == "__main__":
    unittest.main()
