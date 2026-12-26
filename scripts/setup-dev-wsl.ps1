<#
.SYNOPSIS
  Safe Windows 11 development environment helper for KAJAL OS (Phase 2+).
  Defaults to -DryRun so nothing is modified unless you explicitly run with -Apply in an elevated shell.
#>
param(
    [switch]$Apply
)

$ErrorActionPreference = "Stop"

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)

$hostCommands = @(
    "wsl --install -d FedoraLinux-44"
)

$guestCommands = @(
    "sudo dnf install -y podman qemu-system-x86-core qemu-img edk2-ovmf swtpm swtpm-tools nftables rust cargo gcc pkgconf-pkg-config openssl-devel dbus-devel sqlite-devel python3",
    "sudo podman info",
    "cargo --version && rustc --version && qemu-system-x86_64 --version"
)

Write-Host "=== KAJAL OS Phase 2 Dev Environment Setup ==="
Write-Host "Admin elevated: $isAdmin"
Write-Host "Mode:           $(if ($Apply) { 'APPLY' } else { 'DRY-RUN (no changes made)' })"
Write-Host ""
Write-Host "Step 1 — Host (Elevated Windows PowerShell, reboot may be required):"
$hostCommands | ForEach-Object { Write-Host "  $_" }
Write-Host ""
Write-Host "Step 2 — Inside WSL2 Fedora shell (after Step 1 & reboot):"
$guestCommands | ForEach-Object { Write-Host "  $_" }

if (-not $Apply) {
    Write-Host ""
    Write-Host "Re-run with -Apply in an elevated PowerShell when ready to install WSL2."
    exit 0
}

if (-not $isAdmin) {
    Write-Error "ERROR: -Apply requires an elevated (Administrator) PowerShell session."
    exit 1
}

Write-Host "Running: wsl --install -d FedoraLinux-44"
wsl --install -d FedoraLinux-44
Write-Host "After reboot/setup completes, open Fedora WSL2 and run the Step 2 commands above."
