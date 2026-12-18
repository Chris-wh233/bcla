"""Local/SSH connection adapters and a bounded JSON-lines MCP connection."""

import json
import os
from pathlib import Path
import queue
import shlex
import subprocess
import sys
import tempfile
import threading
import time

from config import ConnectionError


def command(entry, program=None):
    env = dict(os.environ)
    env.pop("DOCKER_CONTEXT", None)
    env["DOCKER_HOST"] = "unix:///var/run/docker.sock"
    transport = entry["transport"]
    if transport == "local-native":
        root = Path(entry["root"]).expanduser().resolve()
        env["BCLA_HOME"] = str(Path(entry["home"]).expanduser().resolve())
        env["BCLA_SERVICE_MODE"] = "native"
        return [entry.get("python", sys.executable), str(root / "runtime" / ("server.py" if program is None else program[0])), *(program[1:] if program else [])], env
    remote = ["docker", "--host", "unix:///var/run/docker.sock", "exec", "-i", entry.get("container", "bcla-server"),
              *(["python3", "/opt/bcla/runtime/" + program[0], *program[1:]] if program else ["/usr/local/bin/bcla-server-stdio"])]
    if transport == "local-docker":
        return remote, env
    argv = ["ssh", "-T", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=15",
            "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=3"]
    if "port" in entry:
        argv += ["-p", str(entry["port"])]
    if "user" in entry:
        argv += ["-l", entry["user"]]
    auth = entry.get("auth", {"method": "agent"})
    if auth["method"] == "password":
        secret = auth.get("password") or os.environ.get(auth.get("password_env", ""))
        if not secret:
            raise ConnectionError("CREDENTIAL_UNAVAILABLE", "SSH password reference is unavailable")
        env.update(SSH_ASKPASS=str(Path(__file__).with_name("askpass.py")), SSH_ASKPASS_REQUIRE="force",
                   DISPLAY=env.get("DISPLAY", "bcla"), BCLA_SSH_SECRET=secret)
        argv += ["-o", "BatchMode=no", "-o", "NumberOfPasswordPrompts=1",
                 "-o", "PreferredAuthentications=password,keyboard-interactive"]
    else:
        argv += ["-o", "BatchMode=yes"]
        if auth["method"] == "key":
            if not auth.get("identity_file"):
                raise ConnectionError("INVALID_CONFIG", "key authentication requires identity_file")
            argv += ["-i", str(Path(auth["identity_file"]).expanduser()), "-o", "IdentitiesOnly=yes"]
    return [*argv, entry["host"], shlex.join(remote)], env


class Connection:
    def __init__(self, entry):
        self.entry = entry
        self.counter = 0

    def __enter__(self):
        argv, env = command(self.entry)
        self.errors = tempfile.TemporaryFile()
        try:
            self.process = subprocess.Popen(argv, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=self.errors, start_new_session=True)
        except OSError:
            self.errors.close()
            raise ConnectionError("CONNECTION_FAILED", "Cannot start connection command") from None
        self.responses = queue.Queue(maxsize=32)
        def read_responses():
            while True:
                line = self.process.stdout.readline(8 * 1024 * 1024 + 1)
                try:
                    self.responses.put(line, timeout=1)
                except queue.Full:
                    return
                if not line or len(line) > 8 * 1024 * 1024:
                    return
        self.reader = threading.Thread(target=read_responses, daemon=True)
        self.reader.start()
        try:
            result = self.rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={}, clientInfo={"name": "bcla-gateway", "version": "1"}))
            if result.get("serverInfo", {}).get("name") != "bcla":
                raise ConnectionError("NOT_BCLA", "Endpoint is not a BCLA server")
            self.send(dict(jsonrpc="2.0", method="notifications/initialized"))
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def send(self, payload):
        try:
            self.process.stdin.write((json.dumps(payload) + "\n").encode())
            self.process.stdin.flush()
        except (BrokenPipeError, OSError):
            self.failed()

    def failed(self):
        self.errors.seek(0)
        message = self.errors.read(16384).decode(errors="replace").lower()
        if "permission denied" in message or "authentication failed" in message:
            code = "AUTH_OR_PERMISSION_FAILED"
        elif "no such container" in message or "is not running" in message:
            code = "SERVICE_NOT_RUNNING"
        elif "host key verification failed" in message:
            code = "HOST_KEY_UNVERIFIED"
        else:
            code = "CONNECTION_FAILED"
        raise ConnectionError(code, "Cannot communicate with the configured BCLA service; no fallback was attempted")

    def rpc(self, method, params=None):
        self.counter += 1
        self.send(dict(jsonrpc="2.0", id=self.counter, method=method, params=params or {}))
        deadline = time.monotonic() + 120
        while True:
            remaining = deadline - time.monotonic()
            try:
                line = self.responses.get(timeout=max(0, remaining))
            except queue.Empty:
                raise ConnectionError("CONNECTION_TIMEOUT", "Request timed out; inspect execution before retrying") from None
            if not line:
                self.failed()
            if len(line) > 8 * 1024 * 1024:
                raise ConnectionError("PROTOCOL_ERROR", "Response too large")
            try:
                response = json.loads(line)
            except ValueError:
                raise ConnectionError("PROTOCOL_ERROR", "Invalid MCP response") from None
            if response.get("id") != self.counter:
                continue
            if "error" in response:
                raise ConnectionError("PROTOCOL_ERROR", "Backend rejected the MCP request")
            return response["result"]

    def call(self, name, arguments):
        result = self.rpc("tools/call", dict(name=name, arguments=arguments))
        if result.get("isError"):
            payload = result.get("structuredContent", {})
            raise ConnectionError("BACKEND_ERROR", payload.get("message", "Backend tool failed"))
        return result["structuredContent"]

    def __exit__(self, *args):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.reader.join(timeout=2)
        self.process.stdout.close()
        self.errors.close()
