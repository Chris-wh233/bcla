import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CodexGuardTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.bin = Path(temporary.name)
        self.bash = shutil.which("bash")
        self.file = shutil.which("file")
        self.env = dict(os.environ, PATH=str(self.bin))

    def check(self, action="install", answer=""):
        return subprocess.run(
            [self.bash, "-c", 'source "$1"; check_codex "$2"',
             "guard-test", str(ROOT / "adapters/codex/check.sh"), action],
            env=self.env, input=answer, text=True, capture_output=True)

    def wrapper(self):
        path = self.bin / "codex"
        path.write_text('#!/bin/sh\nprintf "WRAPPER_EXECUTED\\n"\n')
        path.chmod(0o755)

    def with_file(self):
        if not self.file:
            self.skipTest("file is unavailable")
        (self.bin / "file").symlink_to(self.file)

    def test_native_binary_symlink_is_accepted(self):
        self.with_file()
        (self.bin / "codex").symlink_to(self.bash)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_wrapper_is_rejected_without_execution(self):
        self.with_file()
        self.wrapper()
        for action in ("install", "uninstall"):
            result = self.check(action, "y\n")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"./{action}.sh", result.stderr)
            self.assertNotIn("WRAPPER_EXECUTED", result.stdout)

    def test_missing_file_allows_explicit_yes(self):
        self.wrapper()
        result = self.check(answer="y\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("file tool is unavailable", result.stderr)
        self.assertNotIn("WRAPPER_EXECUTED", result.stdout)

    def test_missing_file_no_or_eof_cancels(self):
        self.wrapper()
        for action in ("install", "uninstall"):
            for answer in ("n\n", ""):
                result = self.check(action, answer)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"PATH=/path/to/codex:$PATH ./{action}.sh", result.stderr)

    def test_missing_codex_does_not_prompt(self):
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("codex is not in PATH", result.stderr)
        self.assertNotIn("Continue?", result.stderr)

    def test_entrypoints_reject_wrapper_and_help_skips_check(self):
        self.with_file()
        self.wrapper()
        (self.bin / "bash").symlink_to(self.bash)
        (self.bin / "python3").symlink_to(shutil.which("python3"))
        (self.bin / "dirname").symlink_to(shutil.which("dirname"))
        for script in ("install.sh", "uninstall.sh"):
            result = subprocess.run([self.bash, str(ROOT / script)],
                                    env=self.env, input="", text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Scripts/wrappers are not supported", result.stderr)
            self.assertNotIn("WRAPPER_EXECUTED", result.stdout)
            help_result = subprocess.run([self.bash, str(ROOT / script), "--help"],
                                         env=self.env, text=True, capture_output=True)
            self.assertEqual(help_result.returncode, 0, help_result.stderr)

        prepared = self.bin / "prepared"
        result = subprocess.run(
            [self.bash, str(ROOT / "install.sh"), "--prepare-only", "--home", str(prepared)],
            env=self.env, input="", text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((prepared / "marketplace/plugins/bcla/gateway/main.py").is_file())
        self.assertNotIn("WRAPPER_EXECUTED", result.stdout)


if __name__ == "__main__":
    unittest.main()
