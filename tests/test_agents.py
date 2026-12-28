import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class AdapterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.dsh = self.home / "dsh-home"
        self.patch = self.dsh / "profiles/web/cordis.patch.yml"
        self.patch.parent.mkdir(parents=True)
        self.original = "# user patch\n- id: another\n  config: !!js process.env.OTHER\n"
        self.patch.write_text(self.original)
        cli = self.home / "dsh"
        cli.write_text("#!/bin/sh\nexit 1\n")
        cli.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.home)+":"+os.environ["PATH"],
                        BCLA_HOME=str(self.home / "client"), DSH_HOME=str(self.dsh),
                        BCLA_SERVERS_FILE=str(self.home / "settings/servers.json"))

    def invoke(self, action, *args, check=True):
        return subprocess.run([str(ROOT / (action + ".sh")), *args], check=check,
                              env=self.env, capture_output=True, text=True)

    def test_coexist_update_and_remove(self):
        self.invoke("install", "--agent", "codex", "--prepare-only")
        codex = self.home / "client/marketplace/plugins/bcla"
        self.assertTrue((codex / ".codex-plugin/plugin.json").is_file())
        for _ in range(2):
            self.invoke("install", "--agent", "dsh")
        self.assertEqual(self.patch.read_text().count("serverName: bcla"), 1)
        self.assertEqual(len(list((self.dsh / "skills").glob("*.md"))), 3)
        self.invoke("uninstall", "--agent", "dsh")
        self.assertEqual(self.patch.read_text(), self.original)
        self.assertFalse(list((self.dsh / "skills").glob("*.md")))
        self.assertTrue((codex / ".mcp.json").exists())
        self.assertTrue(Path(self.env["BCLA_SERVERS_FILE"]).is_file())

    def test_preserve_foreign_skills(self):
        self.invoke("install", "--agent", "dsh", "--prepare-only")
        self.assertEqual(self.patch.read_text(), self.original)
        path = self.dsh / "skills/bcla.md"
        path.parent.mkdir()
        path.write_text("custom")
        self.assertNotEqual(self.invoke("install", "--agent", "dsh", check=False).returncode, 0)
        self.assertEqual(path.read_text(), "custom")
        self.assertEqual(self.patch.read_text(), self.original)

    def test_discovery_in_separate_process_and_legacy_initialize(self):
        messages = [{"method":"tools/list"}, {"method":"tools/call","params":{"name":"server_list","input":{}}},
                    {"method":"initialize","params":{"protocolVersion":"2025-06-18"}}, {"method":"tools/list"}]
        result = subprocess.run(["python3", "gateway/main.py"], cwd=ROOT,
            env=dict(self.env, BCLA_CLIENT_STATE=str(self.home / "state")),
            input="".join(json.dumps(dict(m, id=i, jsonrpc="2.0"))+"\n" for i,m in enumerate(messages)),
            text=True, capture_output=True, check=True)
        responses = [json.loads(line)["result"] for line in result.stdout.splitlines()]
        self.assertEqual(responses[0]["resultType"], "complete")
        self.assertEqual(responses[1]["resultType"], "complete")
        self.assertFalse(responses[1]["isError"])
        self.assertNotIn("resultType", responses[3])
