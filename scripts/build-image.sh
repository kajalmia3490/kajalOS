#!/usr/bin/env bash
# KAJAL OS — Phase 2 Bootable Image Build Script (Linux / WSL2 only)
# Builds the Fedora bootc OCI image, validates nftables ruleset syntax, and converts
# it to an isolated VM disk (qcow2) or installer ISO via bootc-image-builder.
#
# Usage:
#   ./scripts/build-image.sh [qcow2|iso] [--dry-run]

set -euo pipefail

TARGET="${1:-qcow2}"
DRY_RUN="${2:-}"
IMAGE_TAG="${KAJAL_IMAGE_TAG:-localhost/kajal-os:0.1-dev}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${REPO_ROOT}/build/out"

if [[ "${TARGET}" != "qcow2" && "${TARGET}" != "iso" ]]; then
  echo "ERROR: Invalid target '${TARGET}'. Use 'qcow2' or 'iso'." >&2
  exit 1
fi

CONFIG_FILE="${REPO_ROOT}/build/${TARGET}-config.toml"
if [[ "${TARGET}" == "qcow2" && -f "${OUT_DIR}/qcow2-config.local.toml" ]]; then
  CONFIG_FILE="${OUT_DIR}/qcow2-config.local.toml"
fi

run_cmd() {
  if [[ "${DRY_RUN}" == "--dry-run" ]]; then
    echo "[DRY-RUN] $*"
  else
    "$@"
  fi
}

echo "=== KAJAL OS Phase 2 Build ==="
echo "Target: ${TARGET}"
echo "Image:  ${IMAGE_TAG}"
echo "Config: ${CONFIG_FILE}"
echo "Output: ${OUT_DIR}"

if [[ "${DRY_RUN}" != "--dry-run" ]]; then
  command -v podman >/dev/null 2>&1 || { echo "ERROR: podman not installed." >&2; exit 1; }
  if [[ "$(id -u)" -ne 0 ]]; then
    echo "ERROR: bootc-image-builder requires rootful podman (run with sudo)." >&2
    exit 1
  fi
fi

mkdir -p "${OUT_DIR}"

# 1. Build KAJAL OS bootc OCI image
run_cmd podman build -f "${REPO_ROOT}/build/Containerfile" -t "${IMAGE_TAG}" "${REPO_ROOT}"

# 2. Validate nftables ruleset syntax inside the built image (fail closed on syntax errors)
run_cmd podman run --rm --cap-add=NET_ADMIN "${IMAGE_TAG}" \
  sh -c '/usr/sbin/nft -c -f /etc/kajal-os/firewall/kajal-default.nft && /usr/sbin/nft -c -f /etc/kajal-os/firewall/kajal-lockdown.nft'

# 3. Build QCOW2 or ISO with bootc-image-builder
run_cmd podman run --rm --privileged \
  --security-opt label=type:unconfined_t \
  -v "${CONFIG_FILE}:/config.toml:ro" \
  -v "${OUT_DIR}:/output" \
  -v /var/lib/containers/storage:/var/lib/containers/storage \
  quay.io/centos-bootc/bootc-image-builder:latest \
  --type "${TARGET}" \
  --rootfs ext4 \
  "${IMAGE_TAG}"

echo "=== Done. Artifact expected in ${OUT_DIR}/${TARGET}/ ==="
