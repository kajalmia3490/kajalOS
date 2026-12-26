#!/usr/bin/env bash
# KAJAL OS — Phase 3 Runtime Security & Sysctl Verifier (runs inside Linux VM)
set -euo pipefail

FAIL=0

check_sysctl() {
  local key="$1"
  local expected="$2"
  local actual
  actual="$(sysctl -n "${key}" 2>/dev/null || echo "MISSING")"
  if [[ "${actual}" != "${expected}" ]]; then
    echo "[FAIL] sysctl ${key}: expected '${expected}', got '${actual}'"
    FAIL=1
  else
    echo "[PASS] sysctl ${key}=${actual}"
  fi
}

echo "=== KAJAL OS Phase 3 Runtime Security Verification ==="

# 1. SELinux enforcing check
if command -v getenforce >/dev/null 2>&1; then
  MODE="$(getenforce)"
  if [[ "${MODE}" == "Enforcing" ]]; then
    echo "[PASS] SELinux=${MODE}"
  else
    echo "[FAIL] SELinux=${MODE} (expected Enforcing)"
    FAIL=1
  fi
else
  echo "[FAIL] getenforce missing"
  FAIL=1
fi

# 2. Core sysctl hardening checks
check_sysctl kernel.kptr_restrict 2
check_sysctl kernel.dmesg_restrict 1
check_sysctl kernel.kexec_load_disabled 1
check_sysctl kernel.unprivileged_bpf_disabled 1
check_sysctl kernel.yama.ptrace_scope 2
check_sysctl fs.suid_dumpable 0
check_sysctl fs.protected_hardlinks 1
check_sysctl fs.protected_symlinks 1
check_sysctl net.ipv4.tcp_syncookies 1
check_sysctl net.ipv4.conf.all.rp_filter 1

# 3. Check for unexpected SELinux AVC denials since boot
if command -v ausearch >/dev/null 2>&1; then
  AVC_COUNT="$(ausearch -m avc -ts boot 2>/dev/null | grep -c 'type=AVC' || true)"
  echo "[INFO] Boot SELinux AVC count: ${AVC_COUNT}"
fi

exit "${FAIL}"
