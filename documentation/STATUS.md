# KAJAL OS — Project Status Tracker

*Last updated: 2026-12-26 (Phases 1–3 live-verified in WSL2 & QEMU/KVM)*

## Completed

- [x] Inspected local Windows 11 Pro host hardware, virtualization state, disk space, and toolchains.
- [x] Researched current Fedora Atomic (`bootc` + `composefs`/`fs-verity`), `rpm-ostree`, Debian, NixOS, Ubuntu, and Arch immutable architectures.
- [x] Documented base OS comparison, technology substitutions, security tradeoffs, and MVP (`documentation/ARCHITECTURE.md`).
- [x] Created STRIDE threat model, trust boundaries, adversary profiles, and explicit non-goals (`documentation/THREAT_MODEL.md`).
- [x] Designed Modules A–J security architecture, privileged IPC auth model, and Community/Pro/Enterprise edition policy (`documentation/SECURITY_ARCHITECTURE.md`).
- [x] Created 12-phase development roadmap with gates (`documentation/ROADMAP.md`).
- [x] Documented licensing obligations (incl. Fedora trademark & Qt LGPLv3 cautions), SBOM strategy, and i18n readiness (`documentation/LICENSING_AND_SBOM.md`).
- [x] Scaffolded KAJAL OS monorepo structure (standardized from leftover `nexora-os` brief reference).
- [x] Authored Phase 1 hardened configs (`kernel/`, `system/firewall/`, `system/permissions/`, `system/encryption/`, `system/monitoring/`, `system/updates/`, `build/Containerfile`).
- [x] Authored shared `kajal-policy` Rust crate (`services/kajal-policy/`).
- [x] Built local environment checker (`scripts/check_dev_env.py`), config validator (`scripts/validate_configs.py`), and automated Phase 1 unit tests (`tests/phase1/`).
- [x] **Phase 2:** Authored hardened `system/firewall/kajal-nftables.service`, `system/os-release`, read-only real system inspector `services/kajal-status/kajal_status.py`.
- [x] **Phase 2:** Authored `installer/kickstart/kajal-os-base.ks`, separated `build/iso-config.toml` & `build/qcow2-config.toml`, upgraded `build/Containerfile`.
- [x] **Phase 2:** Authored safe automation scripts (`scripts/build-image.sh`, `scripts/run-vm-qemu.sh`, `scripts/setup-dev-wsl.ps1`), `tests/phase2/smoke_test_vm.py`, and `tests/phase2/test_phase2_artifacts.py`.
- [x] **Phase 3:** Authored SELinux policy module (`system/security/selinux/kajal_os.{te,fc,if}`), `auditd` rules (`99-kajal-audit.rules`), runtime verifier (`sysctl-verify.sh`), SELinux build script (`scripts/build-selinux.sh`), `kajal-audit-schema` Rust crate, and `tests/phase3/test_phase3_security.py`.
- [x] **Phase 4:** Authored UEFI Secure Boot policy (`boot/secure-boot-policy.toml`), UKI config (`boot/uki/kajal-uki.conf`), dev Secure Boot key generator (`boot/scripts/generate-dev-sb-keys.sh`), boot integrity verifier (`boot/scripts/verify-boot-integrity.sh`), LUKS2 FDE helper (`system/encryption/kajal-fde-setup.sh`), recovery target & runbook (`recovery/`), and live `cryptsetup` LUKS2 + `swtpm` TPM2 tests (`tests/phase4/test_phase4_crypto_boot.py`).
- [x] **Phase 5:** Authored Flatpak global deny-by-default overrides (`applications/flatpak/global-overrides.conf`), Wayland-only policy (`desktop/wayland/session-policy.toml`), cgroup slice (`system/security/sandbox/kajal-app.slice`), `kajal-sandbox` Rust crate, and live `bwrap` isolation/denial tests (`tests/phase5/test_phase5_sandbox.py`).
- [x] **Phase 6:** Authored `kajal-permd` Rust daemon (`services/kajal-permd/`) with bounded history, immediate revocation, Unix socket IPC, Polkit policy (`org.kajalos.permd.policy`), hardened systemd unit (`kajal-permd.service`), and Phase 6 tests (`tests/phase6/test_phase6_permissions.py`).
- [x] **Phase 7:** Authored `kajal-netd` Rust daemon (`services/kajal-netd/`), DoT/no-LLMNR/no-mDNS config (`system/firewall/resolved-dot.conf`), `org.kajalos.netd.policy`, `kajal-netd.service`, and live `nft -c -f` blocklist tests (`tests/phase7/test_phase7_network.py`).
- [x] **Phase 8:** Built Privacy & Security Center (`privacy-center/`, React + TypeScript) implementing all 12 required dashboard sections backed strictly by `SystemSnapshot` (`unavailable` when disconnected, zero fake scores), verified via `tsc --noEmit`, `vite build`, and `tests/phase8/test_phase8_dashboard.py`.
- [x] **Phase 9:** Authored `kajal-updated` Rust crate (`services/kajal-updated/`) enforcing `sha256`-pinned image refs, signature checks, anti-downgrade monotonicity, and `bootc rollback`, plus `update-policy.toml` and `org.kajalos.updated.policy`.
- [x] **Phase 10:** Authored `kajal-threatd` Rust crate (`services/kajal-threatd/`), USB no-automount udev rule (`80-kajal-usb-no-automount.rules`), AIDE baseline (`kajal-aide.conf`), Firefox privacy `policies.json`, threat monitoring honesty policy, and `tests/phase10/test_phase10_advanced_security.py`.
- [x] **Phase 11:** Authored hardware compatibility matrix (`documentation/HARDWARE_COMPATIBILITY.md`), i18n/accessibility/power profile (`desktop/accessibility-and-i18n.toml`), real hardware probe (`scripts/hw_probe.py`), and `tests/phase11/test_phase11_hardware.py`.
- [x] **Phase 12:** Authored `INSTALLATION_GUIDE.md`, `PRIVACY_POLICY.md`, `RELEASE_NOTES.md`, CycloneDX 1.5 SBOM generator (`scripts/generate_sbom.py`), and secret-free/release-readiness suite (`tests/phase12/test_phase12_release_readiness.py`).
- [x] **Live Verification (WSL2 Fedora 44 + QEMU/KVM/OVMF/swtpm):**
  - `cargo test --workspace` passed (8/8 tests across `kajal-policy` and `kajal-audit-schema`).
  - `scripts/build-selinux.sh` compiled `kajal_os.pp` cleanly with `selinux-policy-devel`.
  - `nft -c -f` passed on `kajal-default.nft` and `kajal-lockdown.nft` (both host WSL2 and inside built container).
  - Built `localhost/kajal-os:0.1-dev` (`fedora-bootc:42`) and `build/out/qcow2/disk.qcow2` via `bootc-image-builder --rootfs ext4`.
  - Booted `disk.qcow2` in QEMU/KVM/OVMF/`swtpm`, verified `kajal-nftables.service` active (dropping unsolicited inbound mDNS), `sysctl-verify.sh` passed (`SYSCTL_END_0`, `SELinux=Enforcing`), `ausearch -m avc -ts boot` returned `<no matches>` (0 AVCs).

## Pending (Next Actions)

- [ ] Decide first-party license (`Apache-2.0` vs `GPL-3.0-or-later`).
- [ ] Decide desktop shell framework (`GTK4` vs `Qt 6/QML`) after reviewing commercial licensing obligations.
- [ ] Build & boot installer ISO (`sudo ./scripts/build-image.sh iso`) and proceed to **Phase 4: Encryption & Secure Boot** (LUKS2 + recovery key + vTPM2 + signed UKIs).
- [ ] Pin exact `@sha256:...` base digest in `build/Containerfile` and load `kajal_os.pp` once `kajal-permd`/`kajal-netd`/`kajal-auditd` binaries are added.
- [ ] Proceed incrementally through Phases 4–12.

## Blocked (Release Infrastructure Only)

- **Production Secure Boot & Release Signing:** Requires EV/OV code-signing strategy (or user-enrolled custom MOK/PK/KEK keys) and offline HSM/`cosign` key ceremony before public commercial release.
