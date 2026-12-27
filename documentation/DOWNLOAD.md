# Download KAJAL OS (`v0.1.0-alpha`)

> *"Your Computer. Your Data. Your Privacy. Your Control."*

## Direct GitHub Links

| Artifact | Link | Notes |
| --- | --- | --- |
| **Installer ISO (`install.iso`) & `SHA256SUMS`** | https://github.com/kajalmia3490/kajalOS/releases | Download latest release assets (`install.iso`, `SHA256SUMS`, CycloneDX SBOM) |
| **Latest Release Redirect** | https://github.com/kajalmia3490/kajalOS/releases/latest | Resolves once the first ISO release is published |
| **Build / Trigger ISO Workflow** | https://github.com/kajalmia3490/kajalOS/actions/workflows/ci-and-release.yml | Click **Run workflow** → choose `gnome` or `kde` + `build_iso: true` |
| **OCI Container Image (GHCR)** | `ghcr.io/kajalmia3490/kajal-os:latest` | Used for `bootc switch` / `Containerfile.custom` downstream builds |
| **Source Code Repository** | https://github.com/kajalmia3490/kajalOS | Full auditable source code |

---

## Quick Verification & Install

1. Download `install.iso` (or all `install.iso.part-*` files if split for GitHub's 2 GiB asset limit) and `SHA256SUMS` from **Releases**.
   - If downloaded as `install.iso.part-*`, combine them first:
     - **Windows (`cmd`):** `copy /b install.iso.part-* install.iso`
     - **Linux:** `cat install.iso.part-* > install.iso`
2. Verify checksum:
   - **Windows PowerShell:** `Get-FileHash .\install.iso -Algorithm SHA256`
   - **Linux:** `sha256sum -c SHA256SUMS`
3. Flash to an 8 GB+ USB drive using Rufus (DD mode), BalenaEtcher, or Fedora Media Writer.
4. Follow the full step-by-step walkthrough in [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md) and customize afterward via [CUSTOMIZE.md](CUSTOMIZE.md).
