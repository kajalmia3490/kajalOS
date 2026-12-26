#!/usr/bin/env bash
# KAJAL OS — Phase 3 SELinux Policy Module Compiler (Linux / Fedora)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SELINUX_DIR="${REPO_ROOT}/system/security/selinux"
OUT_DIR="${REPO_ROOT}/build/out/selinux"
MAKEFILE="/usr/share/selinux/devel/Makefile"

[[ -f "${MAKEFILE}" ]] || { echo "ERROR: ${MAKEFILE} missing (install selinux-policy-devel)." >&2; exit 1; }
command -v make >/dev/null 2>&1 || { echo "ERROR: make not installed." >&2; exit 1; }

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "${WORK_DIR}"' EXIT

cp "${SELINUX_DIR}/kajal_os.te" "${SELINUX_DIR}/kajal_os.fc" "${SELINUX_DIR}/kajal_os.if" "${WORK_DIR}/"
# Normalize CRLF line endings if edited on Windows
sed -i 's/\r$//' "${WORK_DIR}/kajal_os.te" "${WORK_DIR}/kajal_os.fc" "${WORK_DIR}/kajal_os.if"

make -C "${WORK_DIR}" -f "${MAKEFILE}" kajal_os.pp

mkdir -p "${OUT_DIR}"
cp "${WORK_DIR}/kajal_os.pp" "${OUT_DIR}/kajal_os.pp"
echo "Built SELinux module package: ${OUT_DIR}/kajal_os.pp"
