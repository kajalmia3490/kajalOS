# KAJAL OS — Architecture & Base OS Evaluation

> Note: One section of the initial project brief referenced `nexora-os/` / `NEXORA OS` as a leftover template identifier. This repository standardizes exclusively on **KAJAL OS** (`kajal-os`).

## 1. Requirements Analysis

KAJAL OS must deliver an internationally distributable, commercially viable desktop OS built on mature Linux security components rather than a themed distribution or custom cryptographic primitives:

- Immutable, atomically updated, cryptographically verified root filesystem (`/usr`).
- Mandatory Access Control (MAC) enforcing by default.
- Full Disk Encryption (LUKS2 + dm-crypt) with TPM 2.0 integration and offline recovery keys.
- UEFI Secure Boot with signed boot chain and Unified Kernel Images (UKIs).
- Strict application isolation (Flatpak + bubblewrap + Linux namespaces + seccomp + portals).
- Centralized permission management, firewall (`nftables`), WireGuard VPN, USB policy (`USBGuard`), and honest privacy monitoring backed solely by real OS telemetry.
- Commercially clean licensing & supply-chain readiness (SBOM, signed updates, reproducible build pipeline).

## 2. Base Linux Distribution Comparison

| Criterion | Fedora Atomic (`bootc` + `composefs`) | Fedora Atomic (`rpm-ostree`) | Debian (Immutable wrapper / A/B) | NixOS | Ubuntu Core / Desktop | Arch-based Immutable |
| --- | --- | --- | --- | --- | --- | --- |
| **Immutability model** | Read-only OCI root image with `composefs` + `fs-verity` | Read-only OSTree commit with optional RPM layering | Custom A/B snapshots or overlayfs (less native) | Content-addressed `/nix/store`, declarative generations | Snap-based read-only core / immutable image | Custom A/B image (SteamOS-style) |
| **MAC by default** | **SELinux enforcing** (targeted policy, mature) | **SELinux enforcing** | AppArmor (less fine-grained out of the box) | AppArmor optional; no mature turnkey SELinux desktop | AppArmor (Snap confinement mature) | Typically none by default |
| **Update & supply chain** | **Standard OCI registries**, `cosign`, SBOM via `syft`, atomic rollback | OSTree repos, strong rollback, custom ostree tooling | Apt/dpkg inside image builder; fewer sealed-UKI workflows | Reproducible Nix derivations, strong hashes | Canonical Snap store (centralized trust concerns) | Pacman rolling inside image; QA burden |
| **Hardware & kernel currency** | **Strong** (modern kernel, Wayland, Wi-Fi/GPU, TPM2) | **Strong** | Conservative/older stable kernel (backports needed) | Strong (unstable/stable channels) | Strong | Very strong, lower stability guarantee |
| **Sealed UKI / Secure Boot** | **Active upstream direction** (`bootc` + `systemd-boot` + UKI) | Mature shim + GRUB2; UKI transition in progress | DIY integration | Supported (`lanzaboote`), high complexity | Strong on Core; complex on custom commercial desktop | DIY |
| **Commercial maintainability** | **High** (Docker/Podman CI, RHEL/Fedora upstream security) | High (Red Hat ecosystem) | High (Debian security team) | Medium–Low (steep Nix language barrier for teams/IT) | Medium (licensing/trademark/Snap lock-in) | Low–Medium |
| **Flatpak / desktop UX** | **First-class** | **First-class** | Good | Good, secondary to nixpkgs | Secondary to Snap | Good |

### Verdict: **Fedora Atomic (`bootc`-based OCI architecture)**

Fedora Atomic via `bootc` is selected as the foundation for KAJAL OS v1.0 because it uniquely combines:
1. Enforcing **SELinux** out of the box without building a MAC policy from zero.
2. **OCI container image supply chain** (`Containerfile` → signed image via `cosign` → SBOM via `syft` → atomic host switch & rollback).
3. **`composefs` + `fs-verity`** runtime cryptographic integrity verification of `/usr`.
4. First-class **Flatpak + Wayland + PipeWire + `xdg-desktop-portal`** stack for user apps and dynamic permissions.
5. Strong commercial predictability aligned with Fedora/CentOS/RHEL enterprise security engineering (inspired by proven hardening work such as `secureblue`, while remaining independent and productized).

## 3. Architecture Evaluation & Substitutions

