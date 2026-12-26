# KAJAL OS — User & Developer Quick-Start Guide

This guide explains how to use, test, and work with **KAJAL OS (`v0.1.0-alpha`)** step by step.

---

## Part 1: For Users (Running & Using KAJAL OS)

### 1. Check Your System Security Status
Inside a running KAJAL OS environment (or VM), inspect live, real-time OS security status:

```bash
# JSON report of SELinux, nftables firewall, bootc image, Secure Boot, LUKS2, USBGuard
sudo /usr/bin/kajal-status

# Verify kernel hardening sysctls, SELinux Enforcing mode, and boot AVC count
sudo /usr/libexec/kajal-os/sysctl-verify.sh

# Verify UEFI Secure Boot efivar, kernel lockdown mode, and TPM 2.0 PCRs
sudo /usr/libexec/kajal-os/verify-boot-integrity.sh
```

> **Note:** `kajal-status` never fabricates scores. Any subsystem not active on the current machine is reported honestly as `unavailable`.

---

### 2. Firewall & Emergency Network Lockdown

KAJAL OS ships with a default-deny inbound firewall (`kajal-nftables.service`).

- **Enable Emergency Network Lockdown** (blocks all non-loopback inbound & outbound traffic):
  ```bash
  sudo nft -f /etc/kajal-os/firewall/kajal-lockdown.nft
  ```
- **Restore Normal Default-Deny Firewall:**
  ```bash
  sudo nft -f /etc/kajal-os/firewall/kajal-default.nft
  ```

---

### 3. Open the Privacy & Security Center UI

To run the React + TypeScript Privacy Center dashboard locally for UI inspection or development:

```powershell
# On Windows PowerShell (use npm.cmd if npm.ps1 is blocked by execution policy)
cd "d:\Home\KAJAL WORKSPACE\Development\kajalOS\privacy-center"
npm.cmd install
npm.cmd run dev
```

*(When opened outside the KAJAL OS privileged daemon bridge, the dashboard displays `unavailable` states rather than simulated protection metrics.)*

---

### 4. Updates, Rollback & Recovery

- **Roll back a broken OS update:**
  ```bash
  sudo bootc rollback
  sudo systemctl reboot
  ```
- **Offline LUKS2 recovery:** See [RECOVERY_RUNBOOK.md](RECOVERY_RUNBOOK.md) for unlocking an encrypted volume with your offline recovery key and re-enrolling TPM 2.0 + PIN.

---

## Part 2: For Developers (Building & Testing on Windows 11 + WSL2)

### 1. Check Host Readiness
```powershell
python scripts/check_dev_env.py
```
If WSL2 Fedora and the Linux build tools are not installed yet, review [DEV_ENVIRONMENT.md](DEV_ENVIRONMENT.md) and run in an **Administrator PowerShell**:
```powershell
powershell -ExecutionPolicy Bypass -File "scripts/setup-dev-wsl.ps1" -Apply
```

### 2. Build the Bootable OS Image & Run in QEMU VM (Inside WSL2)

```bash
cd "/mnt/d/Home/KAJAL WORKSPACE/Development/kajalOS"

# 1. Build OCI image + disk.qcow2 (never touches host physical disks)
sudo ./scripts/build-image.sh qcow2

# 2. Boot in isolated QEMU + OVMF (UEFI) + swtpm (vTPM 2.0)
./scripts/run-vm-qemu.sh qcow2

# 3. Verify boot serial log
python3 tests/phase2/smoke_test_vm.py build/out/serial.log
```

*(For an installer ISO instead of QCOW2, run `sudo ./scripts/build-image.sh iso`.)*

### 3. Run All Automated Tests & Tools

```bash
# Config & security policy validator
python3 scripts/validate_configs.py

# All Phase 1–12 test suites
for p in 1 2 3 4 5 6 7 8 9 10 11 12; do
  python3 -m unittest discover -s "tests/phase$p" -v
done

# All 7 Rust crates (#![forbid(unsafe_code)])
cargo test --manifest-path services/Cargo.toml --workspace

# Compile SELinux policy module (kajal_os.pp)
bash scripts/build-selinux.sh

# Generate CycloneDX 1.5 SBOM
python3 scripts/generate_sbom.py

# Probe hardware & systemd boot timing
python3 scripts/hw_probe.py
```

---

## Common Troubleshooting

- **`npm.ps1 cannot be loaded` on Windows:** Use `npm.cmd` instead of `npm` in PowerShell.
- **`\r` / CRLF errors in WSL2 bash scripts:** Run `sed -i 's/\r$//' <script.sh>` inside WSL2.
- **`swtpm` socket error on `/mnt/d/...`:** `run-vm-qemu.sh` defaults `KAJAL_TPM_DIR` to `/tmp/kajal-swtpm` (native Linux filesystem) because Windows 9p/NTFS mounts do not support Linux Unix domain sockets.
