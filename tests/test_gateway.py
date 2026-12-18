import concurrent.futures
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gateway"))
sys.path.insert(0, str(ROOT / "runtime"))
from config import Config, ConnectionError
from registry import Registry
from main import Gateway
from store import Store
from server import Server
from service import Service, path_in_home
from transport import Connection, command
from transfer import pack, unpack
from transfers import transfer


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.config = self.root / "servers.json"
        self.stores = {name: Store(self.root / name) for name in ("one", "two")}
        self.backends = {name: Server(store) for name, store in self.stores.items()}
        self.requests = []
        self.write_config("one")
        owner = self
        class FakeConnection:
            def __init__(self, entry):
                self.name = entry["container"]
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def call(self, name, arguments):
                owner.requests.append((self.name, name, arguments))
                if name == "server_info":
                    return dict(service="bcla", api_version=1, instance_id=owner.stores[self.name].instance_id,
                                capabilities=["tasks", "files", "service_exec", "transfer-v1"], ready=True, writable=True)
                return owner.backends[self.name].call(name, arguments)
        self.connector = FakeConnection
        self.gateway = Gateway(self.config, Registry(self.root / "client.sqlite3"), self.connector)

    def write_config(self, default):
        self.config.write_text(json.dumps(dict(schema_version=1, default_server=default,
            servers={name: dict(transport="local-docker", container=name) for name in ("one", "two")})))

    def create(self, name=None, key="create-one"):
        args = dict(action="create", goal={"project": "example"}, request_key=key)
        if name:
            args["server_id"] = name
        return self.gateway.call("task_open", args)

    def test_explicit_default_and_recovery_ignore_changed_default(self):
        first = self.create()
        second = self.create("two", "create-two")
        self.assertEqual(first["server"]["server_id"], "one")
        self.assertEqual(second["server"]["server_id"], "two")
        self.write_config("two")
        fresh = Gateway(self.config, Registry(self.root / "client.sqlite3"), self.connector)
        result = fresh.call("task_open", dict(action="get", task_id=first["id"]))
        self.assertEqual(result["server"]["server_id"], "one")
        with self.assertRaisesRegex(ConnectionError, "TASK_BINDING_CONFLICT"):
            fresh.call("task_context", dict(task_id=first["id"], server_id="two"))

    def test_empty_default_never_creates_or_connects(self):
        self.write_config(None)
        with self.assertRaisesRegex(ConnectionError, "SERVER_SELECTION_REQUIRED"):
            self.create()
        self.assertFalse(self.requests)
        self.assertEqual(self.stores["one"].list(), [])

    def test_unknown_default_is_configuration_error_not_fallback(self):
        self.write_config("missing")
        with self.assertRaisesRegex(ConnectionError, "INVALID_CONFIG"):
            self.create()
        self.assertFalse(self.requests)

    def test_instance_swap_prevents_task_mutation_even_after_retrust(self):
        task = self.create()
        self.stores["one"] = Store(self.root / "replacement")
        with self.assertRaisesRegex(ConnectionError, "INSTANCE_CHANGED"):
            self.gateway.call("server_probe", dict(server_id="one"))
        self.gateway.call("server_probe", dict(server_id="one", accept_instance_id=self.stores["one"].instance_id))
        with self.assertRaisesRegex(ConnectionError, "TASK_BINDING_CONFLICT"):
            self.gateway.call("task_checkpoint", dict(task_id=task["id"], expected_revision=1, changes={"status": "PAUSED"}))

    def test_creation_retry_and_concurrent_sessions_do_not_duplicate(self):
        a, b = self.create(), self.create()
        self.assertEqual(a["id"], b["id"])
        self.assertEqual(len(self.stores["one"].list()), 1)
        with self.assertRaises(ValueError):
            self.gateway.call("task_open", dict(action="create", goal={"different": True}, request_key="create-one"))

    def test_creation_retry_retains_server_when_default_changes(self):
        first = self.create()
        self.write_config("two")
        second = self.create()
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(second["server"]["server_id"], "one")
        self.assertFalse(self.stores["two"].list())

    def test_creation_response_loss_retains_reservation(self):
        original = self.connector.call
        lost = []
        def call(connection, name, args):
            result = original(connection, name, args)
            if name == "task_open" and args.get("action") == "create" and not lost:
                lost.append(result["id"])
                raise ConnectionError("CONNECTION_FAILED", "Simulated lost response")
            return result
        with patch.object(self.connector, "call", call):
            with self.assertRaisesRegex(ConnectionError, "CONNECTION_FAILED"):
                self.create()
            self.write_config("two")
            recovered = self.create()
        self.assertEqual(recovered["id"], lost[0])
        self.assertFalse(self.stores["two"].list())

    def test_two_conversations_keep_distinct_routes(self):
        first = self.create("one", "session-a-create")
        second = self.create("two", "session-b-create")
        for task, server in [(first, "one"), (second, "two"), (first, "one")]:
            result = self.gateway.call("task_context", {"task_id": task["id"]})
            self.assertEqual(result["server"]["server_id"], server)

    def test_unbound_task_does_not_use_default(self):
        task = self.stores["two"].create({"target": "old"})
        with self.assertRaisesRegex(ConnectionError, "SERVER_SELECTION_REQUIRED"):
            self.gateway.call("task_context", dict(task_id=task["id"]))
        result = self.gateway.call("task_context", dict(task_id=task["id"], server_id="two"))
        self.assertEqual(result["server"]["server_id"], "two")

    def test_list_does_not_connect_or_return_auth(self):
        result = self.gateway.call("server_list", {})
        self.assertEqual(len(result["servers"]), 2)
        self.assertFalse(self.requests)
        self.assertNotIn("auth", json.dumps(result))

    def test_task_creation_key_is_required(self):
        with self.assertRaisesRegex(ValueError, "request_key"):
            self.gateway.call("task_open", dict(action="create", goal={"target": "x"}))
        self.assertFalse(self.stores["one"].list())


