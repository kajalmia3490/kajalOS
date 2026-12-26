# KAJAL OS — Complete User Interface Specification

This document defines the complete **12-surface User Interface architecture** of **KAJAL OS**, designed around minimalism, keyboard accessibility, Wayland isolation, and strict data honesty.

> **Core UI Invariant:** Never display simulated security scores, synthetic alerts, or fake "100% Protected" badges. Every status indicator reads strictly from real privileged daemons (`kajal-permd`, `kajal-netd`, `kajal-updated`, `kajal-threatd`, `kajal-status`) over authenticated `AF_UNIX` / D-Bus + Polkit IPC, and renders **`unavailable`** if disconnected.

---

## UI Architecture Overview

```mermaid
flowchart LR
  Shell["Wayland Desktop Shell"] --> Launcher["4. Application Launcher"]
  Shell --> TopBar["Top Security Bar (Cam/Mic/Lockdown)"]
  TopBar --> Privacy["7. Privacy Center (12 Views)"]
  TopBar --> Security["8. Security Center"]
  TopBar --> Net["9. Network Manager"]
  Shell --> Files["5. File Manager"]
  Shell --> Settings["6. System Settings"]
  Shell --> Updates["10. Update Manager"]
  Shell --> Store["11. Software Center (Flatpak)"]
  Boot["Boot / Auth"] --> Login["2. Login Screen"]
  Boot --> Lock["3. Lock Screen"]
  Boot --> Recovery["12. Recovery Interface"]
```

---

## 1. Desktop Environment (Wayland-Only Shell)

- **Display Server:** Pure Wayland (`enable_x11_session = false`, `enable_xwayland_by_default = false`).
- **Top Panel Layout:**
  ```text
  +------------------------------------------------------------------------+
  | [KAJAL] Apps  |  [Shield: Enforcing] [FW: Active] [Cam: Off] [Mic: Off]|
  |               |  [Emergency Lockdown]  [En_US]  [14:30 UTC]  [Power]   |
  +------------------------------------------------------------------------+
  ```
- **Live Hardware Privacy Indicators:** Persistent, unspoofable top-bar pills when PipeWire/portal opens a camera, microphone, or screen-cast stream.
- **Keyboard Shortcuts:** `Super` (Launcher), `Super+L` (Lock Screen), `Ctrl+Shift+L` (Prompt Emergency Network Lockdown), `Tab`/`Shift+Tab` full focus navigation.

---

## 2. Login Screen

- **Behavior:** No guest account, no automatic login by default, user list optional/hideable for enterprise privacy.
- **Controls:** Username/Password, **Keyboard Layout** (`us`, `gb`, `de`, `fr`, `es`, `jp`, `bd`), **Accessibility Menu** (`Orca` screen reader, High Contrast, Large Text), Power/Restart/Recovery entry.

---

## 3. Lock Screen

- **Behavior:** Blanks screen on idle, hides notification message previews by default, and enforces `USBGuard` reject policy for newly attached USB devices while locked.
- **Unlock:** Password / PAM authentication; optional FIDO2/hardware token support.

---

## 4. Application Launcher

```text
+--------------------------------------------------+
| Search apps...                              [Esc]|
+--------------------------------------------------+
| [App Icon] Firefox        [Sandboxed: Flatpak]   |
| [App Icon] KeePassXC      [Sandboxed: Offline]   |
| [App Icon] Privacy Center [System Core]          |
+--------------------------------------------------+
```
- Displays each application's isolation badge (`Sandboxed: Flatpak`, `Offline`, or `Host Privileged`).

---

## 5. File Manager

- **Isolation:** Sandboxed apps access user-chosen files solely via `xdg-desktop-portal-filechooser` (never ambient `~` access).
- **Removable Media:** USB block drives are **not auto-mounted** (`UDISKS_AUTO=0`); clicking a drive prompts explicit mount confirmation and optional encryption.

---

## 6. System Settings

- **Sections:** Language & Region (`en_US.UTF-8` default), Keyboard Layouts, Time Zone (IANA), Displays & HiDPI Scaling, Power Profiles (`balanced` / `power-saver`), Accessibility (`Orca`, AT-SPI2, High Contrast, Reduced Motion), and **Privacy/Telemetry (`Disabled by Default`)**.

---

## 7. Privacy Center (`privacy-center/`, React + TypeScript)

```text
+----------------------+---------------------------------------------------+
| KAJAL OS             | [!] Banner if daemon bridge is disconnected       |
| Privacy Center       |                                                   |
|----------------------| Security Overview                                 |
| > 1. Overview        | +--------------+ +--------------+ +-------------+ |
|   2. App Permissions | | SELinux MAC  | | Firewall     | | Base Image  | |
|   3. Network Activity| | enforcing    | | active       | | bootc       | |
|   4. Camera Activity | +--------------+ +--------------+ +-------------+ |
|   5. Mic Activity    | +--------------+ +--------------+ +-------------+ |
|   6. File Access     | | Encryption   | | Secure Boot  | | USBGuard    | |
|   7. Encryption      | | detected     | | enabled      | | active      | |
|   8. Firewall        | +--------------+ +--------------+ +-------------+ |
|   9. Integrity       |                                                   |
|  10. Security Events |                                                   |
|  11. Privacy Settings|                                                   |
|  12. Recommendations |                                                   |
+----------------------+---------------------------------------------------+
```
- All **12 views** implemented in [App.tsx](file:///d:/Home/KAJAL%20WORKSPACE/Development/kajalOS/privacy-center/src/App.tsx).
- Per-app permission matrix supports `Allow`, `Deny`, `Ask Every Time`, `Temporary (TTL)`, **Permission History**, and **Immediate Revocation** (authenticated via Polkit `org.kajalos.permd.*`).

---

## 8. Security Center

- **Firewall & Rules:** Inspects `table inet kajal`, manages blocked IPs/domains (`kajal-netd`), and displays rate-limited `KAJAL-FW-IN-DROP` events.
- **USB & Devices:** Approves/rejects newly connected USB devices (`USBGuard` + `kajal-threatd`).
- **Integrity & Advisories:** Displays AIDE integrity check results, CycloneDX SBOM component inventory, and CVE advisory matches (honestly noting signature scanners do not catch all malware).

---

## 9. Network Manager

- **Controls:** Wi-Fi / Ethernet status, **DNS-over-TLS (`DNSOverTLS=yes`)** indicator, **WireGuard** tunnel toggle (`org.kajalos.netd.wireguard`), and **Emergency Network Lockdown** switch (`kajal-lockdown.nft` dropping all non-loopback traffic).

---

## 10. Update Manager

- **Controls:** Displays current `bootc` image & `sha256` digest, signature verification status (`cosign`), staged next-boot update (`org.kajalos.updated.stage`), and one-click **Rollback to Previous Deployment** (`bootc rollback`).
- Enforces monotonic version anti-downgrade policy (`allow_downgrade = false`).

---

## 11. Software Center

- **Policy:** Flatpak-first verified catalog.
- **Pre-Install Permission Card:** Before installing any app, clearly lists its requested sandbox permissions (Network, Filesystem, Camera, Microphone, Devices) from Flatpak metadata so users consent transparently.

---

## 12. Recovery Interface (`recovery/kajal-recovery.target`)

- **Boot Menu Entry:** Signed recovery target (`kajal-recovery.target`).
- **Capabilities:**
  1. Unlock LUKS2 root/home volume using the **offline recovery key** (`cryptsetup open`).
  2. Re-enroll TPM 2.0 + PIN (`systemd-cryptenroll`).
  3. Trigger atomic OS rollback (`bootc rollback`) if an update or custom image fails to boot.
