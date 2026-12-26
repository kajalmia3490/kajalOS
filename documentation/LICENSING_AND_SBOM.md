# Open-Source Licensing, SBOM & Internationalization Plan

## 1. Licensing Strategy & Compliance Notes

KAJAL OS combines original first-party code with mature upstream open-source components. Legal review by qualified IP counsel is **required prior to commercial distribution**.

| Component Class | Typical License | Commercial Distribution Obligations |
| --- | --- | --- |
| **KAJAL OS first-party services, configs & docs** (`services/`, `system/`, `scripts/`, `documentation/`) | Recommended: **Apache-2.0** (patent grant + enterprise friendly) or **GPL-3.0-or-later** for strong copyleft (decision pending founder confirmation) | Include `LICENSE`, copyright headers, `NOTICE`, SPDX identifiers |
| **Linux kernel & low-level drivers** | **GPL-2.0-only** | Provide complete corresponding source (CCS) + patches + build instructions for shipped binaries |
| **systemd, Flatpak, NetworkManager, PipeWire** | **LGPL-2.1-or-later / GPL-2.0+** | Preserve license notices, ship source/patches for modified binaries |
| **Qt 6 / QML** *(if selected for Desktop UI)* | **LGPL-3.0 / GPL-3.0 / Commercial** | **Important:** Dynamic linking under LGPL-3.0 requires allowing user relinking (conflicts with locked-down/closed binaries) OR purchasing a Qt commercial license. **GTK4 (LGPL-2.1+)** has fewer commercial-tier constraints. |
| **React + TypeScript dashboard dependencies** | Mostly **MIT / ISC / BSD-3-Clause** | Generate `THIRD_PARTY_NOTICES.txt`; block GPL-incompatible viral licenses via automated audit |
| **Rust crates (`cargo`)** | Mostly **MIT OR Apache-2.0** | Audit via `cargo-deny` (`licenses` + `advisories` + `bans`) on every CI build |
| **Redistribution / Trademarks** | **Fedora Trademark Guidelines** | **Do not ship Fedora branding/trademarks** in a commercial derivative OS; remove `fedora-logos` / `fedora-release` branding and replace with KAJAL OS identity in Phase 2/12 |

## 2. Software Bill of Materials (SBOM) Plan

Every signed KAJAL OS release image will generate and sign:
1. **SPDX JSON** (`kajal-os-<version>.spdx.json`) — compliance & license inventory.
2. **CycloneDX JSON** (`kajal-os-<version>.cdx.json`) — vulnerability/VEX matching (using `syft` on the built OCI image and `cargo-cyclonedx` for Rust services).
3. **OCI Attestation** — attach SBOM & build provenance (SLSA level target) to the registry image via `cosign attest`.
4. **Reproducibility** — pin base image digests (`@sha256:...`), lock `Cargo.lock` and `package-lock.json`, record `SOURCE_DATE_EPOCH`, and publish build recipes publicly.

## 3. Internationalization (i18n) & Accessibility Readiness

- Default locale: `en_US.UTF-8` (English).
- String extraction architecture:
  - Rust daemons: structured error codes + message IDs (never hardcode translated prose inside privileged daemons).
  - Desktop/Dashboard UI: gettext / Fluent / i18next resource catalogs (`en`, extensible to RTL & CJK scripts).
- Installer & settings requirements: multi-layout keyboard (`xkb`), IANA timezone selection, Unicode fonts, screen reader (`Orca` / AT-SPI2), high-contrast theme, full keyboard navigation, `prefers-reduced-motion`.
- Release deliverables required before v1.0 GA: Installation Guide, Security Whitepaper, Privacy Policy (verifying zero hidden telemetry), Third-Party License Archive, SBOM, Release Notes, and Vulnerability Disclosure PGP key.
