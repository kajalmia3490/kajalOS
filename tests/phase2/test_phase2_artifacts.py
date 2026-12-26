"""Phase 2 tests validating build pipeline configs, security posture inspector, and VM smoke verifier."""

import pathlib
import re
import sys
import tomllib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "services" / "kajal-status"))
sys.path.insert(0, str(REPO_ROOT / "tests" / "phase2"))

import kajal_status  # noqa: E402
import smoke_test_vm  # noqa: E402


class TestPhase2BuildArtifacts(unittest.TestCase):
    def test_iso_config_does_not_combine_user_and_kickstart(self) -> None:
        iso_cfg = tomllib.loads((REPO_ROOT / "build" / "iso-config.toml").read_text(encoding="utf-8"))
        cust = iso_cfg.get("customizations", {})
        self.assertIn("kickstart", cust.get("installer", {}))
        self.assertNotIn("user", cust, "bootc-image-builder forbids combining user and kickstart for ISO")

    def test_qcow2_config_contains_no_real_password_hash(self) -> None:
        text = (REPO_ROOT / "build" / "qcow2-config.toml").read_text(encoding="utf-8")
        self.assertNotRegex(text, r"\$6\$[A-Za-z0-9./]{8,}")
        self.assertNotIn("ssh-rsa AAAA", text)
        self.assertNotIn("ssh-ed25519 AAAA", text)

    def test_kickstart_enforces_selinux_luks2_and_locks_root(self) -> None:
        ks = (REPO_ROOT / "installer" / "kickstart" / "kajal-os-base.ks").read_text(encoding="utf-8")
        self.assertIn("selinux --enforcing", ks)
        self.assertIn("rootpw --lock", ks)
        self.assertIn("--luks-version=luks2", ks)
        self.assertIn("--pbkdf=argon2id", ks)
        self.assertIn("--disabled=sshd,firewalld", ks)
        self.assertNotIn("--plaintext", ks)

    def test_nftables_systemd_unit_is_hardened_and_ordered_before_network(self) -> None:
        unit = (REPO_ROOT / "system" / "firewall" / "kajal-nftables.service").read_text(encoding="utf-8")
        for expected in (
            "Before=network-pre.target",
            "Conflicts=shutdown.target firewalld.service",
            "CapabilityBoundingSet=CAP_NET_ADMIN",
            "ProtectSystem=strict",
            "ProtectHome=yes",
            "PrivateDevices=yes",
            "MemoryDenyWriteExecute=yes",
        ):
            self.assertIn(expected, unit)

    def test_qemu_launcher_blocks_raw_host_disks(self) -> None:
        script = (REPO_ROOT / "scripts" / "run-vm-qemu.sh").read_text(encoding="utf-8")
        self.assertIn("/dev/*", script)
        self.assertIn("PhysicalDrive", script)
        self.assertIn("REFUSED:", script)

    def test_containerfile_enables_kajal_nftables_and_disables_sshd(self) -> None:
        cf = (REPO_ROOT / "build" / "Containerfile").read_text(encoding="utf-8")
        self.assertIn("systemctl enable kajal-nftables.service", cf)
        self.assertIn("systemctl disable sshd.service", cf)
        self.assertIn("COPY system/os-release /usr/lib/os-release", cf)
        self.assertIn("COPY services/kajal-status/kajal_status.py /usr/bin/kajal-status", cf)
        self.assertIn("grep -q '^SELINUX=enforcing' /etc/selinux/config", cf)

    def test_no_raw_host_disk_targets_in_build_or_installer(self) -> None:
        for rel in (
            "build/iso-config.toml",
            "build/qcow2-config.toml",
            "installer/kickstart/kajal-os-base.ks",
            "scripts/build-image.sh",
        ):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertNotRegex(text, re.compile(r"/dev/(sd[a-z]|nvme\d+n\d+)"), f"Unsafe raw disk ref in {rel}")


class TestKajalStatusParsers(unittest.TestCase):
    def test_missing_tools_report_unavailable_never_fake_ok(self) -> None:
        report = kajal_status.collect_report(run=lambda cmd: (127, ""))
        self.assertEqual(report["selinux"]["status"], "unavailable")
        self.assertEqual(report["firewall_nft_kajal"]["status"], "unavailable")
        self.assertEqual(report["bootc"]["status"], "unavailable")
        self.assertEqual(report["root_encryption"]["status"], "unavailable")

    def test_selinux_enforcing_and_permissive_parsing(self) -> None:
        self.assertEqual(
            kajal_status.parse_selinux_status(0, "SELinux status: enabled\nCurrent mode: enforcing\n")["status"],
            "enforcing",
        )
        self.assertEqual(
            kajal_status.parse_selinux_status(0, "SELinux status: enabled\nCurrent mode: permissive\n")["status"],
            "not_enforcing",
        )

    def test_nft_status_active_vs_lockdown_vs_weak(self) -> None:
        default_out = "chain input { type filter hook input priority 0; policy drop; }\nchain output { policy accept; }"
        lockdown_out = "chain input { type filter hook input priority 0; policy drop; }\nchain output { type filter hook output priority 0; policy drop; }"
        weak_out = "chain input { type filter hook input priority 0; policy accept; }"
        self.assertEqual(kajal_status.parse_nft_table_status(0, default_out)["status"], "active")
        self.assertEqual(kajal_status.parse_nft_table_status(0, lockdown_out)["status"], "lockdown")
        self.assertEqual(kajal_status.parse_nft_table_status(0, weak_out)["status"], "weak")


class TestSmokeTestVerifier(unittest.TestCase):
    def test_healthy_boot_transcript_passes(self) -> None:
        log = "Booting KAJAL OS 0.1.0-alpha...\n[  OK  ] Started KAJAL OS Default-Deny nftables Firewall Policy.\nkajalos login: \n"
        result = smoke_test_vm.evaluate_serial_log(log)
        self.assertTrue(result["passed"])

    def test_panic_or_disabled_selinux_fails(self) -> None:
        log = "KAJAL OS\nSELinux: Disabled\nKernel panic - not syncing\nlogin: \n"
        result = smoke_test_vm.evaluate_serial_log(log)
        self.assertFalse(result["passed"])
        self.assertFalse(result["checks"]["no_kernel_panic"])
        self.assertFalse(result["checks"]["no_selinux_disabled"])


if __name__ == "__main__":
    unittest.main()
