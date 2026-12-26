# KAJAL OS — Threat Model

## 1. Security Objectives & Assets

| Asset | Sensitivity | Confidentiality | Integrity | Availability |
| --- | --- | --- | --- | --- |
| User files, credentials, browser profiles, SSH/GPG keys | Critical | LUKS2 at rest; sandbox/DAC at runtime | Authenticated backups | Recovery keys + rollback |
| Disk encryption keys & TPM-sealed secrets | Critical | Never stored in plaintext; RAM zeroized where feasible | PCR binding + signed UKI | Offline recovery passphrase |
| OS root filesystem (`/usr`), kernel, initramfs, bootloader | Critical | Public (integrity matters) | Secure Boot + UKI + `composefs`/`fs-verity` | Atomic A/B rollback |
| Live sensors (camera, mic, screen, clipboard, location) | High | Wayland isolation + portals + PipeWire routing | Kernel/portal mediation | Immediate user revocation |
| Network metadata & traffic | High | WireGuard + DoT/DoH (DNS protection) | Signed updates, TLS, nftables | Lockdown toggle |
| Security & permission audit logs | Medium–High | Local `0600` SQLite / root-owned journal | Append-oriented policy; integrity checks | Bounded rotation |
| Update signing keys (release infrastructure) | Critical | Offline HSM / air-gapped root + rotated `cosign` keys | Multi-party signing, transparency log | Key rotation procedure |

## 2. Adversary Profiles

1. **Opportunistic / commodity malware & malicious apps:** Downloaded Flatpaks, scripts, compromised npm/PyPI packages, browser extensions attempting credential theft, persistence, or silent camera/mic capture.
2. **Malicious web content & phishing:** Browser renderer exploits, drive-by downloads, trackers, malicious clipboard readers.
3. **Hostile local network (public Wi-Fi / LAN):** ARP/DNS spoofing, unsolicited inbound scanning, rogue local services, TLS stripping.
4. **Opportunistic physical attacker (lost/stolen laptop):** Offline disk extraction, booting untrusted USB media, simple evil-maid tampering on unencrypted `/boot`.
5. **BadUSB / rogue peripheral attacker:** Keystroke-injecting USB devices, unauthorized mass storage exfiltration.
6. **Compromised update mirror / supply-chain attacker:** Tampered OCI image, downgraded vulnerable image, compromised transitive dependency.
7. **Malicious or buggy unprivileged local UI process:** Attempting to coerce privileged daemons into running arbitrary commands or bypassing permission prompts.

## 3. Trust Boundaries

```text
[ Firmware / UEFI / TPM 2.0 ]
       │  (Measured Boot / Secure Boot signature verification)
[ Bootloader (systemd-boot) + Signed UKI (Kernel + Initramfs) ]
       │  (dm-crypt/LUKS2 unlock + composefs/fs-verity root verification)
[ Privileged Core: Linux Kernel + SELinux + systemd + Rust Daemons ]
       │  (D-Bus / Unix socket + Polkit auth + strict typed schemas)
[ User Desktop Session: Wayland Compositor + PipeWire + xdg-desktop-portal ]
       │  (Flatpak + bubblewrap namespaces + seccomp + portal mediation)
[ Untrusted Applications & Network / USB Peripherals ]
```

## 4. STRIDE Analysis

| Threat | Category | Primary Mitigation | Residual Risk |
| --- | --- | --- | --- |
| App silently records mic/cam/screen | Information Disclosure | Wayland-only, no raw `/dev/video*` or audio socket by default, `xdg-desktop-portal` + PipeWire mediation, visual indicators | Apps explicitly granted legacy static overrides (`--device=all`) bypass per-session prompting |
| Browser/app reads clipboard in background | Information Disclosure | Wayland focus restriction + `org.freedesktop.portal.Clipboard` | XWayland apps and focused windows can still read clipboard |
| Malicious app persists in `/usr` or `/etc` | Tampering | Read-only `composefs` `/usr`, SELinux enforcing, `fs-verity` verification | Persistence inside user's own `~/.config`/`~/.local` autostart remains possible (monitored in Phase 10) |
| Untrusted UI injects shell commands into daemon | Elevation of Privilege | Strictly typed IPC (no shell-out from user strings), Polkit per-action auth, Rust memory safety | Logic bugs in daemon policy evaluation (mitigated by unit/fuzz tests) |
| Evil-maid modifies kernel/initramfs offline | Tampering | Signed UKIs + UEFI Secure Boot + TPM2 PCR binding (0, 2, 4, 7, 11 depending on UKI policy) | Physical DMA/cold-boot/firmware implants; TPM-only auto-unlock without PIN is weaker against stolen powered-off laptops (see `luks2-tpm2-policy.toml`) |
| Rogue USB HID injects keystrokes | Spoofing / Tampering | USBGuard deny-by-default for newly inserted devices + user approval prompt | Devices plugged in *at boot* or spoofed VID/PID of an already-allowlisted device |
| Compromised mirror serves modified or old OS image | Tampering / Repudiation | `cosign` signature verification + pinned OCI digest + monotonic version/rollback-window checks | Zero-day in upstream Fedora signing or compiler toolchain |
| Unencrypted DNS leaks / inbound LAN exploits | Information Disclosure / DoS | Default-deny `nftables`, DoT/DNSSEC config, optional WireGuard VPN, emergency lockdown | Traffic analysis by ISP/VPN provider; compromised endpoint still leaks traffic |
| Log flooding exhausts disk / hides attack | Denial of Service | Rate-limiting & bounded SQLite/journald retention + separate `/var` quota | Very high-volume kernel events may drop oldest non-critical records |
| False sense of security from "100% safe" UI | Repudiation / Trust | Strict UI honesty policy: show only verified real OS state, never fake scores | User misinterpretation of warnings (mitigated with plain-language explanations) |

## 5. Explicit Non-Goals & Honest Limitations

KAJAL OS explicitly **does not** claim to:
- Provide **complete anonymity** (use Tails or Whonix routed over Tor for high-risk anonymity workloads).
- Protect against **targeted nation-state hardware/firmware implants**, physical cold-boot attacks, or UEFI vendor backdoors.
- Guarantee immunity to **kernel zero-days** or **hypervisor/microVM-class isolation** (Qubes OS uses Xen microVMs for stricter hardware compartmentalization at a higher UX cost).
- Detect **all malware** via signature-based scanning (e.g., ClamAV catches known signatures only).
- Guarantee per-app dynamic permission prompts for **unsandboxed native CLI binaries** run directly by the user outside Flatpak/bubblewrap.
