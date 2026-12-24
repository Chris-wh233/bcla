"""Bounded streaming transfers through the same configured server connection."""

import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import threading
import tarfile

from config import ConnectionError
from transport import command
from transfer import pack, unpack, publish


def transfer(entry, instance_id, direction, local_path, remote_path):
    if direction not in {"upload", "download"}:
        raise ValueError("Unknown transfer direction")
    local = Path(local_path).expanduser().absolute()
    argv, env = command(entry, ["transfer.py", "receive" if direction == "upload" else "send", instance_id, remote_path])
    staging = None
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(argv, env=env, stdin=subprocess.PIPE if direction == "upload" else subprocess.DEVNULL,
                                   stdout=subprocess.PIPE if direction == "download" else subprocess.DEVNULL,
                                   stderr=errors, start_new_session=True)
        def stop():
            try:
                if os.name == "posix":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
            except ProcessLookupError:
                pass
        timer = threading.Timer(3600, stop)
        timer.daemon = True
        timer.start()
        try:
            if direction == "upload":
                pack(local, process.stdin)
                process.stdin.close()
            else:
                staging = unpack(process.stdout, local, commit=False)
                process.stdout.close()
            if process.wait() != 0:
                raise ConnectionError("TRANSFER_FAILED", "Server transfer failed; no local partial output was published")
            if staging:
                publish(staging / "payload", local)
            return dict(direction=direction, local_path=str(local), server_path=remote_path)
        except (BrokenPipeError, tarfile.TarError):
            raise ConnectionError("TRANSFER_FAILED", "Transfer interrupted or invalid archive") from None
        finally:
            timer.cancel()
            if process.poll() is None:
                stop()
            process.wait()
            for stream in (process.stdin, process.stdout):
                if stream and not stream.closed:
                    stream.close()
            if staging:
                shutil.rmtree(staging, ignore_errors=True)
