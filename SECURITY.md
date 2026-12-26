# Security Policy & Vulnerability Disclosure

## Reporting a Vulnerability

If you discover a security vulnerability in **KAJAL OS**, please **do not** open a public issue or post exploit details publicly.

- **Security contact:** `security@kajal-os.example` *(placeholder — replace with production PGP-keyed alias before public release)*
- **PGP fingerprint:** *(to be published before first public beta release)*
- **Preferred submission:** Include affected component/commit, reproduction steps in an isolated VM, impact assessment, and suggested remediation if known.

## Coordinated Disclosure Targets

| Severity | Initial Acknowledgment | Triage | Remediation Target |
| --- | --- | --- | --- |
| Critical (remote code exec, Secure Boot/encryption bypass, root escape) | 24 hours | 48 hours | 7 days (emergency image rebuild) |
| High (sandbox escape, local privilege escalation, firewall bypass) | 48 hours | 5 days | 14 days |
| Medium (permission prompt bypass, info leak, DoS) | 5 business days | 10 days | 30 days |
| Low (hardening gap, minor UI misrepresentation) | 10 business days | 20 days | Next scheduled release |

## Scope

- KAJAL OS build recipes (`build/`), kernel/sysctl/firewall/USB policies (`kernel/`, `system/`), privileged services (`services/`), and UI IPC bridges.
- Upstream vulnerabilities in Fedora, Linux kernel, Flatpak, `systemd`, or `nftables` are tracked via our advisory feed and patched via rebuilt signed OCI images.

## Safe Harbor

Good-faith security research conducted against systems you own or isolated VMs is welcome and will not be met with legal action.