class ServiceTests(unittest.TestCase):
    def test_native_and_container_modes_cannot_share_task_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(tmp)
            with patch.dict(os.environ, BCLA_SERVICE_MODE="container"):
                with self.assertRaisesRegex(ValueError, "DEPLOYMENT_MODE_CONFLICT"):
                    Store(tmp)
            self.assertEqual(Store(tmp).instance_id, store.instance_id)

    def test_identity_concurrent_creation_and_idempotent_create(self):
        with tempfile.TemporaryDirectory() as tmp:
            def instance(_):
                return Store(tmp).instance_id
            with concurrent.futures.ThreadPoolExecutor(4) as pool:
                self.assertEqual(len(set(pool.map(instance, range(8)))), 1)
            store = Store(tmp)
            def create(_):
                return Store(tmp).create({"target": "x"}, request_key="same")["id"]
            with concurrent.futures.ThreadPoolExecutor(4) as pool:
                self.assertEqual(len(set(pool.map(create, range(8)))), 1)
            self.assertEqual(len(store.list()), 1)

    def test_file_writes_reject_control_paths_and_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(tmp)
            service = Server(store).service
            for path in [str(Path(tmp) / "records.sqlite3"), str(Path(tmp) / "tasks/fake/accepted/x"), "/etc/hosts"]:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    service.files("write", path, "bad")
            task = store.create({"target": "x"})
            target = str(Path(task["workspace"]) / "input.txt")
            service.files("write", target, "input")
            self.assertEqual(service.files("read", target)["content"], "input")
            with self.assertRaises(FileExistsError):
                service.files("write", target, "overwritten")
            link = Path(task["workspace"]) / "escape"
            link.symlink_to("/etc")
            with self.assertRaises(ValueError):
                path_in_home(store, str(link / "hosts"), True)

    def test_service_work_is_recorded_and_not_a_workflow_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            server = Server(Store(tmp))
            task = server.store.create({"target": "x"})
            with patch.object(server.runtime, "launch", return_value={"id": "job"}) as launch:
                server.call("service_exec", dict(task_id=task["id"], command="printf metadata", purpose="metadata", request_key="meta"))
                self.assertIn("BCLA_PLUGIN_ROOT=" + str(ROOT), launch.call_args.args[1])
            with self.assertRaises(ValueError):
                server.call("service_exec", dict(task_id=task["id"], command="make", purpose="build", request_key="build"))


