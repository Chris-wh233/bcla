"""Shared client packaging and adapter selection."""
import argparse
import json
import os
from pathlib import Path
from importlib import import_module
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def initialize_config(filename):
    path = Path(filename).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x") as out:
            path.chmod(0o600)
            json.dump(dict(schema_version=1, default_server=None, servers={}), out, indent=2)
            out.write("\n")
    except FileExistsError:
        pass
    return path


def copy_package(source, package):
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "*.swp")
    for name in ("gateway", "runtime", "skills", "docs", "scripts"):
        shutil.copytree(source / name, package / name, ignore=ignore)
    for name in ("VERSION", "README.md", "server/README.md"):
        (package / name).parent.mkdir(exist_ok=True)
        shutil.copy2(source / name, package / name)


def main():
    action = sys.argv[1]
    parser = argparse.ArgumentParser(prog="./" + action + ".sh", allow_abbrev=False)
    parser.add_argument("--agent", choices=["codex", "dsh"])
    parser.add_argument("--home", default=os.environ.get("BCLA_HOME"))
    if action == "install":
        parser.add_argument("--prepare-only", action="store_true")
        parser.add_argument("--servers-file", default=os.environ.get("BCLA_SERVERS_FILE", "~/.config/bcla/servers.json"))
    opts = parser.parse_args(sys.argv[2:])
    if sys.version_info < (3, 7):
        parser.error("Python 3.7+ is required")
    target = opts.agent
    if not target and sys.stdin.isatty():
        choice = input("Select Agent: 1. Codex  2. DeepSeek Harness (DSH): ").strip()
        target = {"1":"codex", "2":"dsh", "codex":"codex", "dsh":"dsh"}.get(choice)
        if not target:
            parser.error("Choose codex or dsh")
    target = target or "codex"  # Preserve noninteractive installs.
    adapter = ROOT / "adapters" / target
    if target == "codex" and not getattr(opts, "prepare_only", False):
        if subprocess.call(["bash", "-c", 'source "$1"; check_codex "$2"', "check", str(adapter / "check.sh"), action]):
            sys.exit(1)
    if target == "codex" and sys.version_info < (3, 10):
        parser.error("Codex adapter requires Python 3.10+")
    if not opts.home and (target == "dsh" or action == "install"):
        opts.home = "~/.local/share/bcla"
    sys.path.insert(0, str(ROOT))
    module = "client" if target == "dsh" else action
    import_module(f"adapters.{target}.{module}").main(opts, action)


if __name__ == "__main__":
    main()
