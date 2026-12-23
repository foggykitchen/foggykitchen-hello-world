import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
PIPELINE = yaml.safe_load((ROOT / "azure-pipelines-functions.yml").read_text())
STEPS = [step for stage in PIPELINE["stages"] for job in stage["jobs"] for step in job["steps"]]
VERIFY = next(step for step in STEPS if step.get("displayName") == "Verify Key Vault variable group resolution")
SCRIPT = VERIFY["inputs"]["inlineScript"].split("<<'PYCODE'\n", 1)[1].rsplit("\nPYCODE", 1)[0]


class FunctionsPipelineTests(unittest.TestCase):
    def test_explicit_environment_names_are_not_reserved(self):
        reserved = ("endpoint", "input", "secret", "path", "securefile")
        for step in STEPS:
            for name in step.get("env", {}):
                self.assertFalse(name.lower().startswith(reserved), name)
        self.assertIn("KV_ITEM_NAME", VERIFY["env"])
        self.assertEqual(VERIFY["env"]["KV_ITEM_NAME"], "$(secretName)")

    def verify(self, actual, expected, cli_exit=0):
        stdout = io.StringIO()
        env = {"VG_SECRET": actual, "KEY_VAULT_NAME": "example-vault", "KV_ITEM_NAME": "example-item"}
        result = subprocess.CompletedProcess([], cli_exit, json.dumps(expected), "")
        with patch.dict(os.environ, env, clear=True), patch("subprocess.run", return_value=result) as cli:
            with contextlib.redirect_stdout(stdout), self.assertRaises(SystemExit) as exit_result:
                exec(compile(SCRIPT, "inline-verifier", "exec"), {})
        self.assertEqual(cli.call_args.args[0][cli.call_args.args[0].index("--name") + 1], "example-item")
        self.assertNotIn(actual, stdout.getvalue()) if actual else None
        self.assertNotIn(expected, stdout.getvalue()) if isinstance(expected, str) and expected else None
        return exit_result.exception.code, stdout.getvalue()

    def test_match(self):
        code, output = self.verify("synthetic-value-A", "synthetic-value-A")
        self.assertEqual(code, 0)
        self.assertEqual(output, "MATCH length=17\n")

    def test_mismatch(self):
        code, output = self.verify("synthetic-value-A", "synthetic-value-B")
        self.assertEqual(code, 1)
        self.assertTrue(output.startswith("MISMATCH"))

    def test_empty_and_unresolved(self):
        for value in ("", "$(secretVar)"):
            with self.subTest(value=value):
                code, output = self.verify(value, "synthetic-value-A")
                self.assertEqual(code, 1)
                self.assertEqual(output, "MISMATCH length=0\n")

    def test_vault_read_failure(self):
        code, output = self.verify("synthetic-value-A", None, cli_exit=1)
        self.assertEqual(code, 1)
        self.assertTrue(output.startswith("MISMATCH"))


if __name__ == "__main__":
    unittest.main()
