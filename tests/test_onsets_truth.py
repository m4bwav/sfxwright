# harvestwright: earshot-placement-mixes https://github.com/Leonxlnx/earshot tier - 2026-12-13
# source page: https://github.com/Leonxlnx/earshot/blob/main/eval/timeline/RESULTS.md
"""mixtest and onsets --truth: known placements over a bed, recall per SNR band, timing error."""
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


class OnsetsTruth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        (d / "hits").mkdir()
        for r in ("impact", "modal", "click"):
            run("synth", r, "--sr", 22050, "--out", d / "hits" / (r + ".wav"))
        # a smooth bed: a granular bed at the default density fires the detector on its own grains (about 7 a second)
        run("synth", "wind", "--sr", 22050, "--seconds", 6, "--out", d / "bed.wav")
        cls.res = []
        for seed in (1, 2):
            out = d / ("m%d" % seed)
            code, r = run("mixtest", "--hits", d / "hits", "--bed", d / "bed.wav", "--seed", seed, "--count", 40, "--out", out)
            assert code == 0, r
            cls.res.append(run("onsets", out / "mix.wav", "--truth", out / "truth.json")[1])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def band(self, b):
        return sum(r["recall_by_snr"][b] for r in self.res) / len(self.res)

    def test_missing_truth_is_clean_error(self):
        d = Path(self.tmp.name)
        mix = next(d.rglob("mix.wav"))
        code, r = run("onsets", mix, "--truth", d / "missing.json")
        self.assertEqual(code, 1)
        self.assertIn("missing.json", r["error"])

    def test_truth_file(self):
        t = json.loads((Path(self.tmp.name) / "m1" / "truth.json").read_text())
        self.assertEqual(len(t["hits"]), 40)
        self.assertEqual(sorted({h["snr_db"] for h in t["hits"]}), [-9.0, -3.0, 3.0, 9.0])

    def test_loud_hits_found(self):
        self.assertGreaterEqual(self.band("9.0"), 0.95, self.res)

    def test_recall_falls_with_snr(self):
        self.assertGreaterEqual(self.band("9.0"), self.band("3.0"))
        self.assertGreaterEqual(self.band("3.0"), self.band("-9.0"))
        self.assertLess(self.band("-9.0"), self.band("9.0"))

    def test_timing(self):
        for r in self.res:
            self.assertLess(r["timing_ms_p90"], 15.0, r)

    def test_score_maths(self):
        s = sfx.score_onsets([1.0, 2.01, 5.0], [{"t": 1.0, "snr_db": 3}, {"t": 2.0, "snr_db": 3}, {"t": 3.0, "snr_db": -3}], 0.03)
        self.assertEqual(s["recall"], 0.667)
        self.assertEqual(s["recall_by_snr"], {"-3": 0.0, "3": 1.0})
        self.assertEqual(s["precision"], 0.667)


if __name__ == "__main__":
    unittest.main()
