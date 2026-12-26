#!/usr/bin/env bash
# KAJAL OS — Boot Integrity & TPM 2.0 Runtime Verifier (Phase 4)
set -euo pipefail

echo "=== KAJAL OS Phase 4 Boot Integrity Check ==="

# 1. UEFI Secure Boot efivar check
SB_VARS=(/sys/firmware/efi/efivars/SecureBoot-*)
if [[ -e "${SB_VARS[0]}" ]]; then
  SB_BYTE="$(od -An -tx1 -j4 -N1 "${SB_VARS[0]}" | tr -d ' \n')"
  echo "[INFO] SecureBoot efivar byte: ${SB_BYTE} (01=enabled, 00=disabled)"
else
  echo "[INFO] SecureBoot efivar: unavailable (non-UEFI or container)"
fi

# 2. Kernel lockdown state
if [[ -r /sys/kernel/security/lockdown ]]; then
  echo "[INFO] Kernel lockdown: $(cat /sys/kernel/security/lockdown)"
else
  echo "[INFO] Kernel lockdown: unavailable"
fi

# 3. TPM 2.0 device & PCR check
if [[ -c /dev/tpmrm0 ]] && command -v tpm2_pcrread >/dev/null 2>&1; then
  echo "[PASS] TPM 2.0 resource manager (/dev/tpmrm0) present"
  tpm2_pcrread sha256:0,2,4,7,11 || true
else
  echo "[INFO] TPM 2.0 (/dev/tpmrm0): unavailable"
fi
