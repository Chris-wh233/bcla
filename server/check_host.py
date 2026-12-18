#!/usr/bin/env python3
"""Read-only deployment preflight; checks the host, never the service image."""

import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess


def run(argv):
    return subprocess.check_output(argv, text=True, stderr=subprocess.DEVNULL, timeout=15,
                                   env=dict(os.environ, LC_ALL="C")).strip()


def host_abi():
    if platform.system() != "Linux" or platform.machine() not in {"loongarch64", "loong64"}:
        raise ValueError("Server requires native Linux/LoongArch64")
    try:
        libc = run(["getconf", "GNU_LIBC_VERSION"])
    except (OSError, subprocess.SubprocessError):
        raise ValueError("Cannot confirm host glibc (musl is not supported)") from None
    if not libc.startswith("glibc "):
        raise ValueError("Server requires glibc; musl is not supported")
    new = Path("/lib64/ld-linux-loongarch-lp64d.so.1").is_file()
    old = Path("/lib64/ld.so.1").is_file()
    if new and old:
        binary = shutil.which("ls")
        if not binary or not shutil.which("readelf"):
            raise ValueError("Both loaders exist; install readelf/binutils to inspect host ls")
        output = run(["readelf", "-lW", str(Path(binary).resolve())])
        if "[Requesting program interpreter: /lib64/ld-linux-loongarch-lp64d.so.1]" not in output:
            raise ValueError("Host ls does not use the ABI2.0 glibc interpreter")
    elif not new:
        raise ValueError("ABI1.0 is unsupported" if old else "Cannot confirm the ABI2.0 loader")


def check(data_dir, action="up", mode="container"):
    host_abi()
    required = ["bash", "docker", "mkdir", "realpath", "sha256sum"]
    missing = [tool for tool in required if not shutil.which(tool)]
    if missing:
        raise ValueError("Missing host commands: " + ", ".join(missing))
    info = json.loads(run(["docker", "--host", "unix:///var/run/docker.sock", "info", "--format", "{{json .}}"]))
    if info.get("OSType") != "linux" or info.get("Architecture") not in {"loong64", "loongarch64"}:
        raise ValueError("Docker must use the host Linux/LoongArch64 daemon")
    path = Path(data_dir).expanduser().resolve()
    if path == Path("/"):
        raise ValueError("BCLA_HOME cannot be /")
    ancestor = path
    while not ancestor.exists():
        ancestor = ancestor.parent
    if not ancestor.is_dir() or not os.access(ancestor, os.W_OK | os.X_OK):
        raise ValueError("Data directory/parent is not writable")
    database = path / "records.sqlite3"
    if database.exists():
        with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
            try:
                registered = db.execute("SELECT value FROM metadata WHERE key='instance_id'").fetchone()
                owner = db.execute("SELECT value FROM metadata WHERE key='deployment_mode'").fetchone()
            except sqlite3.OperationalError:
                registered = None
                owner = None
        if not registered:
            raise ValueError("Legacy task data requires explicit offline migration/backup; choose a separate BCLA_DATA_DIR")
        if owner and owner[0] != mode:
            raise ValueError("Data belongs to a different deployment mode; choose a separate directory or explicit offline migration")
    return dict(ready=True, abi="ABI2.0", libc="glibc", data_dir=str(path),
                optional={"git": bool(shutil.which("git")), "readelf": bool(shutil.which("readelf"))}, action=action)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=os.environ.get("BCLA_DATA_DIR", "~/.local/share/bcla"))
    parser.add_argument("--action", default="check", choices=["check", "up", "build", "deploy"])
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.data_dir, args.action)))
    except (OSError, ValueError, sqlite3.DatabaseError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Server preflight failed: {error}\n")


if __name__ == "__main__":
    main()
