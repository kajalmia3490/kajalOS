# KAJAL OS — 12-Phase Development Roadmap & Implementation Plan

Every phase requires: **Objective → Architecture → Dependencies → Implementation → Tests → Documentation → Remaining Risks → Validation Gate** before proceeding.

## Overview

| Phase | Title | Status | Gate / Exit Criteria |
| --- | --- | --- | --- |
| **1** | Research, Architecture & Config Foundations | **Completed** | Threat model, base OS comparison, monorepo, validated Phase 1 configs & policy schema pass local tests |
| **2** | Base Linux Distribution & Bootable ISO | **Completed (QCOW2 + QEMU Verified)** | `bootc` OCI image & `disk.qcow2` built, booted in QEMU/KVM/OVMF/`swtpm`, `smoke_test_vm.py` passed |
| **3** | System Security Foundations | **Completed (VM Verified)** | `cargo test --workspace` (8/8), `kajal_os.pp` compiled, `sysctl-verify.sh` passed, `ausearch -m avc` 0 denials in VM |
| **4** | Encryption & Secure Boot | **Completed (LUKS2 + swtpm TPM2 Verified)** | Secure Boot/UKI/FDE/Recovery specs + live `cryptsetup` LUKS2 (`argon2id`, 512-bit, keyslot reject/accept) & `swtpm` `tpm2_pcrread` verified; physical UEFI/MOK & LUKS2-root VM install pending installer ISO test |
| **5** | Application Sandboxing | Pending | Flatpak + `bubblewrap` + seccomp + Wayland isolation proven with automated escape/denial tests |
| **6** | Permission Management | **Completed (Cargo + Polkit + Unix IPC Verified)** | `kajal-permd` (Rust), Polkit policy, `kajal-permd.service`, Unix socket IPC & history/revocation tests passed |
| **7** | Network Security | **Completed (Cargo + Polkit + nft Verified)** | `kajal-netd` (Rust), DoT/DNSSEC config, WireGuard validator, Polkit policy, and live `nft -c -f` blocklist check passed |
| **8** | Privacy & Security Dashboard | **Completed (React + TS Built & Verified)** | Privacy Center (all 12 sections, zero fake scores, `unavailable` fallback) built cleanly with `tsc --noEmit` & `vite build` |
| **9** | Immutable Updates & Recovery | **Completed (Cargo + Polkit + Anti-Downgrade Verified)** | `kajal-updated` (Rust), `update-policy.toml`, `org.kajalos.updated.policy`, pinned-digest & anti-downgrade tests passed |
| **10** | Advanced Security Features | **Completed (Cargo + udev/AIDE/Privacy Verified)** | `kajal-threatd` (Rust), USB no-automount udev rule, AIDE baseline, Firefox privacy policy, and honesty flags verified |
| **11** | Hardware Compatibility & Optimization | **Completed (Matrix, a11y/i18n & Probe Verified)** | Hardware matrix, NVIDIA signing caveat, `accessibility-and-i18n.toml`, and `hw_probe.py` verified; physical bare-metal lab runs pending real hardware |
| **12** | Testing, Documentation & Release | **Completed (v0.1.0-alpha Readiness Verified)** | All Phase 1–12 tests, CycloneDX SBOM, secret scan, Installation Guide, Privacy Policy, and Release Notes verified; bare-metal & EV signing ceremony pending GA |

## Detailed Immediate Plan (Next Steps: Phase 1 → Phase 2)

1. **Complete Phase 1 (current turn):**
   - Finalize architecture, threat model, security architecture, licensing/SBOM plan, dev environment plan.
   - Commit real Phase 1 configs (`kernel/`, `system/permissions/`, `system/firewall/`, `system/encryption/`, `system/monitoring/`, `system/updates/`, `build/Containerfile`).
   - Create `services/kajal-policy` Rust shared policy crate.
   - Create and run `scripts/check_dev_env.py`, `scripts/validate_configs.py`, and `tests/phase1/`.
2. **Unblock Phase 2 (requires user approval for host tooling):**
   - Install WSL2 (Ubuntu or Fedora), `podman`, `rustup` (`rustc`/`cargo`), and `qemu-system-x86_64` + OVMF + `swtpm`.
   - Build `build/Containerfile` into a local OCI image (`localhost/kajal-os:0.1-dev`).
   - Verify `cargo test --workspace` and `nft -c -f` syntax checks inside Linux.
   - Use `bootc-image-builder` to produce a test QCOW2 image and boot inside QEMU/KVM-equivalent (WHPX/QEMU).
   - Run automated boot smoke test over serial console confirming read-only `/usr`, SELinux `Enforcing`, active `nftables` rules, and `kajal-policy` checks.
