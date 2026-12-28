#!/usr/bin/env python3
"""Stream one file/directory without JSON payloads or partial destination files."""

import argparse
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile
import tempfile


def pack(source, output):
    source = Path(source)
    if not source.exists() or source.is_symlink():
        raise ValueError("Transfer source must be an existing regular file/directory")
    with tarfile.open(fileobj=output, mode="w|") as archive:
        archive.add(source, arcname="payload", recursive=True)


def inside(path, root):
    return path == root or root in path.parents


def unpack(source, destination, max_bytes=20 * 1024**3, commit=True):
    destination = Path(destination).absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Transfer destination already exists")
    if not destination.parent.is_dir():
        raise ValueError("Create the destination parent before transfer")
    staging = Path(tempfile.mkdtemp(prefix=".bcla-transfer-", dir=destination.parent))
    total, entries = 0, 0
    try:
        with tarfile.open(fileobj=source, mode="r|*") as archive:
            for member in archive:
                entries += 1
                parts = PurePosixPath(member.name).parts
                if entries > 1000000 or not parts or parts[0] != "payload" or ".." in parts or member.name.startswith("/"):
                    raise ValueError("Invalid archive member path or entry limit")
                target = staging.joinpath(*parts)
                if not inside(target.resolve(), staging):
                    raise ValueError("Archive link escapes destination")
                target.parent.mkdir(parents=True, exist_ok=True)
                if member.isdir():
                    target.mkdir(exist_ok=True)
                elif member.isfile():
                    total += member.size
                    if total > max_bytes:
                        raise ValueError("Transfer exceeds byte limit")
                    with archive.extractfile(member) as reader, target.open("xb") as writer:
                        shutil.copyfileobj(reader, writer, length=1024 * 1024)
                elif member.issym():
                    link = Path(member.linkname)
                    if link.is_absolute() or not inside((target.parent / link).resolve(), staging / "payload"):
                        raise ValueError("Archive symlink escapes payload")
                    target.symlink_to(member.linkname)
                else:
                    raise ValueError("Special files and hardlinks are not supported; archive them before transfer")
                if not member.issym():
                    target.chmod(member.mode & 0o777)
        payload = staging / "payload"
        if not payload.exists():
            raise ValueError("Missing transfer payload")
        if commit:
            publish(payload, destination)
        else:
            return staging
    finally:
        if commit or sys.exc_info()[0] is not None:
            shutil.rmtree(staging, ignore_errors=True)


def publish(payload, destination):
    # Linux renameat2 provides atomic no-replace for both directories and files.
    import ctypes
    if os.name == "nt":
        os.rename(payload, destination)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    if not hasattr(libc, "renameat2"):
        raise ValueError("Atomic directory transfer requires renameat2")
    if libc.renameat2(-100, os.fsencode(payload), -100, os.fsencode(destination), 1):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(destination))


def main():
    from store import Store
    from service import path_in_home
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["send", "receive"])
    parser.add_argument("instance_id")
    parser.add_argument("path")
    args = parser.parse_args()
    store = Store()
    if store.instance_id != args.instance_id:
        raise ValueError("INSTANCE_CHANGED: transfer refused")
    path = path_in_home(store, args.path, write=args.action == "receive")
    if args.action == "send":
        pack(path, sys.stdout.buffer)
    else:
        unpack(sys.stdin.buffer, path)


if __name__ == "__main__":
    main()