| Brief Suggestion | Selected Technology | Rationale & Security Implications |
| --- | --- | --- |
| Base OS: Fedora Atomic | **Fedora `bootc` (OCI image) + `composefs`/`fs-verity`** | Evolution of `rpm-ostree` using standard OCI registries and container signing. Eliminates host-side RPM drift; slightly newer desktop tooling requires careful VM validation during Phase 2–9. |
| Bootloader: UEFI Secure Boot | **`systemd-boot` + Signed UKIs** (primary), **shim + GRUB2** (fallback compatibility) | UKIs bind kernel + initramfs + cmdline into one signed binary, reducing tampering surface vs mutable configs. Note: `systemd-boot` lacks GRUB's built-in scripting attack surface; legacy UEFI systems may require shim enrollment. |
| Kernel security: SELinux | **SELinux Enforcing** + kernel hardening kargs/sysctl + optional **`hardened_malloc`** | Defense in depth. Caveat: `hardened_malloc` and strict `unprivileged_userns` / `ptrace` settings can break Electron/JIT apps or container tools; must be scoped and tested per workload (never silently disabled). |
| Sandbox: Flatpak + bwrap + seccomp | **Retained** + **Wayland-only session** (X11 removed by default) | Eliminates X11 global keylogging and screen-scraping flaws. Apps needing X11 run via isolated XWayland only when explicitly opted in. |
| Firewall: `nftables` | **Direct `nftables` policy managed by Rust daemon** (evaluating `firewalld` conflict) | Running `nftables` directly provides clean atomic table replacement (`nft -f`) and deterministic lockdown rules without conflicting managers. Disable `firewalld` if `kajal-netd` owns `table inet kajal`, OR manage strictly via `firewalld` policies — never allow two competing writers. |
| Desktop UI: Qt/QML or suitable framework | **Wayland compositor (KDE Plasma/KWin or COSMIC evaluation) + Qt 6/QML or GTK4 for core OS shell** | Decision deferred to Phase 8 prototype after licensing audit: **Qt 6** offers LGPLv3/GPLv3 vs commercial licensing obligations (see `LICENSING_AND_SBOM.md`). **GTK4** (LGPLv2.1+) avoids Qt commercial-tier friction. |
| Dashboard: React + TypeScript | **React + TypeScript served in sandboxed native shell (Tauri/WebKitGTK or local desktop app) with NO listening TCP port** | Must communicate solely over an authenticated Unix domain socket / D-Bus bridge mediated by a Rust daemon. Never expose an unauthenticated localhost HTTP admin API. Evaluate WebKitGTK CVE exposure before production freeze. |
| Privileged services: Rust | **Rust workspace (`services/`) + Polkit + D-Bus/Unix sockets** | Memory safety for privileged parsing and policy enforcement. C retained strictly where Linux/PAM/libseccomp/eBPF bindings demand it. |
| Local DB: SQLite | **SQLite (WAL mode, strict 0600 permissions, encrypted at rest via LUKS2)** | Avoids separate DB daemon attack surface. Retention limits & purge controls prevent unbounded event logs. |

## 4. Monorepo Structure & Modifications

```text
kajalOS/
├── boot/             # Secure Boot, UKI, systemd-boot, key enrollment & recovery specs
├── kernel/           # Kernel cmdline args (kargs.d), sysctl hardening, modprobe blacklists
├── system/
│   ├── security/     # SELinux notes, hardened_malloc, audit baseline
│   ├── permissions/  # Centralized JSON Schema + default deny-by-default policy
│   ├── firewall/     # nftables default-deny and emergency lockdown rulesets
│   ├── encryption/   # LUKS2 + Argon2id + TPM2 PCR binding specification
│   ├── monitoring/   # USBGuard baseline rules, integrity monitoring notes
│   └── updates/      # cosign image verification policy & atomic update policy
├── services/         # Rust workspace (kajal-policy shared crate; daemons added in Phases 3–10)
├── desktop/          # Wayland session, compositor lockdown, portal configuration
├── privacy-center/   # Privacy Dashboard UI (real backend data only; Phase 8)
├── security-center/  # Network/Threat/Integrity UI (Phase 8)
├── applications/     # Flatpak defaults, hardened browser policies, credential storage
├── installer/        # bootc-image-builder / Anaconda kickstart + LUKS2 install layout
├── recovery/         # Recovery boot target, offline key recovery runbooks
├── packages/         # Custom RPM specs and pinned upstream manifests
├── build/            # Fedora bootc Containerfile & disk-image.toml
├── tests/            # Automated policy/invariant tests (Phase 1) + VM/QEMU tests (Phase 2+)
├── documentation/    # Architecture, threat model, security arch, roadmap, licensing, status
└── scripts/          # Dev env checker, config validator, future build/VM scripts
```

**Modifications from suggested layout:**
- Renamed root from template `nexora-os/` to `kajalOS/` (`kajal-os`).
- Consolidated Phase 1 shared Rust policy types in `services/kajal-policy/` so all future daemons (`kajal-permd`, `kajal-netd`, `kajal-auditd`) share identical validated fail-closed types.
- Kept `privacy-center/` and `security-center/` free of mock UI code until real privileged backend IPC exists (Phase 8).

## 5. Minimum Viable OS (MVP — Milestone v0.1)

The first bootable, testable KAJAL OS MVP includes **only verifiable core security**:
1. Bootable Fedora `bootc` x86_64 image tested inside QEMU/KVM with OVMF (UEFI + vTPM).
2. Read-only `/usr` with `composefs` and SELinux **Enforcing**.
3. LUKS2 encrypted root/home partition created at install time with offline recovery key.
4. Default-deny `nftables` firewall + emergency network lockdown CLI (`kajal-lockdown`).
5. Baseline kernel hardening (`sysctl.d`, `kargs.d`, `modprobe.d`) verified not to break boot or Flatpak.
6. Wayland desktop session with Flatpak + `xdg-desktop-portal` active and tested sandbox denial proofs.
7. CLI status inspector outputting real encryption, SELinux, firewall, and image digest state.

Advanced threat monitoring, fleet MDM, and the full React/TS dashboard follow strictly after MVP validation.
