# harvestwright: earshot-blind-kit https://github.com/Leonxlnx/earshot tier - 2026-12-13
# source page: https://github.com/Leonxlnx/earshot/blob/main/docs/FIT.md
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
        for t in clean["trials"][1:]:  # transient pairs: the limiter lines the peaks up
            self.assertLessEqual(abs(t["true_peak_a_db"] - t["true_peak_b_db"]), 0.5, clean)
        # trial pairs of a 50 ms click cannot match peaks too without wrecking it: flagged, not hidden
        self.assertTrue(all(t["flags"] in ([], ["PEAK_GAP"]) for t in clean["trials"]), clean)
        self.assertNotIn("real", json.dumps(clean))

    def test_no_peak_tell(self):
        # the ceiling moves per trial, so no clip sits on a fixed -1.5 dB; a dense sound's crest gap is reported
        import math
        import random
        d, sr = Path(self.tmp.name), 22050
        rng = random.Random(4)
        sine = [0.5 * math.sin(2 * math.pi * 220 * k / sr) for k in range(sr // 2)]
        noise = [rng.gauss(0, 0.1) for _ in range(sr // 2)]
        for name, x in (("sine.wav", sine), ("noise.wav", noise)):
            A.write_wav(d / name, A.Audio(sr, [x]))
        out = d / "k6"
        code, r = run("review", "--blind", "--pairs", "%s,%s" % (d / "sine.wav", d / "noise.wav"), "--out", out)
        t = json.loads((out / "clean.json").read_text())["trials"][0]
        self.assertLessEqual(t["diff_lu"], 0.5, t)
        self.assertIn("PEAK_GAP", t["flags"])
        self.assertTrue(r["clean"] and r["peak_gap"] == [1], r)
        out2 = d / "k6b"
        run("review", "--blind", "--pairs", *self.pairs, "--out", out2, "--seed", 8)
        tops = {max(x["true_peak_a_db"], x["true_peak_b_db"]) for x in json.loads((out2 / "clean.json").read_text())["trials"]}
        self.assertGreater(len(tops), 1, tops)
        self.assertTrue(all(-4.6 <= v <= -1.4 for v in tops), tops)

    def test_score_errors(self):
        out, _ = self.kit("k7", 3)
        code, r = run("review", "--score", out, "--answers", "ABXA")
        self.assertEqual(code, 1)
        self.assertIn("'X'", r["error"])
        code, r = run("review", "--score", Path(self.tmp.name) / "nokit", "--answers", "AB")
        self.assertEqual(code, 1)
        self.assertIn("key.json", r["error"])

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
