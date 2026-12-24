import importlib.util
from pathlib import Path
import subprocess
import tempfile
import sqlite3
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("host_check", ROOT / "server/check_host.py")
host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)


class HostTests(unittest.TestCase):
    def test_preflight_does_not_create_data_and_rejects_legacy_db(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(host, "host_abi"), \
                patch.object(host.shutil, "which", return_value="/usr/bin/tool"), \
                patch.object(host, "run", return_value='{"OSType":"linux","Architecture":"loong64"}'):
            path = Path(tmp) / "not-created"
            self.assertTrue(host.check(str(path))["ready"])
            self.assertFalse(path.exists())
            path.mkdir()
            with sqlite3.connect(path / "records.sqlite3") as db:
                db.execute("CREATE TABLE tasks (id TEXT)")
            with self.assertRaisesRegex(ValueError, "Legacy task data"):
                host.check(str(path))
            with sqlite3.connect(path / "records.sqlite3") as db:
                self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='metadata'").fetchone())

    def test_missing_tools_fail_before_docker_or_directory_changes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(host, "host_abi"), \
                patch.object(host.shutil, "which", return_value=None), patch.object(host, "run") as run:
            path = Path(tmp) / "absent"
            with self.assertRaisesRegex(ValueError, "Missing host commands"):
                host.check(str(path))
            run.assert_not_called()
            self.assertFalse(path.exists())

    def test_loader_decisions(self):
        for new, old, interpreter, accepted in [
            (True, False, None, True), (False, True, None, False), (False, False, None, False),
            (True, True, "/lib64/ld-linux-loongarch-lp64d.so.1", True),
            (True, True, "/lib64/ld.so.1", False), (True, True, "unknown", False),
        ]:
            with self.subTest(new=new, old=old, interpreter=interpreter), \
                    patch.object(host.platform, "system", return_value="Linux"), \
                    patch.object(host.platform, "machine", return_value="loongarch64"), \
                    patch.object(host.Path, "is_file", side_effect=[new, old]), \
                    patch.object(host.shutil, "which", side_effect=lambda name: "/usr/bin/"+name), \
                    patch.object(host, "run", side_effect=["glibc 2.38", f"[Requesting program interpreter: {interpreter}]"]):
                if accepted:
                    host.host_abi()
                else:
                    with self.assertRaises(ValueError):
                        host.host_abi()

    def test_musl_wrong_arch_and_inspection_failures(self):
        with patch.object(host.platform, "system", return_value="Linux"), patch.object(host.platform, "machine", return_value="x86_64"):
            with self.assertRaisesRegex(ValueError, "LoongArch"):
                host.host_abi()
        with patch.object(host.platform, "system", return_value="Linux"), patch.object(host.platform, "machine", return_value="loongarch64"):
            for response in ["musl 1.2", OSError("missing")]:
                with patch.object(host, "run", side_effect=response if isinstance(response, Exception) else None, return_value=response):
                    with self.assertRaises(ValueError):
                        host.host_abi()


if __name__ == "__main__":
    unittest.main()
