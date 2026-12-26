# KAJAL OS — Security Architecture & Commercial Editions

## 1. Defense-in-Depth Stack

1. **Hardware & Boot Layer:** UEFI Secure Boot → `systemd-boot` → signed UKI → TPM 2.0 PCR measurements.
2. **Storage Layer:** LUKS2 (`aes-xts-plain64`, 512-bit key, `argon2id` KDF) with offline recovery key; optional TPM2 + PIN unlock.
3. **Filesystem Integrity:** Immutable `/usr` via `bootc` + `composefs` backed by kernel `fs-verity`.
4. **Kernel & MAC:** SELinux Enforcing, `sysctl` hardening, kernel lockdown policy, legacy module blacklists.
5. **Memory Safety:** Rust for all new KAJAL OS system services; optional scoped `hardened_malloc` for supported workloads.
6. **Application Sandbox:** Flatpak + `bubblewrap` namespaces + seccomp-bpf + Wayland-only isolation + `xdg-desktop-portal`.
7. **Network Layer:** Default-deny `nftables` (`table inet kajal`), WireGuard integration, DNS-over-TLS, emergency lockdown.
8. **Hardware Peripheral Layer:** `USBGuard` deny-by-default for new USB peripherals, restricted automount.

## 2. Privileged IPC Security Model

```text
Unprivileged UI (Privacy Center / Security Center / CLI)
        │  D-Bus system bus or mode 0660 Unix domain socket (peercred UID/GID checked)
        ▼
Polkit Authorization Check (action-specific, never blanket "allow all")
        │  (e.g., org.kajalos.firewall.modify, org.kajalos.usb.allow)
        ▼
Narrowly Scoped Rust Daemon (systemd hardened: ProtectSystem=strict, NoNewPrivileges=yes,
                             CapabilityBoundingSet=minimal, PrivateTmp=yes, RestrictSUIDSGID=yes)
        │  Strict typed validation — ZERO shell execution of user-supplied strings
        ▼
Kernel / Native Primitive (nftables netlink, Flatpak/portal API, USBGuard IPC, LUKS2/cryptsetup)
```

Every privileged operation:
- Validates payload structure, lengths, enum variants, and numeric bounds.
- Fails closed on error, parse failure, or missing authorization.
- Logs the action, caller identity (UID/app-id), timestamp, and outcome locally.
- Never stores secrets or encryption keys in plaintext files, environment variables, or logs.

## 3. Core Module Specifications (Modules A–J)

| Module | Implementation Strategy | Honest Feasibility / Enforcement Note |
| --- | --- | --- |
| **A. Secure Boot Manager** | UEFI Secure Boot + `systemd-boot` + signed UKIs + `tpm2-tss`PCR monitoring + dedicated recovery boot entry | Requires user enrollment of custom KAJAL OS keys (or Microsoft UEFI CA-signed shim for turnkey commercial boot — requires EV code signing & shim review). |
| **B. Full Disk Encryption** | LUKS2 + `dm-crypt` + `argon2id` + mandatory offline recovery key printed/exported once at install; optional `systemd-cryptenroll` TPM2+PIN | TPM2-only passwordless unlock lowers physical-theft resistance vs TPM2+PIN or passphrase-only. Default recommendation: passphrase or TPM2+PIN. |
| **C. Application Sandbox Manager** | Flatpak + `bubblewrap` + namespaces + seccomp + cgroups v2 (`MemoryMax`, `CPUQuota`, `TasksMax`) | Manages real Flatpak overrides & systemd scopes. Does not reinvent bubblewrap. |
| **D. Permission Management** | Unified `kajal-policy` model (`allow`, `deny`, `ask_every_time`, `temporary` with expiry) mapping to `xdg-desktop-portal`, PipeWire, Flatpak overrides, `nftables`/cgroup UID/net_cls, Bluetooth/BlueZ, USBGuard | **Important honesty:** "Ask every time" and "temporary" work cleanly for portal-mediated resources (camera, screen recording, file picker) and daemon-mediated policies (USB, Bluetooth). For raw unsandboxed apps or static Flatpak sockets, enforcement falls back to binary allow/deny or sandbox revocation (kill/restart). |
| **E. Network Security Center** | `nftables` (`table inet kajal`), `systemd-resolved` DNS-over-TLS + DNSSEC option, WireGuard via `NetworkManager`/`wg`, `conntrack`/eBPF or `nft` log monitoring | Per-app network restriction works deterministically for Flatpak/systemd-cgroup apps; arbitrary shell sub-processes inherit cgroup policy. No anonymity claim. |
| **F. Privacy Dashboard** | 12 required views backed strictly by live system queries (`cryptsetup status`, `sestatus`, `nft list ruleset`, `pipewire`/portal state, `usbguard list-devices`, `bootc status`, SQLite audit store) | **Zero fake scores.** If a sensor/metric source is unavailable or unconfigured, the UI explicitly displays `Unavailable / Not Configured`. |
| **G. Immutable System Management** | `bootc` + `composefs` + `cosign` verification policy + A/B atomic rollback + recovery target | Requires signed OCI registry infrastructure for production updates. |
| **H. Threat & Vulnerability Monitoring** | `auditd`/journald watcher, OS advisory/SBOM matcher (`syft` + `grype`/`trivy` or OSV feed against deployed image SBOM), AIDE/`fs-verity` checks, optional ClamAV integration | Clearly labels ClamAV as signature-based (cannot detect all malware/zero-days). |
| **I. USB & Device Security** | `USBGuard` daemon + udev rules disabling automatic mounting of removable block devices by default | First-boot wizard MUST preserve keyboard/mouse availability so users cannot lock themselves out. |
| **J. Privacy Tools** | Hardened Firefox/LibreWolf/Chromium Flatpak policies (no telemetry, tracker blocking), KeePassXC/`org.freedesktop.secrets` (KWallet/GNOME Keyring/libsecret), encrypted backups (`restic`/`borg` over user destination), `kajal-lockdown` kill switch, opt-in-only telemetry (off by default) | Telemetry defaults to **strictly disabled**; opt-in requires explicit consent listing exact payload fields. |

## 4. Commercial Editions Policy

**Non-negotiable invariant:** *Community Edition security is NEVER artificially weakened to upsell paid tiers.*

| Capability | Community (Free / OSS) | Professional | Enterprise |
| --- | --- | --- | --- |
| Immutable OS, Secure Boot, UKIs, SELinux, LUKS2+TPM2 | Included | Included | Included |
| Flatpak sandboxing, Permissions, USBGuard, `nftables`, WireGuard | Included | Included | Included |
| Privacy Dashboard, Lockdown Switch, Encrypted Backup | Included | Included | Included |
| Automated compliance PDF/JSON reports & scheduled policy audits | — | Included | Included |
| Enhanced snapshot/backup orchestration & multi-profile workflows | — | Included | Included |
| Centralized MDM / fleet policy distribution & drift alerting | — | — | Included |
| RBAC admin console, SIEM export (Syslog/OTLP), commercial SLA | — | — | Included |
