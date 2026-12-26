#!/usr/bin/env bash
# KAJAL OS — Isolated QEMU / OVMF (UEFI) / swtpm Launcher (Phase 2)
# Refuses to attach raw host block devices (/dev/*) to protect the host machine.
#
# Usage:
#   ./scripts/run-vm-qemu.sh [qcow2|iso] [--dry-run]

set -euo pipefail

MODE="${1:-qcow2}"
DRY_RUN="${2:-}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${REPO_ROOT}/build/out"
RAM_MB="${KAJAL_VM_RAM_MB:-4096}"
CPUS="${KAJAL_VM_CPUS:-4}"
SERIAL_LOG="${OUT_DIR}/serial.log"
TPM_DIR="${KAJAL_TPM_DIR:-/tmp/kajal-swtpm}"
TPM_SOCK="${TPM_DIR}/swtpm-sock"

if [[ "${MODE}" != "qcow2" && "${MODE}" != "iso" ]]; then
  echo "ERROR: Invalid mode '${MODE}'. Use 'qcow2' or 'iso'." >&2
  exit 1
fi

if [[ "${MODE}" == "qcow2" ]]; then
  IMAGE_PATH="${KAJAL_VM_DISK:-${OUT_DIR}/qcow2/disk.qcow2}"
else
  IMAGE_PATH="${KAJAL_VM_ISO:-${OUT_DIR}/bootiso/install.iso}"
fi

# Safety guard: NEVER allow raw host disk paths
if [[ "${IMAGE_PATH}" == /dev/* || "${IMAGE_PATH}" == *PhysicalDrive* ]]; then
  echo "REFUSED: Raw host device paths are forbidden (${IMAGE_PATH})." >&2
  exit 2
fi

OVMF_CODE="${KAJAL_OVMF_CODE:-/usr/share/edk2/ovmf/OVMF_CODE.fd}"
OVMF_VARS_SRC="${KAJAL_OVMF_VARS:-/usr/share/edk2/ovmf/OVMF_VARS.fd}"
OVMF_VARS_LOCAL="${OUT_DIR}/OVMF_VARS.fd"

ACCEL_FLAG="-accel tcg"
if [[ -r /dev/kvm && -w /dev/kvm ]]; then
  ACCEL_FLAG="-accel kvm -cpu host"
fi

QEMU_CMD=(
  qemu-system-x86_64
  ${ACCEL_FLAG}
  -m "${RAM_MB}"
  -smp "${CPUS}"
  -machine q35
  -drive "if=pflash,format=raw,readonly=on,file=${OVMF_CODE}"
  -drive "if=pflash,format=raw,file=${OVMF_VARS_LOCAL}"
  -serial "file:${SERIAL_LOG}"
  -display gtk
  -nic "user,model=virtio-net-pci"
)

if [[ "${MODE}" == "qcow2" ]]; then
  QEMU_CMD+=(-drive "if=virtio,format=qcow2,file=${IMAGE_PATH}")
else
  TARGET_DISK="${OUT_DIR}/test-install-disk.qcow2"
  QEMU_CMD+=(-cdrom "${IMAGE_PATH}" -drive "if=virtio,format=qcow2,file=${TARGET_DISK}")
fi

if [[ "${DRY_RUN}" == "--dry-run" ]]; then
  echo "[DRY-RUN] swtpm socket --tpm2 --tpmstate dir=${TPM_DIR} --ctrl type=unixio,path=${TPM_SOCK}"
  echo "[DRY-RUN] ${QEMU_CMD[*]} -chardev socket,id=chrtpm,path=${TPM_SOCK} -tpmdev emulator,id=tpm0,chardev=chrtpm -device tpm-tis,tpmdev=tpm0"
  exit 0
fi

command -v qemu-system-x86_64 >/dev/null 2>&1 || { echo "ERROR: qemu-system-x86_64 not installed." >&2; exit 1; }
[[ -f "${IMAGE_PATH}" ]] || { echo "ERROR: Image not found: ${IMAGE_PATH}" >&2; exit 1; }
[[ -f "${OVMF_CODE}" ]] || { echo "ERROR: OVMF firmware not found: ${OVMF_CODE}" >&2; exit 1; }

mkdir -p "${OUT_DIR}" "${TPM_DIR}"
[[ -f "${OVMF_VARS_LOCAL}" ]] || cp "${OVMF_VARS_SRC}" "${OVMF_VARS_LOCAL}"
if [[ "${MODE}" == "iso" && ! -f "${OUT_DIR}/test-install-disk.qcow2" ]]; then
  qemu-img create -f qcow2 "${OUT_DIR}/test-install-disk.qcow2" 25G
fi

if command -v swtpm >/dev/null 2>&1; then
  rm -f "${TPM_SOCK}"
  swtpm socket --tpm2 --tpmstate "dir=${TPM_DIR}" --ctrl "type=unixio,path=${TPM_SOCK}" --daemon
  QEMU_CMD+=(-chardev "socket,id=chrtpm,path=${TPM_SOCK}" -tpmdev "emulator,id=tpm0,chardev=chrtpm" -device "tpm-tis,tpmdev=tpm0")
fi

exec "${QEMU_CMD[@]}"
