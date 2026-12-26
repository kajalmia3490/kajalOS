# KAJAL OS — Download, Install & Customize Guide

This guide explains how anyone can **download KAJAL OS from GitHub, install it on a PC, and customize it to their own needs** while keeping full security and atomic rollback.

---

## Step 1: Build & Download the Installer ISO from GitHub

1. Open your GitHub repository → **Actions** tab → **KAJAL OS — CI, OCI Image & Installer ISO Release**.
2. Click **Run workflow**:
   - Choose `desktop_flavor`: **`gnome`** (recommended Wayland desktop), **`kde`**, or **`none`** (minimal CLI).
   - Keep `build_iso` checked.
3. When the workflow finishes, open **Releases** in your GitHub repository and download:
   - `install.iso`
   - `SHA256SUMS`
   - `kajal-os-0.1.0-alpha.cdx.json` (SBOM)

*(Alternatively, build locally in WSL2 Fedora with `sudo ./scripts/build-image.sh iso`.)*

---

## Step 2: Verify & Install on Another PC

1. Verify the checksum before flashing:
   ```bash
   sha256sum -c SHA256SUMS
   ```
2. Flash `install.iso` to a USB drive using **Fedora Media Writer**, **Rufus** (DD mode), **BalenaEtcher**, or **Ventoy**.
3. Boot the target PC in **UEFI mode** *(disable Secure Boot temporarily for alpha/dev builds unless you enrolled custom keys)*.
4. Follow the installer:
   - Choose language, keyboard layout, and timezone.
   - Enable **LUKS2 Full Disk Encryption** and save your **offline recovery key**.
   - Create your user account (`wheel` / admin).

---

## Step 3: Customize KAJAL OS Your Way

KAJAL OS supports **two clean customization layers** without breaking system integrity:

### Option A: Everyday User Customization (No Rebuilds Needed)
- **Install desktop apps safely in sandboxes:**
  ```bash
  flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
  flatpak install flathub org.mozilla.firefox org.keepassxc.KeePassXC
  ```
- **Customize permissions per app:** Use `flatpak override --user ...` or Privacy Center policies (`system/permissions/`).
- **Customize look & feel, keyboards, and accessibility:** Use standard GNOME/KDE Settings (themes, fonts, fractional scaling, `Orca` screen reader, keyboard shortcuts).
- **Customize firewall / VPN:** Add WireGuard profiles via NetworkManager or toggle lockdown via `nft -f /etc/kajal-os/firewall/kajal-lockdown.nft`.

### Option B: Power-User / Organization Custom OS Image (Immutable + Rollback)
Because KAJAL OS is `bootc`-based, you can derive your own personal OS image from [custom/Containerfile.custom](../custom/Containerfile.custom):

1. Edit `custom/Containerfile.custom` (add your favorite packages, wallpapers, or developer tools).
2. Build and switch atomically:
   ```bash
   podman build -f custom/Containerfile.custom -t localhost/kajal-custom:latest .
   sudo bootc switch --transport containers-storage localhost/kajal-custom:latest
   sudo systemctl reboot
   ```
3. If anything ever breaks, roll back in one command:
   ```bash
   sudo bootc rollback && sudo systemctl reboot
   ```
