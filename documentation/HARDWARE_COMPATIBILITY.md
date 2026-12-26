# KAJAL OS — Hardware Compatibility Matrix & Optimization Guide (Phase 11)

> **Honesty Note:** Hardware support listed below reflects Fedora Atomic (`bootc`) upstream kernel/firmware expectations and **must** be validated on physical test units before v1.0 GA. Virtualized QEMU/KVM/OVMF/`swtpm` testing has been executed; bare-metal testing is pending physical hardware lab runs.

## 1. CPU & Firmware Requirements

| Component | Minimum | Recommended | Notes |
| --- | --- | --- | --- |
| **Architecture** | x86_64-v2 (64-bit) | x86_64-v3 (Intel 11th+ / AMD Zen 3+) | IOMMU (`VT-d` / `AMD-Vi`) required for `iommu=force` DMA protection |
| **RAM** | 8 GB | 16 GB+ | Required for comfortable Flatpak sandboxes + browser isolation |
| **Storage** | 32 GB | 128 GB+ NVMe SSD | Atomic A/B deployments retain 2 OS trees |
| **Firmware** | UEFI 2.3.1+ | UEFI 2.7+ with Secure Boot + TPM 2.0 | Legacy BIOS/CSM is unsupported for Secure Boot / measured boot |

## 2. GPU & Wayland Compatibility

| GPU Vendor | Driver | Wayland Status | Hardening Caveat |
| --- | --- | --- | --- |
| **Intel** (UHD / Iris Xe / Arc) | `i915` / `xe` (in-tree) | First-class | Works directly with `module.sig_enforce=1` & `lockdown=integrity` |
| **AMD** (Radeon Vega / RDNA) | `amdgpu` (in-tree) | First-class | Works directly with `module.sig_enforce=1` & `lockdown=integrity` |
| **NVIDIA** | Open-kernel / proprietary | Requires Wayland EGLStreams/GBM (modern driver) | Out-of-tree modules **require MOK/Secure Boot signing** when `module.sig_enforce=1` is enabled |

## 3. Power, Audio, Networking & Accessibility

- **Power Management:** `tuned-ppd` / `power-profiles-daemon` (`balanced` default; `power-saver` on battery).
- **Audio & Camera:** `PipeWire` + `WirePlumber` (portal-mediated camera/mic isolation).
- **Accessibility:** `Orca` screen reader, AT-SPI2, high-contrast theme, `prefers-reduced-motion`, full keyboard navigation (`Tab` / `Shift+Tab` / `Enter` / `Esc`).
- **Internationalization:** Default `en_US.UTF-8`, extensible `xkb` keyboard layouts and IANA timezones at install and in System Settings.
