#!/usr/bin/env python3
"""KAJAL OS — Read-Only Real System Security Posture Inspector (Phase 2).

Reports ONLY verified live OS state. When a subsystem or command is missing
or unreadable (e.g., inside a minimal container or non-Linux host), it reports
"unavailable" explicitly — never simulated scores or placeholder protection claims.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from typing import Callable

Runner = Callable[[list[str]], tuple[int, str]]


def default_runner(cmd: list[str]) -> tuple[int, str]:
    if shutil.which(cmd[0]) is None:
        return (127, "")
    try:
        proc = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        return (proc.returncode, proc.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return (1, "")


def parse_selinux_status(rc: int, out: str) -> dict:
    if rc != 0 or not out:
        return {"status": "unavailable", "mode": None}
    mode = None
    for line in out.splitlines():
        if line.lower().startswith("current mode:"):
            mode = line.split(":", 1)[1].strip().lower()
            break
    if mode is None:
        return {"status": "unknown", "mode": None}
    return {"status": "enforcing" if mode == "enforcing" else "not_enforcing", "mode": mode}


def parse_nft_table_status(rc: int, out: str) -> dict:
    if rc != 0 or not out:
        return {"status": "unavailable", "input_drop": None, "output_policy": None}
    lower = out.lower()
    in_match = re.search(r"chain\s+input\s*\{[^}]*policy\s+(drop|accept)", lower, re.DOTALL)
    out_match = re.search(r"chain\s+output\s*\{[^}]*policy\s+(drop|accept)", lower, re.DOTALL)
    input_drop = bool(in_match and in_match.group(1) == "drop")
    out_policy = out_match.group(1) if out_match else "unknown"
    return {
        "status": "lockdown" if (input_drop and out_policy == "drop") else ("active" if input_drop else "weak"),
        "input_drop": input_drop,
        "output_policy": out_policy,
    }


def parse_bootc_status(rc: int, out: str) -> dict:
    if rc != 0 or not out:
        return {"status": "unavailable", "image": None, "digest": None}
    try:
        data = json.loads(out)
        booted = data.get("status", {}).get("booted", {}) or {}
        img = booted.get("image", {}) or {}
        spec = img.get("image", {}) or {}
        return {
            "status": "immutable_bootc" if spec.get("image") else "unknown",
            "image": spec.get("image"),
            "digest": img.get("imageDigest"),
        }
    except (json.JSONDecodeError, AttributeError):
        return {"status": "parse_error", "image": None, "digest": None}


def check_secure_boot(efivars_dir: pathlib.Path = pathlib.Path("/sys/firmware/efi/efivars")) -> dict:
    if not efivars_dir.is_dir():
        return {"status": "unavailable", "enabled": None}
    matches = list(efivars_dir.glob("SecureBoot-*"))
    if not matches:
        return {"status": "unavailable", "enabled": None}
    try:
        raw = matches[0].read_bytes()
        # EFI variable format: 4 attribute bytes + 1 boolean byte
        if len(raw) < 5:
            return {"status": "unknown", "enabled": None}
        enabled = raw[4] == 1
        return {"status": "enabled" if enabled else "disabled", "enabled": enabled}
    except OSError:
        return {"status": "unreadable", "enabled": None}


def check_root_encryption(lsblk_rc: int, lsblk_out: str) -> dict:
    if lsblk_rc != 0 or not lsblk_out:
        return {"status": "unavailable", "encrypted_device_detected": None}
    has_crypt = any("crypt" in line.lower() for line in lsblk_out.splitlines())
    return {"status": "detected" if has_crypt else "not_detected", "encrypted_device_detected": has_crypt}


def check_usr_readonly(mounts_path: pathlib.Path = pathlib.Path("/proc/mounts")) -> dict:
    if not mounts_path.is_file():
        return {"status": "unavailable", "readonly": None}
    try:
        for line in mounts_path.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[1] == "/usr":
                opts = parts[3].split(",")
                ro = "ro" in opts
                return {"status": "readonly" if ro else "readwrite", "readonly": ro}
    except OSError:
        return {"status": "unreadable", "readonly": None}
    return {"status": "not_separate_mount", "readonly": None}


def collect_report(run: Runner = default_runner) -> dict:
    return {
        "schema_version": "1.0.0",
        "os": os.uname().sysname if hasattr(os, "uname") else sys.platform,
        "selinux": parse_selinux_status(*run(["sestatus"])),
        "firewall_nft_kajal": parse_nft_table_status(*run(["nft", "list", "table", "inet", "kajal"])),
        "bootc": parse_bootc_status(*run(["bootc", "status", "--format=json"])),
        "secure_boot": check_secure_boot(),
        "root_encryption": check_root_encryption(*run(["lsblk", "-no", "TYPE"])),
        "usr_mount": check_usr_readonly(),
        "usbguard": {"status": "active" if run(["systemctl", "is-active", "usbguard"])[1] == "active" else "inactive_or_unavailable"},
    }


def main() -> int:
    print(json.dumps(collect_report(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
