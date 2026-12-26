#!/usr/bin/env python3
"""KAJAL OS — Phase 2 QEMU Serial Console Smoke Test Verifier.

Parses a captured QEMU serial log (`build/out/serial.log`) after booting the built
QCOW2 or ISO inside an isolated VM. Reports pass/fail strictly from observed output.
"""

from __future__ import annotations

import pathlib
import re
import sys

DEFAULT_LOG = pathlib.Path(__file__).resolve().parent.parent.parent / "build" / "out" / "serial.log"

FATAL_PATTERNS = [
    ("kernel_panic", re.compile(r"Kernel panic\s*-", re.IGNORECASE)),
    ("emergency_mode", re.compile(r"You are in emergency mode", re.IGNORECASE)),
    ("nftables_unit_failed", re.compile(r"Failed to start.*kajal-nftables", re.IGNORECASE)),
    ("selinux_disabled", re.compile(r"SELinux:\s*Disabled", re.IGNORECASE)),
]

REQUIRED_PATTERNS = [
    ("os_identity_present", re.compile(r"KAJAL OS", re.IGNORECASE)),
    ("login_prompt_reached", re.compile(r"\blogin:", re.MULTILINE)),
]


def evaluate_serial_log(text: str) -> dict:
    failures: list[str] = []
    checks: dict[str, bool] = {}

    for name, pattern in FATAL_PATTERNS:
        hit = bool(pattern.search(text))
        checks[f"no_{name}"] = not hit
        if hit:
            failures.append(f"Detected fatal marker: {name}")

    for name, pattern in REQUIRED_PATTERNS:
        hit = bool(pattern.search(text))
        checks[name] = hit
        if not hit:
            failures.append(f"Missing required boot marker: {name}")

    return {"passed": len(failures) == 0, "checks": checks, "failures": failures}


def main() -> int:
    log_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_LOG
    if not log_path.is_file():
        print(f"SKIPPED: Serial log not found ({log_path}). Build and boot VM in Phase 2 first.")
        return 2
    result = evaluate_serial_log(log_path.read_text(encoding="utf-8", errors="replace"))
    for k, ok in result["checks"].items():
        print(f"[{'PASS' if ok else 'FAIL'}] {k}")
    for msg in result["failures"]:
        print(f"  - {msg}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
