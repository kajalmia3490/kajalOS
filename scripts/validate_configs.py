#!/usr/bin/env python3
"""Strict Phase 1 validator for KAJAL OS configuration files & security invariants."""

import json
import pathlib
import re
import sys
import tomllib

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

REQUIRED_PERMISSIONS = {
    "camera",
    "microphone",
    "location",
    "filesystem",
    "network",
    "bluetooth",
    "usb",
    "screen_recording",
    "clipboard",
}


def validate_permissions() -> list[str]:
    errors: list[str] = []
    schema_path = REPO_ROOT / "system" / "permissions" / "schema.json"
    policy_path = REPO_ROOT / "system" / "permissions" / "default-policy.json"

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    policy = json.loads(policy_path.read_text(encoding="utf-8"))

    if schema.get("properties", {}).get("default_decision", {}).get("const") != "deny":
        errors.append("schema.json default_decision must be locked to 'deny'")
    if policy.get("default_decision") != "deny":
        errors.append("default-policy.json default_decision must be 'deny'")
    if policy.get("schema_version") != "1.0.0":
        errors.append("default-policy.json schema_version must be '1.0.0'")

    perms = policy.get("permissions", {})
    missing = REQUIRED_PERMISSIONS - set(perms.keys())
    extra = set(perms.keys()) - REQUIRED_PERMISSIONS
    if missing:
        errors.append(f"default-policy.json missing permissions: {sorted(missing)}")
    if extra:
        errors.append(f"default-policy.json unexpected permissions: {sorted(extra)}")

    for name, cfg in perms.items():
        if cfg.get("default_mode") == "allow":
            errors.append(f"Permission '{name}' must NOT default to 'allow'")
        if not cfg.get("enforcement_backing"):
            errors.append(f"Permission '{name}' must declare enforcement_backing")
        max_tmp = cfg.get("max_temporary_seconds")
        if not isinstance(max_tmp, int) or max_tmp < 0 or max_tmp > 86400:
            errors.append(f"Permission '{name}' has invalid max_temporary_seconds: {max_tmp}")
        if not cfg.get("supports_temporary") and max_tmp != 0:
            errors.append(f"Permission '{name}' does not support temporary grants but has non-zero max_temporary_seconds")

    if policy.get("applications") != []:
        errors.append("default-policy.json must not ship pre-granted applications")
    return errors


def validate_sysctl() -> list[str]:
    errors: list[str] = []
    path = REPO_ROOT / "kernel" / "sysctl.d" / "99-kajal-hardening.conf"
    parsed: dict[str, str] = {}
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            errors.append(f"sysctl line {lineno} missing '=': {raw}")
            continue
        key, value = [p.strip() for p in line.split("=", 1)]
        if key == "kernel.unprivileged_userns_clone":
            errors.append("Do not use Debian-only kernel.unprivileged_userns_clone in Fedora baseline")
        parsed[key] = value

    expected = {
        "kernel.kptr_restrict": "2",
        "kernel.dmesg_restrict": "1",
        "kernel.kexec_load_disabled": "1",
        "kernel.unprivileged_bpf_disabled": "1",
        "fs.suid_dumpable": "0",
        "fs.protected_hardlinks": "1",
        "fs.protected_symlinks": "1",
        "net.ipv4.tcp_syncookies": "1",
        "net.ipv4.conf.all.rp_filter": "1",
    }
    for k, v in expected.items():
        if parsed.get(k) != v:
            errors.append(f"sysctl {k} expected '{v}', got '{parsed.get(k)}'")
    return errors


def validate_kargs() -> list[str]:
    errors: list[str] = []
    path = REPO_ROOT / "kernel" / "kargs.d" / "00-kajal-hardening.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    kargs = data.get("kargs", [])
    if not isinstance(kargs, list) or not kargs:
        return ["kargs.d must contain a non-empty 'kargs' list"]
    for required in ("init_on_alloc=1", "init_on_free=1", "slab_nomerge", "pti=on", "module.sig_enforce=1"):
        if required not in kargs:
            errors.append(f"Missing required kernel hardening argument: {required}")
    if any(arg.startswith("selinux=0") or arg == "enforcing=0" for arg in kargs):
        errors.append("kargs must NEVER disable SELinux")
    return errors


