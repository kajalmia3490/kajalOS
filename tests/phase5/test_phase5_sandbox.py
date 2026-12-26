"""Phase 5 tests: Flatpak global overrides, Wayland-only policy, Rust sandbox manager, and live bwrap isolation."""

import os
import pathlib
import shutil
import subprocess
import tomllib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestPhase5StaticInvariants(unittest.TestCase):
    def test_flatpak_global_overrides_deny_x11_pulseaudio_and_host_fs(self) -> None:
        cfg = (REPO_ROOT / "applications/flatpak/global-overrides.conf").read_text(encoding="utf-8")
        for denied in ("!network;", "!x11;", "!fallback-x11;", "!pulseaudio;", "!all;", "!host;", "!home;"):
            self.assertIn(denied, cfg)
        self.assertIn("wayland;", cfg)
        self.assertIn("org.freedesktop.portal.*=talk", cfg)

    def test_wayland_session_policy_disables_x11(self) -> None:
        pol = tomllib.loads((REPO_ROOT / "desktop/wayland/session-policy.toml").read_text(encoding="utf-8"))
        self.assertTrue(pol["session"]["wayland_only"])
        self.assertFalse(pol["session"]["enable_x11_session"])
        self.assertFalse(pol["session"]["enable_xwayland_by_default"])

    def test_cgroup_slice_sets_memory_and_tasks_limits(self) -> None:
        sl = (REPO_ROOT / "system/security/sandbox/kajal-app.slice").read_text(encoding="utf-8")
        self.assertIn("MemoryMax=", sl)
        self.assertIn("TasksMax=", sl)

    def test_rust_kajal_sandbox_forbids_unsafe(self) -> None:
        src = (REPO_ROOT / "services/kajal-sandbox/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn("#![forbid(unsafe_code)]", src)
        self.assertNotIn("Command::new", src)


@unittest.skipUnless(
    os.name == "posix" and shutil.which("bwrap") is not None,
    "Requires Linux with bubblewrap (bwrap) installed",
)
class TestPhase5LiveBubblewrapIsolation(unittest.TestCase):
    def _run_in_sandbox(self, shell_cmd: str) -> subprocess.CompletedProcess:
        cmd = [
            "bwrap",
            "--unshare-user",
            "--unshare-pid",
            "--unshare-ipc",
            "--unshare-uts",
            "--unshare-net",
            "--die-with-parent",
            "--new-session",
            "--ro-bind",
            "/usr",
            "/usr",
            "--symlink",
            "usr/lib64",
            "/lib64",
            "--symlink",
            "usr/lib",
            "/lib",
            "--symlink",
            "usr/bin",
            "/bin",
            "--proc",
            "/proc",
            "--dev",
            "/dev",
            "--tmpfs",
            "/tmp",
            "/bin/sh",
            "-c",
            shell_cmd,
        ]
        return subprocess.run(cmd, capture_output=True, text=True, check=False)

    def test_sandbox_cannot_read_host_shadow_or_home(self) -> None:
        res = self._run_in_sandbox("test ! -e /etc/shadow && test ! -e /home")
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_sandbox_cannot_modify_readonly_usr(self) -> None:
        res = self._run_in_sandbox("touch /usr/kajal_escape_test 2>&1")
        self.assertNotEqual(res.returncode, 0, "Writing to /usr inside sandbox MUST fail")

    def test_sandbox_isolates_pid_namespace(self) -> None:
        res = self._run_in_sandbox("echo $$")
        self.assertEqual(res.returncode, 0, res.stderr)
        sandbox_pid = int(res.stdout.strip())
        self.assertLessEqual(sandbox_pid, 3, f"Expected isolated namespace PID <= 3, saw {sandbox_pid}")

    def test_sandbox_isolates_network_namespace(self) -> None:
        res = self._run_in_sandbox("ls /sys/class/net 2>/dev/null || cat /proc/net/dev")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("eth0", res.stdout)
        self.assertNotIn("enp", res.stdout)


if __name__ == "__main__":
    unittest.main()
