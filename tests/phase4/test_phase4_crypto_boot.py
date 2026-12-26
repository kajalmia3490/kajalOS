"""Phase 4 tests: Secure Boot policy, FDE safety guards, live LUKS2 & swtpm TPM2 verification."""

import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import tomllib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestPhase4StaticInvariants(unittest.TestCase):
    def test_secure_boot_policy_requires_uki_and_tpm2(self) -> None:
        cfg = tomllib.loads((REPO_ROOT / "boot/secure-boot-policy.toml").read_text(encoding="utf-8"))
        self.assertTrue(cfg["secure_boot"]["required"])
        self.assertFalse(cfg["secure_boot"]["allow_unsigned_boot_components"])
        self.assertTrue(cfg["secure_boot"]["uki_required"])
        self.assertEqual(cfg["measured_boot"]["pcr_bank"], "sha256")
        self.assertEqual(cfg["measured_boot"]["expected_pcrs"], [0, 2, 4, 7, 11])

    def test_uki_config_enforces_hardened_cmdline_and_no_repo_keys(self) -> None:
        uki = (REPO_ROOT / "boot/uki/kajal-uki.conf").read_text(encoding="utf-8")
        self.assertIn("lockdown=integrity", uki)
        self.assertIn("module.sig_enforce=1", uki)
        self.assertNotIn("BEGIN PRIVATE KEY", uki)

    def test_fde_setup_script_blocks_physical_disks_and_never_writes_plaintext_key(self) -> None:
        fde = (REPO_ROOT / "system/encryption/kajal-fde-setup.sh").read_text(encoding="utf-8")
        self.assertIn("--allow-vm-device", fde)
        self.assertIn("/dev/sd*", fde)
        self.assertIn("/dev/nvme*", fde)
        self.assertIn("--pbkdf argon2id", fde)
        self.assertIn("unset RECOVERY_KEY", fde)

    def test_recovery_artifacts_exist(self) -> None:
        self.assertTrue((REPO_ROOT / "recovery/kajal-recovery.target").is_file())
        runbook = (REPO_ROOT / "recovery/RECOVERY_RUNBOOK.md").read_text(encoding="utf-8")
        self.assertIn("cryptsetup open", runbook)
        self.assertIn("bootc rollback", runbook)


@unittest.skipUnless(
    os.name == "posix" and shutil.which("cryptsetup") is not None,
    "Requires Linux with cryptsetup installed",
)
class TestPhase4LiveLuks2(unittest.TestCase):
    def test_ephemeral_luks2_argon2id_format_and_keyslot_verification(self) -> None:
        with tempfile.TemporaryDirectory(prefix="kajal-luks2-") as tmp:
            img = pathlib.Path(tmp) / "ephemeral-luks2.img"
            with open(img, "wb") as f:
                f.truncate(64 * 1024 * 1024)

            good_key = b"KajalTestRecoveryKey-256bit-Entropy-0123456789"
            bad_key = b"WrongPassphraseAttempt"

            fmt = subprocess.run(
                [
                    "cryptsetup",
                    "luksFormat",
                    "--type",
                    "luks2",
                    "--cipher",
                    "aes-xts-plain64",
                    "--key-size",
                    "512",
                    "--hash",
                    "sha512",
                    "--pbkdf",
                    "argon2id",
                    "--pbkdf-memory",
                    "65536",
                    "--pbkdf-parallel",
                    "2",
                    "--pbkdf-force-iterations",
                    "4",
                    "--batch-mode",
                    "--key-file",
                    "-",
                    str(img),
                ],
                input=good_key,
                capture_output=True,
                check=False,
            )
            self.assertEqual(fmt.returncode, 0, fmt.stderr.decode("utf-8", "replace"))

            dump = subprocess.run(
                ["cryptsetup", "luksDump", str(img)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Version:       \t2", dump.stdout)
            self.assertIn("argon2id", dump.stdout)
            self.assertIn("512 bits", dump.stdout)

            bad = subprocess.run(
                ["cryptsetup", "open", "--test-passphrase", "--key-file", "-", str(img)],
                input=bad_key,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(bad.returncode, 0, "Wrong passphrase MUST fail")

            ok = subprocess.run(
                ["cryptsetup", "open", "--test-passphrase", "--key-file", "-", str(img)],
                input=good_key,
                capture_output=True,
                check=False,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr.decode("utf-8", "replace"))


@unittest.skipUnless(
    os.name == "posix"
    and shutil.which("swtpm") is not None
    and shutil.which("tpm2_startup") is not None
    and shutil.which("tpm2_pcrread") is not None,
    "Requires Linux with swtpm and tpm2-tools installed",
)
class TestPhase4LiveSwtpm(unittest.TestCase):
    def test_swtpm_tpm2_startup_and_pcrread_sha256(self) -> None:
        import socket

        with socket.socket() as s1:
            s1.bind(("127.0.0.1", 0))
            cmd_port = s1.getsockname()[1]
            # tpm2-tools swtpm TCTI always connects to control channel at cmd_port + 1
            ctrl_port = cmd_port + 1

        with tempfile.TemporaryDirectory(prefix="kajal-swtpm-") as tmp:
            proc = subprocess.Popen(
                [
                    "swtpm",
                    "socket",
                    "--tpm2",
                    "--tpmstate",
                    f"dir={tmp}",
                    "--server",
                    f"type=tcp,port={cmd_port}",
                    "--ctrl",
                    f"type=tcp,port={ctrl_port}",
                    "--flags",
                    "not-need-init",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                tcti = f"swtpm:host=127.0.0.1,port={cmd_port}"
                for _ in range(30):
                    st = subprocess.run(
                        ["tpm2_startup", "-c", "-T", tcti],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if st.returncode == 0:
                        break
                    time.sleep(0.1)
                self.assertEqual(st.returncode, 0, st.stderr)
                pcr = subprocess.run(
                    ["tpm2_pcrread", "-T", tcti, "sha256:0,2,4,7,11"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(pcr.returncode, 0, pcr.stderr)
                self.assertIn("sha256:", pcr.stdout)
                for idx in ("0 ", "2 ", "4 ", "7 ", "11"):
                    self.assertIn(idx, pcr.stdout)
            finally:
                proc.terminate()
                proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
