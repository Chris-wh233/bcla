#!/usr/bin/env python3
"""Opt-in isolated real Docker integration; no existing services/data are reused."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gateway"))
from main import Gateway
from registry import Registry


def docker(*args):
    return subprocess.check_output(["docker", "--host", "unix:///var/run/docker.sock", *args], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--service-image", required=True, help="Existing locally built BCLA service image")
    parser.add_argument("--helper-image", required=True, help="Existing local Linux/LoongArch helper image")
    options = parser.parse_args()
    containers = []
    gateway = None
    task = None
    with tempfile.TemporaryDirectory(prefix="bcla-gateway-smoke-") as tmp:
        root = Path(tmp)
        config = root / "servers.json"
        servers = {}
        try:
            for alias in ("one", "two"):
                name = "bcla-gateway-smoke-" + uuid.uuid4().hex[:12]
                home = root / alias
                home.mkdir()
                docker("run", "--detach", "--init", "--pull=never", "--name", name,
                       "--label", "bcla.integration=true", "--mount", f"type=bind,source={home},target={home}",
                       "--mount", "type=bind,source=/var/run/docker.sock,target=/var/run/docker.sock",
                       "--env", f"BCLA_HOME={home}", options.service_image)
                containers.append((name, home))
                servers[alias] = dict(transport="local-docker", container=name)
            config.write_text(json.dumps(dict(schema_version=1, default_server="one", servers=servers)))
            gateway = Gateway(config, Registry(root / "client.sqlite3"))
            one = gateway.call("server_probe", {"server_id": "one"})
            two = gateway.call("server_probe", {"server_id": "two"})
            assert one["ready"] and two["ready"]
            assert one["instance_id"] != two["instance_id"]
            task = gateway.call("task_open", dict(action="create", request_key="smoke-create", goal={"purpose": "isolated integration"}))
            payload = dict(schema_version=1, default_server="two", servers=servers)
            config.write_text(json.dumps(payload))
            assert gateway.call("task_context", {"task_id": task["id"]})["server"]["server_id"] == "one"
            assert gateway.call("task_open", dict(action="create", request_key="smoke-create", goal={"purpose": "isolated integration"}))["id"] == task["id"]
            source = root / "binary"
            source.write_bytes(b"\x00test-payload\xff")
            remote = task["workspace"] + "/input.bin"
            gateway.call("file_transfer", dict(task_id=task["id"], direction="upload", local_path=str(source), server_path=remote))
            output = root / "download.bin"
            gateway.call("file_transfer", dict(task_id=task["id"], direction="download", local_path=str(output), server_path=remote))
            assert output.read_bytes() == source.read_bytes()
            environment = gateway.call("environment_ensure", dict(task_id=task["id"], name="smoke", image=options.helper_image))
            job = gateway.call("environment_exec", dict(task_id=task["id"], environment_id=environment["id"], request_key="smoke-exec",
                command="set -eu; test -S /var/run/docker.sock; test -f input.bin; printf gateway-smoke-passed", timeout_seconds=30))
            deadline = time.monotonic() + 60
            while True:
                result = gateway.call("execution_read", dict(task_id=task["id"], execution_id=job["id"]))
                if result["execution"]["status"] not in {"STARTING", "RUNNING"}:
                    break
                if time.monotonic() > deadline:
                    raise RuntimeError("Integration execution did not finish")
                time.sleep(.1)
            assert result["execution"]["status"] == "SUCCEEDED", result
            assert "gateway-smoke-passed" in result["output"]
            metadata = gateway.call("service_exec", dict(task_id=task["id"], purpose="export", request_key="export-meta",
                command='git --version && make --version && patch --version && printf metadata-smoke-passed', timeout_seconds=30))
            deadline = time.monotonic() + 60
            while True:
                result = gateway.call("execution_read", dict(task_id=task["id"], execution_id=metadata["id"]))
                if result["execution"]["status"] not in {"STARTING", "RUNNING"}:
                    break
                if time.monotonic() > deadline:
                    raise RuntimeError("Service metadata operation did not finish")
                time.sleep(.1)
            assert result["execution"]["status"] == "SUCCEEDED", result
            current = gateway.call("task_open", dict(action="get", task_id=task["id"]))
            paused = gateway.call("task_checkpoint", dict(task_id=task["id"], expected_revision=current["revision"],
                changes={"status":"PAUSED", "checkpoint":{"next":"resume isolated test"}}))
            resumed_gateway = Gateway(config, Registry(root / "client.sqlite3"))
            resumed = resumed_gateway.call("task_checkpoint", dict(task_id=task["id"], expected_revision=paused["revision"],
                changes={"status":"ACTIVE"}))
            assert resumed["server"]["server_id"] == "one"
            assert resumed["status"] == "ACTIVE"
            print("PASS: two real services, identities, default isolation, creation retry, binary transfer, helper execution and metadata tools")
        finally:
            cleanup_errors = []
            if task and gateway:
                try:
                    gateway.call("environment_cleanup", {"task_id": task["id"]})
                except Exception as error:
                    cleanup_errors.append(str(error))
            for name, home in containers:
                try:
                    docker("exec", name, "python3", "-c",
                           "import os,shutil; from pathlib import Path; "
                           "[(shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()) "
                           "for p in Path(os.environ['BCLA_HOME']).iterdir()]")
                except Exception as error:
                    cleanup_errors.append(str(error))
                finally:
                    docker("rm", "-f", name)
            if cleanup_errors:
                raise RuntimeError("Smoke cleanup incomplete: " + "; ".join(cleanup_errors))
            else:
                print("Removed only smoke-test services, helpers and temporary task data; images were retained.")


if __name__ == "__main__":
    main()
