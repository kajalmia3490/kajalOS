# Contributing to KAJAL OS

1. **Security first:** Treat every input, D-Bus message, config file, and external device as untrusted.
2. **No fake functionality:** Never ship placeholder protection statuses, synthetic security scores, or unverified claims.
3. **Never test destructively on the host:** Bootloader, LUKS2, partition, firewall lockdown, and USBGuard tests MUST run inside isolated VMs.
4. **Validation required:** Before opening a PR, run:
   - `python scripts/validate_configs.py`
   - `python -m unittest discover -s tests/phase1 -v`
   - (When Rust/Linux toolchain is available) `cargo test --workspace` and `cargo audit`
5. **Licensing:** All original KAJAL OS code and documentation must declare an SPDX license identifier (see [documentation/LICENSING_AND_SBOM.md](documentation/LICENSING_AND_SBOM.md)).
