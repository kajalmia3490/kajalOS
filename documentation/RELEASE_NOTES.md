# KAJAL OS — Release Notes (`v0.1.0-alpha`)

## Highlights

- **Immutable Fedora Atomic (`bootc`) Foundation:** Built and booted inside QEMU/KVM + OVMF + `swtpm` with SELinux `Enforcing` and zero boot AVC denials.
- **Hardened Kernel & Firewall:** `kargs.d`, `sysctl.d`, legacy module blacklists, and `kajal-nftables.service` default-deny firewall active at boot.
- **Memory-Safe Rust Security Workspace (`#![forbid(unsafe_code)]`):**
  - `kajal-policy`, `kajal-audit-schema`, `kajal-sandbox`, `kajal-permd`, `kajal-netd`, `kajal-updated`, `kajal-threatd`.
- **Encryption & Sandboxing:** Live-verified `cryptsetup` LUKS2 (`argon2id`, 512-bit), `swtpm` TPM 2.0 PCR reads, and `bubblewrap` namespace/FS/network isolation.
- **Privacy & Security Center:** React + TypeScript 12-section dashboard showing real state only (`unavailable` when disconnected — zero fake scores).

## Known Pre-GA Gaps (Honest Status)

- Base `Containerfile` image tag must be pinned to an immutable `@sha256:...` digest before production release.
- Bare-metal hardware compatibility lab testing (Intel/AMD/NVIDIA/Wi-Fi) and physical Secure Boot shim/EV signing ceremony are required prior to commercial GA.
- Installer ISO end-to-end LUKS2 root installation test remains to be run in QEMU.
