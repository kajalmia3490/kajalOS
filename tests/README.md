# tests/ — Automated Test Suites

- `tests/phase1/`: Static configuration & architectural invariant tests runnable on Windows/Linux/macOS with Python 3.10+.
- `tests/phase2+/` (planned): QEMU/OVMF/swtpm automated boot, SELinux AVC check, LUKS2 tamper test, Flatpak sandbox denial test, `nftables` packet-drop test, rollback test, and privilege escalation test suites.

Run Phase 1 tests:
```powershell
python -m unittest discover -s tests/phase1 -v
```
