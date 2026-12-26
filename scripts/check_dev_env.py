#!/usr/bin/env python3
"""Read-only development environment & toolchain readiness checker for KAJAL OS."""

import json
import os
import platform
import shutil
import sys

REQUIRED_FOR_PHASE_1 = ["git", "python"]
REQUIRED_FOR_PHASE_2_PLUS = [
    "rustc",
    "cargo",
    "podman",
    "qemu-system-x86_64",
    "nft",
    "flatpak",
]
OPTIONAL_HELPERS = ["docker", "wsl", "gcc", "clang", "node", "npm", "choco", "winget"]


def check_tool(name: str) -> dict:
    path = shutil.which(name)
    return {"tool": name, "available": path is not None, "path": path}


def main() -> int:
    report = {
        "os": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "cwd": os.getcwd(),
        "phase1_tools": [check_tool(t) for t in REQUIRED_FOR_PHASE_1],
        "phase2_plus_tools": [check_tool(t) for t in REQUIRED_FOR_PHASE_2_PLUS],
        "optional_tools": [check_tool(t) for t in OPTIONAL_HELPERS],
    }

    phase1_ready = all(item["available"] for item in report["phase1_tools"])
    phase2_ready = all(item["available"] for item in report["phase2_plus_tools"])

    report["summary"] = {
        "phase1_ready": phase1_ready,
        "phase2_build_and_vm_ready": phase2_ready,
    }

    print(json.dumps(report, indent=2))
    return 0 if phase1_ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
