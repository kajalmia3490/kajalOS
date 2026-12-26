#!/usr/bin/env python3
"""KAJAL OS — CycloneDX 1.5 SBOM Generator for First-Party Rust & Frontend Packages (Phase 12)."""

from __future__ import annotations

import json
import pathlib
import tomllib
from datetime import datetime, timezone

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def collect_components() -> list[dict]:
    components: list[dict] = []

    workspace_toml = tomllib.loads((REPO_ROOT / "services/Cargo.toml").read_text(encoding="utf-8"))
    ws_pkg = workspace_toml.get("workspace", {}).get("package", {})
    default_version = ws_pkg.get("version", "0.1.0")
    default_license = ws_pkg.get("license", "Apache-2.0")

    for member in workspace_toml.get("workspace", {}).get("members", []):
        cargo_path = REPO_ROOT / "services" / member / "Cargo.toml"
        data = tomllib.loads(cargo_path.read_text(encoding="utf-8"))
        pkg = data.get("package", {})
        components.append(
            {
                "type": "application" if (REPO_ROOT / "services" / member / "src/main.rs").is_file() else "library",
                "name": pkg.get("name", member),
                "version": default_version if isinstance(pkg.get("version"), dict) else pkg.get("version", default_version),
                "licenses": [{"license": {"id": default_license}}],
                "purl": f"pkg:cargo/{pkg.get('name', member)}@{default_version}",
            }
        )

    pc_pkg = json.loads((REPO_ROOT / "privacy-center/package.json").read_text(encoding="utf-8"))
    components.append(
        {
            "type": "application",
            "name": pc_pkg["name"],
            "version": pc_pkg["version"],
            "purl": f"pkg:npm/{pc_pkg['name']}@{pc_pkg['version']}",
        }
    )
    for dep, ver in sorted(pc_pkg.get("dependencies", {}).items()):
        components.append(
            {
                "type": "library",
                "name": dep,
                "version": ver.lstrip("^~"),
                "purl": f"pkg:npm/{dep}@{ver.lstrip('^~')}",
            }
        )

    return components


def generate_sbom(output_path: pathlib.Path | None = None) -> dict:
    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "component": {
                "type": "operating-system",
                "name": "kajal-os",
                "version": "0.1.0-alpha",
            },
        },
        "components": collect_components(),
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(bom, indent=2) + "\n", encoding="utf-8")
    return bom


def main() -> int:
    out = REPO_ROOT / "build/out/kajal-os-0.1.0-alpha.cdx.json"
    bom = generate_sbom(out)
    print(f"Generated CycloneDX SBOM ({len(bom['components'])} components): {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
