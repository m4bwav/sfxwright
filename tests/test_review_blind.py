# harvestwright: earshot-blind-kit https://github.com/Leonxlnx/earshot tier - 2026-12-13
"""review --blind and review --score: balanced order, reproducible key, clean report, binomial p."""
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
import sfx_audio as A  # noqa: E402


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sfx.main([str(v) for v in argv])
    return code, json.loads(buf.getvalue())


class ReviewBlind(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.pairs = []
        for i, (r, m) in enumerate((("click", "beep"), ("pluck", "modal"), ("whoosh", "swing"), ("impact", "modal"))):
            a, b = d / ("r%d.wav" % i), d / ("m%d.wav" % i)
            run("synth", r, "--sr", 22050, "--seed", i + 1, "--out", a)
            run("synth", m, "--sr", 22050, "--seed", i + 1, "--out", b)
            cls.pairs.append("%s,%s" % (a, b))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def kit(self, name, seed, *extra):
        out = Path(self.tmp.name) / name
        code, r = run("review", "--blind", "--pairs", *self.pairs, "--out", out, "--seed", seed, *extra)
        self.assertEqual(code, 0, r)
        return out, r

    def test_balanced_and_reproducible(self):
        out1, _ = self.kit("k1", 5)
        out2, _ = self.kit("k2", 5)
        k1 = json.loads((out1 / "key.json").read_text())["trials"]
        k2 = json.loads((out2 / "key.json").read_text())["trials"]
        self.assertEqual([t["real"] for t in k1].count("A"), 2)
        self.assertEqual([t["real"] for t in k1], [t["real"] for t in k2])
        self.assertTrue((out1 / "t01_A.wav").exists() and (out1 / "t04_B.wav").exists())

    def test_clean_when_matched(self):
        out, r = self.kit("k3", 2)
        clean = json.loads((out / "clean.json").read_text())
        self.assertTrue(clean["clean"], clean)
        self.assertNotIn("real", json.dumps(clean))

    def test_clean_flags_level_gap(self):
        d = Path(self.tmp.name)
        src = A.read_audio(self.pairs[0].split(",")[0])
        quiet = d / "quiet.wav"
        A.write_wav(quiet, A.Audio(src.sr, [[v * A.undb(-3) for v in src.channels[0]]]))
        out = d / "k4"
        code, r = run("review", "--blind", "--pairs", "%s,%s" % (self.pairs[0].split(",")[0], quiet), "--out", out, "--no-match")
        clean = json.loads((out / "clean.json").read_text())
        self.assertIn("LOUDNESS", clean["trials"][0]["flags"])
        self.assertAlmostEqual(clean["trials"][0]["diff_lu"], 3.0, delta=0.1)

    def test_score(self):
        self.assertAlmostEqual(sfx.binom_tail(10, 12), 0.0193, delta=0.001)
        out, _ = self.kit("k5", 9)
        key = json.loads((out / "key.json").read_text())["trials"]
        right = "".join(t["real"] for t in key)
        code, r = run("review", "--score", out, "--answers", right)
        self.assertEqual((r["hits"], r["n"]), (4, 4))
        self.assertAlmostEqual(r["p"], 0.0625, places=4)
        code, r = run("review", "--score", out, "--answers", "AB")
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
