# build/ — Reproducible Image Build Recipes (Phase 2)

Files:
- `Containerfile`: Fedora `bootc` image definition (installs KAJAL OS configs, `kajal-nftables.service`, `kajal-status`, `os-release`, masks `firewalld`, keeps `sshd` disabled, checks SELinux enforcing).
- `qcow2-config.toml`: `bootc-image-builder` config for isolated QCOW2 VM testing (copy to gitignored `build/out/qcow2-config.local.toml` to inject local test user hash).
- `iso-config.toml`: `bootc-image-builder` config for installer ISO testing (uses Kickstart strictly without `[customizations.user]`).
- `disk-image.toml`: Minimal reference filesystem/kargs snippet.

Once WSL2/Podman is enabled on the dev workstation (see [../documentation/DEV_ENVIRONMENT.md](../documentation/DEV_ENVIRONMENT.md)):

```bash
# Preview commands safely (no build executed)
./scripts/build-image.sh qcow2 --dry-run
./scripts/run-vm-qemu.sh qcow2 --dry-run

# Build OCI image, run `nft -c -f` syntax check, and generate VM QCOW2 (requires rootful podman)
sudo ./scripts/build-image.sh qcow2

# Generate installer ISO
sudo ./scripts/build-image.sh iso

# Boot inside isolated QEMU + OVMF + swtpm (refuses raw /dev/* host disks)
./scripts/run-vm-qemu.sh qcow2

# Verify serial boot log
python3 tests/phase2/smoke_test_vm.py
```

*Note: Before release, pin `BASE_IMAGE` in `Containerfile` to an exact `@sha256:...` digest, set `SOURCE_DATE_EPOCH`, generate SPDX/CycloneDX SBOMs via `syft`, and sign via `cosign`.*
