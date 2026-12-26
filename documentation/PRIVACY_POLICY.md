# KAJAL OS — Privacy Policy

**Core Principle:** *"Your Computer. Your Data. Your Privacy. Your Control."*

## 1. Zero Hidden Data Collection

- KAJAL OS collects **no hidden telemetry, analytics, crash reports, or usage profiles**.
- Optional telemetry is **disabled by default (`telemetry_default_enabled = false`)** and can only be enabled by explicit user opt-in with transparent disclosure of exact fields.

## 2. Local Security & Audit Data

- Permission history, firewall drop logs, and security events (`kajal-auditd` / `journald`) are stored **strictly locally** on your encrypted disk with restricted permissions (`0600`).
- Local logs are bounded and never transmitted off-device by KAJAL OS.

## 3. Network & Browser Defaults

- DNS-over-TLS (`DNSOverTLS=yes`) is enabled and unauthenticated LAN name-resolution protocols (`LLMNR`, `mDNS`) are disabled in `systemd-resolved`.
- Included browser policy (`firefox-policies.json`) disables browser telemetry/studies and enforces HTTPS-Only mode and strict tracker/fingerprinting protection.

## 4. Contact

Privacy or security inquiries: `security@kajal-os.example` *(replace with production contact prior to public release)*.
