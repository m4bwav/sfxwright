# harvestwright: earshot-render-floor https://github.com/Leonxlnx/earshot tier - 2026-12-13
# source page: https://github.com/Leonxlnx/earshot/blob/main/docs/FIT.md
"""compare --model-floor and fit --floor: judge the gap above two seeds' own distance, not the raw number."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx  # noqa: E402


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sfx.main([str(v) for v in argv])
    return code, json.loads(buf.getvalue())


class CompareFloor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.f = {}
        for name, recipe, seed in (("w1", "whoosh", 1), ("w2", "whoosh", 2), ("w3", "whoosh", 3), ("s1", "swing", 1), ("s2", "swing", 2)):
            cls.f[name] = d / (name + ".wav")
            run("synth", recipe, "--seed", seed, "--sr", 22050, "--out", cls.f[name])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_floor_near_three(self):
        code, r = run("compare", self.f["w1"], self.f["w2"])
        self.assertEqual(code, 0)
        self.assertTrue(1.5 < r["band_db"] < 4.0, r)

    def test_same_model_excess_near_zero(self):
        code, r = run("compare", self.f["w1"], self.f["w3"], "--model-floor", self.f["w2"])
        self.assertEqual(code, 0)
        self.assertIn("model_floor", r)
        self.assertLess(abs(r["excess_band_db"]), 1.0, r)
        self.assertNotIn("FAR", r["flags"])

    def test_other_model_still_far(self):
        code, r = run("compare", self.f["w1"], self.f["s1"], "--model-floor", self.f["s2"])
        self.assertIn("FAR", r["flags"], r)

    def test_without_floor_unchanged(self):
        code, r = run("compare", self.f["w1"], self.f["s1"])
        self.assertNotIn("model_floor", r)
        self.assertIn("FAR", r["flags"])

    def test_fit_floor(self):
        out = Path(self.tmp.name) / "w1.patch.json"
        code, r = run("fit", self.f["w1"], "--quick", "--out", out, "--floor")
        self.assertEqual(code, 0, r)
        self.assertIn("floor", r)
        self.assertAlmostEqual(r["excess_band_db"], r["fit"]["band_db"] - r["floor"]["band_db"], places=1)
        self.assertEqual(r["far"], r["excess_band_db"] > 4.0)


if __name__ == "__main__":
    unittest.main()
