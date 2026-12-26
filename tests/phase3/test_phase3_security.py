"""Phase 3 tests validating SELinux policy, auditd rules, and Rust audit schema."""

import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestPhase3SecurityFoundations(unittest.TestCase):
    def test_selinux_policy_confines_kajal_daemons_without_permissive(self) -> None:
        te = (REPO_ROOT / "system/security/selinux/kajal_os.te").read_text(encoding="utf-8")
        fc = (REPO_ROOT / "system/security/selinux/kajal_os.fc").read_text(encoding="utf-8")
        self.assertIn("policy_module(kajal_os,", te)
        for domain in ("kajal_permd_t", "kajal_netd_t", "kajal_auditd_t", "kajal_config_t", "kajal_data_t"):
            self.assertIn(domain, te)
        for label in ("kajal_permd_exec_t", "kajal_netd_exec_t", "kajal_auditd_exec_t", "kajal_config_t", "kajal_data_t"):
            self.assertIn(label, fc)
        self.assertNotRegex(te, re.compile(r"^\s*permissive\s+", re.MULTILINE))
        self.assertNotRegex(te, re.compile(r"^\s*unconfined_domain\(", re.MULTILINE))

    def test_auditd_rules_cover_policies_modules_and_privesc(self) -> None:
        rules = (REPO_ROOT / "system/security/auditd/99-kajal-audit.rules").read_text(encoding="utf-8")
        for expected in (
            "-w /etc/kajal-os/ -p wa",
            "-w /etc/selinux/ -p wa",
            "-w /etc/containers/policy.json -p wa",
            "init_module,finit_module,delete_module",
            "-w /usr/bin/pkexec -p x",
        ):
            self.assertIn(expected, rules)

    def test_rust_audit_schema_forbids_unsafe_and_checks_log_injection(self) -> None:
        src = (REPO_ROOT / "services/kajal-audit-schema/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn("#![forbid(unsafe_code)]", src)
        self.assertIn("ControlCharacterNotAllowed", src)
        self.assertNotIn("Command::new", src)

    def test_containerfile_installs_phase3_audit_and_selinux_files(self) -> None:
        cf = (REPO_ROOT / "build/Containerfile").read_text(encoding="utf-8")
        self.assertIn("99-kajal-audit.rules", cf)
        self.assertIn("/usr/share/kajal-os/selinux/", cf)
        self.assertIn("sysctl-verify.sh", cf)


if __name__ == "__main__":
    unittest.main()
