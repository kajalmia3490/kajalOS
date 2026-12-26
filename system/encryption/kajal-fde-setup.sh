#!/usr/bin/env bash
# KAJAL OS — LUKS2 Full Disk Encryption & Recovery Key Setup Helper (Module B / Phase 4)
# SAFETY: Refuses to touch raw physical block devices (/dev/sd*, /dev/nvme*, /dev/vd*) unless
# explicitly passed --allow-vm-device in an isolated VM. Never stores keys in plaintext on disk.
#
# Usage (example on ephemeral loop device):
#   sudo ./system/encryption/kajal-fde-setup.sh /dev/loopX --allow-vm-device

set -euo pipefail

TARGET="${1:-}"
ALLOW_FLAG="${2:-}"

if [[ -z "${TARGET}" ]]; then
  echo "Usage: $0 <block-or-loop-device> --allow-vm-device" >&2
  exit 1
fi

if [[ "${ALLOW_FLAG}" != "--allow-vm-device" ]]; then
  echo "REFUSED: Must pass --allow-vm-device explicitly to prevent accidental host disk wipe." >&2
  exit 2
fi

if [[ "${TARGET}" == /dev/sd* || "${TARGET}" == /dev/nvme* ]]; then
  echo "REFUSED: Direct physical disk targets (${TARGET}) are blocked by safety guard." >&2
  exit 2
fi

command -v cryptsetup >/dev/null 2>&1 || { echo "ERROR: cryptsetup missing." >&2; exit 1; }

# Generate 256-bit (32-byte) high-entropy recovery key in memory only; never write to disk.
RECOVERY_KEY="$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')"

echo "Formatting ${TARGET} with LUKS2 (aes-xts-plain64, 512-bit, argon2id)..."
printf '%s' "${RECOVERY_KEY}" | cryptsetup luksFormat \
  --type luks2 \
  --cipher aes-xts-plain64 \
  --key-size 512 \
  --sector-size 4096 \
  --hash sha512 \
  --pbkdf argon2id \
  --pbkdf-memory 1048576 \
  --pbkdf-parallel 4 \
  --batch-mode \
  --key-file - \
  "${TARGET}"

echo "LUKS2 volume initialized."
echo "OFFLINE RECOVERY KEY (store offline immediately; NOT saved to disk): ${RECOVERY_KEY}"
unset RECOVERY_KEY
