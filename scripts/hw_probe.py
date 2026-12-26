#!/usr/bin/env python3
"""KAJAL OS — Real Hardware & Performance Readiness Probe (Phase 11).

Inspects ONLY actual hardware/OS attributes (CPU, RAM, TPM 2.0, EFI, DRM GPUs,
systemd-analyze boot time). Reports 'unavailable' cleanly when absent.
"""

from __future__ import annotations

import json
import os
import pathlib
import platform
import shutil
import subprocess


def read_mem_gib() -> float | None:
    meminfo = pathlib.Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("MemTotal:"):
            kib = int(line.split()[1])
            return round(kib / (1024 * 1024), 2)
    return None


def probe_hardware() -> dict:
    drm = pathlib.Path("/sys/class/drm")
    gpus = sorted(p.name for p in drm.glob("card[0-9]*")) if drm.is_dir() else []

    net = pathlib.Path("/sys/class/net")
    nics = sorted(p.name for p in net.iterdir()) if net.is_dir() else []

    boot_time = "unavailable"
    if shutil.which("systemd-analyze"):
        res = subprocess.run(["systemd-analyze", "time"], capture_output=True, text=True, check=False)
        if res.returncode == 0 and res.stdout.strip():
            boot_time = res.stdout.strip().splitlines()[0]

    return {
        "schema_version": "1.0.0",
        "arch": platform.machine(),
        "cpu_count": os.cpu_count(),
        "mem_gib": read_mem_gib(),
        "efi_present": pathlib.Path("/sys/firmware/efi").is_dir(),
        "tpm2_rm_present": pathlib.Path("/dev/tpmrm0").exists(),
        "drm_cards": gpus,
        "network_interfaces": nics,
        "systemd_boot_time": boot_time,
    }


def main() -> int:
    print(json.dumps(probe_hardware(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
