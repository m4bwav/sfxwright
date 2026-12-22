# harvestwright: harness-eval https://github.com/ashishpatel26/harness-eval tier - 2026-12-22
import json
import sys
import unittest
import unittest.mock
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evals"))
import run_local  # noqa: E402


class EvalRunner(unittest.TestCase):
    def test_both_arms_leave_the_persons_own_instructions_out(self):
        # "project" loads CLAUDE.md from every folder above the run, and on Windows the temp folder is under the home folder.
        for plugin in (True, False):
            done = SimpleNamespace(stdout=json.dumps({"type": "result", "result": "ok", "total_cost_usd": 0}))
            with unittest.mock.patch.object(run_local.subprocess, "run", return_value=done) as run:
                run_local.run_claude("hi", ".", plugin, "sonnet", 2, 5)
            cmd = run.call_args[0][0]
            self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "")
            self.assertEqual("--plugin-dir" in cmd, plugin)


if __name__ == "__main__":
    unittest.main()