class TransportTests(unittest.TestCase):
    def test_server_entrypoint_and_ssh_transfer_arguments(self):
        import shlex
        entry = dict(transport="local-docker", container="bcla-server")
        argv, _ = command(entry)
        self.assertEqual(argv, ["docker", "--host", "unix:///var/run/docker.sock", "exec", "-i",
                                "bcla-server", "/usr/local/bin/bcla-server-stdio"])
        path = "/server/workspace/file with spaces; $(not-a-command).bin"
        entry.update(transport="ssh-docker", host="build-host")
        argv, _ = command(entry, ["transfer.py", "send", "instance", path])
        self.assertIn("-T", argv)
        self.assertNotIn("-t", argv)
        self.assertEqual(shlex.split(argv[-1]), ["docker", "--host", "unix:///var/run/docker.sock", "exec", "-i",
            "bcla-server", "python3", "/opt/bcla/runtime/transfer.py", "send", "instance", path])

    def test_gateway_stdio_is_generic_and_available_without_a_server(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            messages = [
                dict(jsonrpc="2.0", id=1, method="initialize", params={"protocolVersion":"2025-11-25"}),
                dict(jsonrpc="2.0", id=2, method="tools/list"),
                dict(jsonrpc="2.0", id=3, method="tools/call", params={"name":"server_list","arguments":{}}),
            ]
            result = subprocess.run([sys.executable, str(ROOT / "gateway/main.py"), "--config", str(root / "absent.json")],
                input="".join(json.dumps(m)+"\n" for m in messages), capture_output=True, text=True,
                env=dict(os.environ, BCLA_CLIENT_STATE=str(root / "client.sqlite3")), check=True, timeout=10)
            responses = [json.loads(line)["result"] for line in result.stdout.splitlines()]
            self.assertEqual(responses[0]["protocolVersion"], "2025-11-25")
            self.assertEqual(responses[0]["serverInfo"]["name"], "bcla-gateway")
            self.assertIn("server_probe", {t["name"] for t in responses[1]["tools"]})
            self.assertEqual(responses[2]["structuredContent"]["servers"], [])
            self.assertFalse((root / "records.sqlite3").exists())

    def test_real_stdio_connection_without_codex_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = dict(transport="local-native", root=str(ROOT), home=tmp)
            with Connection(entry) as connection:
                identity = connection.call("server_info", {})
                task = connection.call("task_open", dict(action="create", goal={"target": "x"}, request_key="create"))
            with Connection(entry) as connection:
                recovered = connection.call("task_open", dict(action="get", task_id=task["id"]))
                self.assertEqual(connection.call("server_info", {})["instance_id"], identity["instance_id"])
            self.assertEqual(task["id"], recovered["id"])

    def test_ssh_argv_password_and_config_redaction(self):
        entry = dict(transport="ssh-docker", host="build-host", user="builder", port=2222,
                     auth=dict(method="password", password_env="TEST_BCLA_PASSWORD"))
        with patch.dict(os.environ, TEST_BCLA_PASSWORD="secret"):
            argv, env = command(entry)
        self.assertNotIn("secret", " ".join(argv))
        self.assertEqual(env["BCLA_SSH_SECRET"], "secret")
        self.assertIn("StrictHostKeyChecking=yes", argv)
        self.assertIn("-T", argv)
        self.assertNotIn("-t", argv)
        self.assertEqual(argv[-2], "build-host")

    def test_password_file_permissions_and_ssh_injection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            for host in ["-oProxyCommand=x", "host;echo injected"]:
                path.write_text(json.dumps(dict(schema_version=1, servers={"x":dict(transport="ssh-docker", host=host)})))
                with self.assertRaises(ConnectionError):
                    Config(path)
            path.write_text(json.dumps(dict(schema_version=1, servers={"x":dict(transport="ssh-docker", host="host", auth=dict(method="password", password="secret"))})))
            path.chmod(0o644)
            with self.assertRaisesRegex(ConnectionError, "INSECURE_CONFIG"):
                Config(path)
            path.chmod(0o600)
            self.assertNotIn("secret", json.dumps(Config(path).listing()))


class TransferTests(unittest.TestCase):
    def test_real_native_upload_download_and_wrong_instance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Store(root / "server")
            task = store.create({"target": "x"})
            entry = dict(transport="local-native", root=str(ROOT), home=str(store.home))
            local = root / "input.bin"
            local.write_bytes(b"native\x00transfer")
            remote = str(Path(task["workspace"]) / "input.bin")
            transfer(entry, store.instance_id, "upload", str(local), remote)
            output = root / "output.bin"
            transfer(entry, store.instance_id, "download", str(output), remote)
            self.assertEqual(output.read_bytes(), local.read_bytes())
            wrong_output = root / "wrong.bin"
            with self.assertRaises((ValueError, tarfile.TarError)):
                transfer(entry, "wrong-instance", "download", str(wrong_output), remote)
            self.assertFalse(wrong_output.exists())

    def test_file_directory_modes_and_links_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "run").write_bytes(b"\x00binary\xff")
            (source / "run").chmod(0o755)
            (source / "link").symlink_to("run")
            archive = io.BytesIO()
            pack(source, archive)
            archive.seek(0)
            target = root / "target"
            unpack(archive, target)
            self.assertEqual((target / "run").read_bytes(), b"\x00binary\xff")
            self.assertEqual((target / "link").readlink(), Path("run"))
            self.assertEqual((target / "run").stat().st_mode & 0o777, 0o755)
            archive.seek(0)
            with self.assertRaises(FileExistsError):
                unpack(archive, target)

    def test_traversal_external_link_and_truncation_never_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ["../escape", "payload/../../escape", "/absolute"]:
                archive = io.BytesIO()
                with tarfile.open(fileobj=archive, mode="w") as tar:
                    tar.addfile(tarfile.TarInfo(name))
                archive.seek(0)
                with self.assertRaises(ValueError):
                    unpack(archive, root / "target")
                self.assertFalse((root / "target").exists())
            archive = io.BytesIO()
            with tarfile.open(fileobj=archive, mode="w") as tar:
                member = tarfile.TarInfo("payload/link")
                member.type = tarfile.SYMTYPE
                member.linkname = "/etc/hosts"
                tar.addfile(member)
            archive.seek(0)
            with self.assertRaises(ValueError):
                unpack(archive, root / "target")

    def test_partial_archive_and_limits_leave_no_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = io.BytesIO()
            with tarfile.open(fileobj=archive, mode="w") as tar:
                member = tarfile.TarInfo("payload")
                member.size = 4096
                tar.addfile(member, io.BytesIO(b"x" * member.size))
            raw = archive.getvalue()
            with self.assertRaises((ValueError, tarfile.TarError)):
                unpack(io.BytesIO(raw[:700]), root / "partial")
            self.assertFalse((root / "partial").exists())
            with self.assertRaises(ValueError):
                unpack(io.BytesIO(raw), root / "large", max_bytes=100)
            self.assertFalse((root / "large").exists())


if __name__ == "__main__":
    unittest.main()
