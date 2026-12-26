# KAJAL OS — Installation Guide (`v0.1.0-alpha`)

This guide walks you step by step through downloading **KAJAL OS**, creating a bootable USB drive, installing it on a PC, and verifying security after first boot.

> **Warning:** Installing an operating system formats the target disk. Always back up important files before installing, and test in a virtual machine or on a spare PC first.

---

## 1. System Requirements

- **CPU:** 64-bit `x86_64` (Intel VT-d / AMD-Vi IOMMU recommended)
- **RAM:** 8 GB minimum (16 GB+ recommended)
- **Storage:** 32 GB minimum (128 GB+ NVMe SSD recommended for atomic A/B OS deployments)
- **Firmware:** UEFI mode (Secure Boot + TPM 2.0 recommended)
- **USB Drive:** 8 GB or larger (all existing data on the USB drive will be erased)

---

## 2. Step 1 — Download `install.iso`

### Option A: Download from GitHub Releases
1. Open the repository's **Releases** page on GitHub.
2. Download **`install.iso`** and **`SHA256SUMS`**.

*(If no release exists yet, go to **Actions → "KAJAL OS — CI, OCI Image & Installer ISO Release" → Run workflow**, choose `gnome` or `kde`, keep `build_iso` enabled, and wait for the release to publish.)*

### Option B: Build Locally (Linux / WSL2 Fedora)
```bash
sudo ./scripts/build-image.sh iso
# Output: build/out/bootiso/install.iso
```

---

## 3. Step 2 — Verify the ISO Checksum

Always verify `install.iso` before flashing:

- **On Windows (PowerShell):**
  ```powershell
  Get-FileHash .\install.iso -Algorithm SHA256
  Get-Content .\SHA256SUMS
  ```
  Confirm the two SHA-256 hashes match exactly.

- **On Linux / WSL2:**
  ```bash
  sha256sum -c SHA256SUMS
  ```

---

## 4. Step 3 — Create a Bootable USB Drive

- **On Windows:**
  1. Download **Rufus**, **BalenaEtcher**, or **Fedora Media Writer**.
  2. Select `install.iso` and your 8 GB+ USB drive.
  3. If using **Rufus**, select **DD Image mode** when prompted.
  4. Flash the drive and safely eject it.

- **On Linux:**
  ```bash
  # Replace /dev/sdX carefully with your USB device (check with `lsblk`)
  sudo dd if=install.iso of=/dev/sdX bs=4M status=progress oflag=sync
  ```

---

## 5. Step 4 — Boot the Target PC

1. Insert the USB drive into the target PC and power it on.
2. Open the BIOS/UEFI **Boot Menu** (commonly `F12`, `F11`, `F8`, `Esc`, or `Del`).
3. Choose the USB drive under **UEFI** (do not choose Legacy/CSM).
4. **Secure Boot note (`v0.1.0-alpha`):** Because alpha images are not yet signed with a commercial shim/EV certificate, temporarily disable **Secure Boot** in BIOS/UEFI if the firmware blocks booting (or enroll custom keys).

---

## 6. Step 5 — Complete the Installer

1. Select your **Language** (default: English `en_US.UTF-8`), **Keyboard Layout**, and **Time Zone**.
2. Open **Installation Destination**, select your target disk, and enable **Encrypt my data (LUKS2)**.
   - Enter a strong passphrase.
   - **Record your offline recovery key** and keep it off-device (never save it in plaintext on the PC).
3. Create your **User Account** and enable **Make this user administrator** (`wheel` group; `root` is locked by default).
4. Click **Begin Installation**. When finished, remove the USB drive and click **Reboot**.

---

## 7. Step 6 — First-Boot Verification & Next Steps

After logging in, open a terminal and verify that KAJAL OS security controls are active:

```bash
# 1. Inspect SELinux, nftables firewall, bootc image, encryption & USBGuard
sudo /usr/bin/kajal-status

# 2. Verify kernel hardening sysctls and 0 unexpected SELinux AVC denials
sudo /usr/libexec/kajal-os/sysctl-verify.sh

# 3. Verify Secure Boot efivar, kernel lockdown, and TPM 2.0 PCRs
sudo /usr/libexec/kajal-os/verify-boot-integrity.sh
```

### Optional: Enroll TPM 2.0 + PIN for Disk Unlock
```bash
# Find your LUKS2 partition with `lsblk -f`, then enroll TPM2 + PIN:
sudo systemd-cryptenroll --tpm2-device=auto --tpm2-with-pin=yes --tpm2-pcrs=0+2+4+7+11 /dev/<luks-partition>
```

### Next Steps
- Install sandboxed desktop apps & customize your system: [CUSTOMIZE.md](CUSTOMIZE.md)
- Day-to-day commands & troubleshooting: [USER_GUIDE.md](USER_GUIDE.md)
- Recovery & `bootc rollback` procedures: [RECOVERY_RUNBOOK.md](../recovery/RECOVERY_RUNBOOK.md)
