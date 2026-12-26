# boot/ — Secure Boot, UKI & Bootloader Configuration

Planned Phase 4 artifacts:
- `systemd-boot` default loader policy (no unauthenticated edit of kernel cmdline).
- Unified Kernel Image (UKI) build configuration (`ukify` / `dracut`) bundling kernel, initramfs, and verified cmdline.
- Custom UEFI Secure Boot key enrollment runbook (PK/KEK/db) and fallback shim+GRUB2 evaluation for commercial hardware compatibility.
- Measured boot PCR policy documenting bindings for TPM 2.0 disk unlock.
- Dedicated read-only recovery boot entry.
