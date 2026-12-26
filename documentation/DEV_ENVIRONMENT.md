# Development Environment Inspection & VM Setup Plan

## 1. Host Inspection Results (Actual — 2026-12-25)

| Property | Detected Value |
| --- | --- |
| **Operating System** | Microsoft Windows 11 Pro (10.0.26300, Build 26300, 64-bit) |
| **CPU** | 13th Gen Intel Core i9-13900K (24 cores / 32 logical threads) |
| **RAM** | 63.78 GB |
| **Disk (Free)** | `C:\` 331.90 GB free · `D:\` 242.57 GB free |
| **Hypervisor** | `HypervisorPresent: True` (`VirtualizationFirmwareEnabled: False` is normal when Hyper-V/VBS owns VT-x) |
| **Optional Features** | `VirtualMachinePlatform`, `Microsoft-Windows-Subsystem-Linux`, `Microsoft-Hyper-V` all reported `InstallState: 2` (disabled) |
| **Git** | `2.55.0.windows.5` (`C:\Program Files\Git\cmd\git.exe`) |
| **Python** | `3.14.7` (`C:\Python314\python.exe`) |
| **Node / npm** | Node `v24.20.0`, `npm.cmd` `11.19.0` (`npm.ps1` blocked by PowerShell execution policy) |
| **Package Manager** | Chocolatey (`choco.exe`) installed; `winget` missing |
| **Missing Required Tools** | `rustc`, `cargo`, `gcc`/`clang`, `cmake`, `make`, `ninja`, `podman`, `docker`, `wsl`, `qemu-system-x86_64`, `VBoxManage`, `flatpak` |

> **Hardware Assessment:** This workstation (i9-13900K, 64 GB RAM, >570 GB total free space) is **excellent** for OS image builds and multi-VM QEMU/KVM testing once the Linux/virtualization toolchain is enabled.

## 2. Recommended VM-Based Development Setup (Requires User Approval)

**Do NOT build or test Linux OS components directly against the Windows host OS.**

Recommended path (run in an elevated PowerShell when you approve):

1. **Enable WSL2** (gives native Linux kernel, `podman`, `rustup`, `flatpak`, `nftables` syntax checks):
   ```powershell
   wsl --install -d FedoraLinux-42
   ```
   *(If Fedora is unavailable in your WSL catalog, install Ubuntu and run `podman` inside it; reboot may be required.)*
2. **Install QEMU + OVMF (UEFI) + `swtpm` (virtual TPM 2.0)** inside WSL2 or Fedora VM for isolated Phase 2–10 tests:
   - Inside Fedora WSL2 / Linux VM:
     `sudo dnf install -y podman qemu-system-x86-core edk2-ovmf swtpm swtpm-tools nftables rust cargo gcc pkgconf-pkg-config openssl-devel dbus-devel sqlite-devel`
3. **Verify nested virtualization (optional):**
   - For KVM hardware acceleration inside WSL2/Linux, ensure nested virtualization is enabled in `.wslconfig` (`nestedVirtualization=true`).
   - Otherwise, test images via Windows Hyper-V / VirtualBox or QEMU with WHPX (`-accel whpx`).

## 3. Safety Rules

- Never pass raw physical host disks (`\\.\PhysicalDrive*` or host block devices) to QEMU or `bootc-image-builder`.
- Always store VM disks (`*.qcow2`), ISOs, and test signing keys outside git tracking (`build/out/`, already in `.gitignore`).
- Re-run `python scripts/check_dev_env.py` after installing toolchains to confirm readiness.
