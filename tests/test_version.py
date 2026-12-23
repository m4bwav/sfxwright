import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Version(unittest.TestCase):
    def test_all_versions_match(self):
        want = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))["version"]
        self.assertEqual(json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))["version"], want)
        self.assertEqual(json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"], want)
        src = (ROOT / "skills/sfxwright/scripts/sfx.py").read_text(encoding="utf-8")
        self.assertEqual(re.search(r'^VERSION = "(.+)"', src, re.M).group(1), want)
        skill = (ROOT / "skills/sfxwright/SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(re.search(r"^  version: (.+)$", skill, re.M).group(1).strip(), want)

    def test_help_explains_every_command(self):
        import subprocess
        import sys
        out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "skills/sfxwright/scripts/sfx.py"), "--help"],
                             capture_output=True, text=True, encoding="utf-8").stdout
        head, part = out.split("positional arguments:", 1)
        names = re.sub(r"\s", "", re.search(r"\{([^}]*)\}", part).group(1)).split(",")
        self.assertGreater(len(names), 30)
        listed = re.findall(r"(?m)^  ([a-z][a-z-]+) +\S", head)
        self.assertEqual(sorted(listed), sorted(names), "one command per line, each once")
        one = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "skills/sfxwright/scripts/sfx.py"), "loop", "--help"],
                             capture_output=True, text=True, encoding="utf-8").stdout
        self.assertIn("make a seamless loop", one)


if __name__ == "__main__":
    unittest.main()
