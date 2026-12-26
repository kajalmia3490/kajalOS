# KAJAL OS — Installation Guide (`v0.1.0-alpha`)

## 1. System Requirements

- 64-bit x86_64 CPU (IOMMU `VT-d` / `AMD-Vi` recommended)
- 8 GB RAM minimum (16 GB+ recommended)
- 32 GB+ storage (128 GB+ NVMe SSD recommended for atomic A/B deployments)
- UEFI firmware with Secure Boot & TPM 2.0 (recommended)

## 2. Verify Installation Media Before Booting

Never boot unverified installation media:
1. Download the KAJAL OS ISO, `SHA256SUMS`, and signature bundle.
2. Verify the SHA-256 checksum and cryptographic signature before writing to USB.

## 3. Installation & Encryption

1. Boot the verified KAJAL OS installer in UEFI mode.
2. Select your language (default: English `en_US.UTF-8`), keyboard layout, and timezone.
3. Choose the target disk and enable **LUKS2 Full Disk Encryption** (`aes-xts-plain64`, 512-bit, `argon2id`).
4. **Record your offline recovery key** when prompted during setup and store it offline (never in plaintext on the same disk).
5. Optionally enroll **TPM 2.0 + PIN** after first boot (`systemd-cryptenroll --tpm2-device=auto --tpm2-with-pin=yes --tpm2-pcrs=0+2+4+7+11`).

## 4. First-Boot Verification

Run the built-in posture inspector to confirm real system state:

```bash
sudo /usr/bin/kajal-status
sudo /usr/libexec/kajal-os/sysctl-verify.sh
```
