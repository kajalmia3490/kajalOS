# KAJAL OS — system/ Directory
Declarative Phase 1 security policy baselines:
- `security/`: SELinux notes and `hardened_malloc` policy notes
- `permissions/`: Centralized JSON Schema & default deny-by-default policy
- `firewall/`: `nftables` default-deny & emergency lockdown rulesets
- `encryption/`: LUKS2 + `argon2id` + TPM 2.0 PCR policy spec
- `monitoring/`: USBGuard default-reject policy
- `updates/`: `cosign` container image verification policy (`policy.json`)
