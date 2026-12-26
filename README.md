# KAJAL OS

> *"Your Computer. Your Data. Your Privacy. Your Control."*

**KAJAL OS** is a privacy-first, security-focused desktop operating system built on an immutable, Fedora Atomic (`bootc`) Linux architecture, designed for international commercial distribution across Community, Professional, and Enterprise editions.

> **Project Status:** Phase 1 — Research, Architecture, Threat Model & Hardened Configuration Foundations.
> Host builds (bootable ISOs, Rust daemons, QEMU verification) are **not yet built** because the current development workstation is Windows 11 without WSL2/Podman/Rust/QEMU installed. See [documentation/STATUS.md](documentation/STATUS.md) and [documentation/DEV_ENVIRONMENT.md](documentation/DEV_ENVIRONMENT.md).

## Core Principles

- **Least privilege & deny-by-default** across applications, devices, and network traffic.
- **Immutable verified OS core** (`bootc` + `composefs`/`fs-verity` + SELinux enforcing).
- **Mature Linux security primitives** instead of custom cryptography or homegrown sandboxes.
- **Radical honesty**: no fake security scores, no simulated protection metrics, no unverified security claims.
- **No crippled Community Edition**: all core security controls ship in the free, open-source edition.

## Key Documentation

| Document | Purpose |
| --- | --- |
| [documentation/DOWNLOAD.md](documentation/DOWNLOAD.md) | **Download** — Direct GitHub Releases ISO, GHCR image & checksum links |
| [documentation/UI_SPECIFICATION.md](documentation/UI_SPECIFICATION.md) | **Total UI Design** — Complete 12-surface KAJAL OS UI specification |
| [documentation/USER_GUIDE.md](documentation/USER_GUIDE.md) | **Start Here** — Step-by-step guide for users & developers |
| [documentation/CUSTOMIZE.md](documentation/CUSTOMIZE.md) | **Download, Install & Customize** — GitHub ISO download, USB install & custom OS builds |
| [documentation/INSTALLATION_GUIDE.md](documentation/INSTALLATION_GUIDE.md) | System requirements, media verification & LUKS2 install steps |
| [documentation/ARCHITECTURE.md](documentation/ARCHITECTURE.md) | Base OS evaluation, comparisons, substitutions, monorepo design & MVP definition |
| [documentation/THREAT_MODEL.md](documentation/THREAT_MODEL.md) | Assets, adversaries, trust boundaries, STRIDE analysis & explicit non-goals |
| [documentation/SECURITY_ARCHITECTURE.md](documentation/SECURITY_ARCHITECTURE.md) | Module A–J security architecture, IPC auth model & commercial edition split |
| [documentation/ROADMAP.md](documentation/ROADMAP.md) | 12-phase engineering roadmap, gates, and detailed implementation plan |
| [documentation/DEV_ENVIRONMENT.md](documentation/DEV_ENVIRONMENT.md) | Local host inspection findings and safe VM-based build/test setup |
| [documentation/LICENSING_AND_SBOM.md](documentation/LICENSING_AND_SBOM.md) | Open-source licensing analysis, SBOM strategy & internationalization readiness |
| [documentation/STATUS.md](documentation/STATUS.md) | Live tracker of completed, pending, and blocked tasks |
| [SECURITY.md](SECURITY.md) | Vulnerability disclosure process |

## Repository Validation (Phase 1)

On any machine with Python 3.10+:

```powershell
python scripts/check_dev_env.py
python scripts/validate_configs.py
python -m unittest discover -s tests/phase1 -v
```
