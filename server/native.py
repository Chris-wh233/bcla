#!/usr/bin/env python3
"""Explicit advanced installation into a native directory; never a Docker fallback."""

import argparse
import json
from pathlib import Path
import shutil
import sqlite3
import sys

from check_host import check


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "install"])
    parser.add_argument("--home", required=True)
    args = parser.parse_args()
    home = Path(args.home).expanduser().resolve()
    check(str(home), mode="native")
    missing = [name for name in ("git", "curl", "rg", "tar", "make", "patch", "sh") if not shutil.which(name)]
    if missing:
        parser.exit(1, "Missing native service tools: " + ", ".join(missing) + "\n")
    database = home / "records.sqlite3"
    if database.exists():
        with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
            try:
                identity = db.execute("SELECT value FROM metadata WHERE key='instance_id'").fetchone()
            except sqlite3.OperationalError:
                identity = None
        if not identity:
            parser.exit(1, "Legacy data requires explicit offline migration/backup; choose a separate home for a new service.\n")
    if args.action == "install":
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root / "runtime"))
        from store import Store
        identity = Store(home).instance_id
        print(json.dumps(dict(instance_id=identity, configuration=dict(transport="local-native", root=str(root), home=str(home), python=sys.executable))))
    else:
        print("Native service prerequisites passed; no data was created.")


if __name__ == "__main__":
    main()
