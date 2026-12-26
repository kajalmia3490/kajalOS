#!/usr/bin/env bash
# KAJAL OS — Ephemeral VM/Dev Secure Boot Key Generator (Phase 4)
# Generates self-signed PK, KEK, and db keys strictly inside build/out/sb-keys/ (gitignored)
# for isolated QEMU OVMF_CODE.secboot.fd testing. NEVER use dev keys for production releases!
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
KEY_DIR="${REPO_ROOT}/build/out/sb-keys"

command -v openssl >/dev/null 2>&1 || { echo "ERROR: openssl not installed." >&2; exit 1; }

if [[ -e "${KEY_DIR}/db.key" ]]; then
  echo "Dev Secure Boot keys already exist in ${KEY_DIR}; refusing to overwrite." >&2
  exit 0
fi

mkdir -p "${KEY_DIR}"
chmod 0700 "${KEY_DIR}"

for name in PK KEK db; do
  openssl req -new -x509 -newkey rsa:4096 -nodes \
    -days 365 \
    -subj "/CN=KAJAL OS Dev ${name} (VM ONLY)/" \
    -keyout "${KEY_DIR}/${name}.key" \
    -out "${KEY_DIR}/${name}.crt" >/dev/null 2>&1
  openssl x509 -in "${KEY_DIR}/${name}.crt" -outform DER -out "${KEY_DIR}/${name}.cer"
  chmod 0600 "${KEY_DIR}/${name}.key"
  chmod 0644 "${KEY_DIR}/${name}.crt" "${KEY_DIR}/${name}.cer"
done

echo "Generated VM-only Secure Boot keys in ${KEY_DIR}"
