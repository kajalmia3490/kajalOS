# KAJAL OS — Recovery Runbook (Module A & B / Phase 4)

## 1. Unlocking a LUKS2 Volume with the Offline Recovery Key

When TPM 2.0 auto-unlock fails (e.g., after a motherboard/firmware update or PCR mismatch):

1. Boot into the signed recovery entry or initramfs rescue shell.
2. Identify the encrypted LUKS2 partition (`lsblk -f` — look for `crypto_LUKS`).
3. Unlock using your offline recovery key (never save the key to a file on disk):
   ```bash
   sudo cryptsetup open /dev/<luks-partition> kajal_root
   ```
4. Inspect or re-enroll TPM 2.0 + PIN once booted into the verified system:
   ```bash
   sudo systemd-cryptenroll --wipe-slot=tpm2 /dev/<luks-partition>
   sudo systemd-cryptenroll --tpm2-device=auto --tpm2-with-pin=yes --tpm2-pcrs=0+2+4+7+11 /dev/<luks-partition>
   ```

## 2. Rolling Back a Broken OS Update

```bash
sudo bootc rollback
sudo systemctl reboot
```
Or select the previous OSTree/bootc deployment in the boot menu.

## 3. Secure Boot Key Recovery

If a firmware reset clears enrolled keys, re-enroll KAJAL OS `db.cer` / MOK through UEFI Setup or `mokutil --import` using verified installation media.
