# installer/ — Bootable OS Installer & Partition Layout

Planned Phase 2 & Phase 4 artifacts:
- `bootc-image-builder` / Anaconda Kickstart definitions with:
  - Unencrypted EFI System Partition (ESP, FAT32) containing signed UKI/bootloader only.
  - LUKS2 (`aes-xts-plain64`, 512-bit, `argon2id`) encrypted root/var/home volume.
  - Mandatory offline recovery key generation & verification prompt before install finishes.
  - Optional TPM 2.0 + PIN enrollment via `systemd-cryptenroll`.
  - Default locale, multi-keyboard layout, and timezone selection.