def validate_firewall() -> list[str]:
    errors: list[str] = []
    default_nft = (REPO_ROOT / "system" / "firewall" / "kajal-default.nft").read_text(encoding="utf-8")
    lockdown_nft = (REPO_ROOT / "system" / "firewall" / "kajal-lockdown.nft").read_text(encoding="utf-8")

    for name, content in [("kajal-default.nft", default_nft), ("kajal-lockdown.nft", lockdown_nft)]:
        if not re.search(r"chain input\s*\{[^}]*policy drop;", content, re.DOTALL):
            errors.append(f"{name}: input chain must use policy drop")
        if not re.search(r"chain forward\s*\{[^}]*policy drop;", content, re.DOTALL):
            errors.append(f"{name}: forward chain must use policy drop")
        if "flush ruleset" in content:
            errors.append(f"{name}: avoid destructive global 'flush ruleset'; replace only table inet kajal")

    if not re.search(r"chain output\s*\{[^}]*policy drop;", lockdown_nft, re.DOTALL):
        errors.append("kajal-lockdown.nft: output chain must use policy drop for kill switch")
    return errors


def validate_encryption() -> list[str]:
    errors: list[str] = []
    path = REPO_ROOT / "system" / "encryption" / "luks2-tpm2-policy.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    luks = data.get("luks2", {})
    rec = data.get("recovery", {})
    tpm = data.get("tpm2", {})

    if luks.get("format") != "luks2":
        errors.append("encryption format must be luks2")
    if luks.get("kdf") != "argon2id":
        errors.append("encryption KDF must be argon2id")
    if luks.get("key_size_bits", 0) < 512:
        errors.append("LUKS2 aes-xts-plain64 key_size_bits must be >= 512 (2x256-bit)")
    if rec.get("store_recovery_key_plaintext_on_disk") is not False:
        errors.append("recovery key must NEVER be stored in plaintext on disk")
    if rec.get("require_offline_recovery_key") is not True:
        errors.append("offline recovery key must be required")
    if tpm.get("require_pin") is not True:
        errors.append("default TPM2 unlock policy must require PIN")
    return errors


def validate_updates_and_usb() -> list[str]:
    errors: list[str] = []
    cosign = json.loads((REPO_ROOT / "system" / "updates" / "cosign-policy.json").read_text(encoding="utf-8"))
    defaults = cosign.get("default", [])
    if defaults != [{"type": "reject"}]:
        errors.append("cosign-policy.json default transport policy must reject unsigned images")

    usb = (REPO_ROOT / "system" / "monitoring" / "usbguard-rules.conf").read_text(encoding="utf-8")
    non_comments = [ln.strip() for ln in usb.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not non_comments or non_comments[-1] != "reject":
        errors.append("usbguard-rules.conf must end with a catch-all 'reject' rule")
    return errors


def validate_containerfile() -> list[str]:
    errors: list[str] = []
    cf = (REPO_ROOT / "build" / "Containerfile").read_text(encoding="utf-8")
    if "setenforce 0" in cf or "SELINUX=disabled" in cf or "SELINUX=permissive" in cf:
        errors.append("Containerfile must NEVER disable or weaken SELinux")
    if "cosign-policy.json /etc/containers/policy.json" not in cf:
        errors.append("Containerfile must install cosign-policy.json into /etc/containers/policy.json")
    return errors


def main() -> int:
    checks = [
        ("permissions", validate_permissions),
        ("sysctl", validate_sysctl),
        ("kargs", validate_kargs),
        ("firewall", validate_firewall),
        ("encryption", validate_encryption),
        ("updates_and_usb", validate_updates_and_usb),
        ("containerfile", validate_containerfile),
    ]
    all_errors: list[str] = []
    for name, fn in checks:
        errs = fn()
        status = "PASS" if not errs else "FAIL"
        print(f"[{status}] {name}")
        for err in errs:
            print(f"  - {err}")
            all_errors.append(f"{name}: {err}")

    if all_errors:
        print(f"\nValidation FAILED with {len(all_errors)} error(s).")
        return 1
    print("\nAll Phase 1 configuration validations PASSED (static checks; Linux runtime/nft/boot tests pending Phase 2+).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
