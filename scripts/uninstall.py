"""Remove only BCLA-managed client files, never the shared data root."""

import argparse
import errno
import json
import os
from pathlib import Path
import shutil
import subprocess


def cleanup(home):
    market = home / "marketplace"
    plugins = market / "plugins"
    metadata = market / ".agents" / "plugins"
    packages = home / "packages"
    directories = (plugins, metadata, metadata.parent, market, packages)
    if any(path.is_symlink() for path in directories):
        raise SystemExit("Refusing to clean symlinked installation directories")

    link = plugins / "bcla"
    if link.is_symlink():
        link.unlink()
    index = metadata / "marketplace.json"
    if index.is_file() and not index.is_symlink():
        data = json.loads(index.read_text())
        if data.get("name") == "bcla-local" and [p.get("name") for p in data["plugins"]] == ["bcla"]:
            index.unlink()
    for package in packages.glob("bcla-*"):
        manifest = package / ".codex-plugin" / "plugin.json"
        if package.is_symlink() or not manifest.is_file():
            continue
        plugin = json.loads(manifest.read_text())
        if plugin.get("name") == "bcla" and "+codex." in plugin.get("version", ""):
            shutil.rmtree(package)
    for path in directories:
        try:
            path.rmdir()
        except OSError as error:
            if error.errno not in (errno.ENOENT, errno.ENOTEMPTY):
                raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--home", default=os.environ.get("BCLA_HOME"))
    args = parser.parse_args()
    listing = json.loads(subprocess.check_output(["codex", "plugin", "marketplace", "list", "--json"]))
    market = next((Path(m["root"]).resolve() for m in listing["marketplaces"]
                   if m["name"] == "bcla-local"), None)
    home = Path(args.home or (market.parent if market else "~/.local/share/bcla")).expanduser().resolve()
    if market and market != home / "marketplace":
        parser.error(f"Registered marketplace is {market}; check --home or BCLA_HOME")
    subprocess.run(["codex", "plugin", "remove", "bcla@bcla-local"], check=True)
    if market:
        subprocess.run(["codex", "plugin", "marketplace", "remove", "bcla-local"], check=True)
    cleanup(home)
