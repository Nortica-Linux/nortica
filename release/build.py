#!/usr/bin/env python3
"""Build a self-contained transition script and a cumulative update manifest."""
import base64
import hashlib
import json
from pathlib import Path
import runpy
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "release-assets"


def build(tag):
    cli = runpy.run_path(str(ROOT / "lib/nortica"))
    current = (ROOT / "lib/version").read_text().strip()
    if tag != "v" + current:
        raise ValueError("Tag does not match lib/version")
    OUT.mkdir(exist_ok=True)
    manifest = json.loads((ROOT / "release/history.json").read_text())
    cli["chain"](manifest, cli["BASE"], current)
    for entry in manifest["updates"]:
        name = f"update-{entry['version']}.py"
        data = (ROOT / "release" / name).read_bytes()
        entry["sha256"] = hashlib.sha256(data).hexdigest()
        (OUT / name).write_bytes(data)
        if not entry["summary"].strip() or not isinstance(entry["config_diff"], str):
            raise ValueError("Each release requires a summary and configuration review")
    (OUT / "updates.json").write_text(json.dumps(manifest, indent=2) + "\n")
    if current == cli["BASE"]:
        desktop = ROOT / "config/scripts/help-shortcuts"
        files = [ROOT / "lib/nortica", ROOT / "upgrade-nvidia.py",
                 ROOT / "config/dotfiles/hypr/hyprland.lua"]
        for label in ("help", "ticket"):
            files += [desktop / "desktop-files" / f"nortica-{label}.desktop",
                      desktop / "pngs" / f"nortica-{label}.png"]
        assets = {path.name: base64.b64encode(zlib.compress(path.read_bytes())).decode() for path in files}
        script = (ROOT / "release/migration.py").read_text().replace(
            "ASSETS = {}", "ASSETS = {k: zlib.decompress(base64.b64decode(v)) for k,v in " +
            repr(assets) + ".items()}")
        destination = OUT / "debianzfs-to-nortica.py"
        destination.write_text(script)
        destination.chmod(0o755)
        (OUT / (destination.name + ".sha256")).write_text(
            hashlib.sha256(destination.read_bytes()).hexdigest() + "  " + destination.name + "\n")


if __name__ == "__main__":
    build(sys.argv[1])
