# harvestwright: earshot-motion-recipes https://github.com/Leonxlnx/earshot tier - 2026-12-13
# source page: https://github.com/Leonxlnx/earshot/blob/main/docs/motion-sfx-techniques.md
"""riser, downlifter and subdrop recipes: curves go the right way, nothing clips, --ask finds them."""
import contextlib
import io
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx  # noqa: E402
import sfx_audio as A  # noqa: E402
import sfx_synth as S  # noqa: E402

SR = 22050


def quarters(x, sr):
    """(centroid Hz, RMS) for each quarter of a render."""
    q = len(x) // 4
    out = []
    for k in range(4):
        part = x[k * q:(k + 1) * q]
        c = A.spectrum_stats(part, sr)["centroid_hz"] or 0.0
        out.append((c, math.sqrt(sum(v * v for v in part) / len(part))))
    return out


def zc_hz(x, sr):
    """Pitch of a near-sine part by counting upward zero crossings."""
    ups = sum(1 for a, b in zip(x, x[1:]) if a < 0 <= b)
    return ups * sr / len(x)


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sfx.main(list(argv))
    return code, json.loads(buf.getvalue())


class MotionRecipes(unittest.TestCase):
    def test_riser_rises(self):
        for seed in (1, 2, 3):
            for shep in (0.0, 1.0):
                x = S.render("riser", sr=SR, seed=seed, seconds=1.5 + seed * 0.25, shepard=shep)
                self.assertLessEqual(max(abs(v) for v in x), 0.71)
                q = quarters(x, SR)
                self.assertGreaterEqual(q[3][0], 2 * q[0][0], (seed, shep, q))
                self.assertTrue(all(q[i][1] < q[i + 1][1] for i in range(3)), (seed, shep, q))

    def test_downlifter_falls(self):
        for seed in (1, 2, 3):
            q = quarters(S.render("downlifter", sr=SR, seed=seed), SR)
            self.assertGreaterEqual(q[0][0], 2 * q[3][0], q)
            self.assertTrue(all(q[i][1] > q[i + 1][1] for i in range(3)), q)

    def test_subdrop_falls_below_45(self):
        x = S.render("subdrop", sr=SR, seed=1)
        n = len(x)
        first, last = zc_hz(x[: n // 5], SR), zc_hz(x[-n // 5:], SR)
        self.assertGreater(first, last)
        self.assertLess(last, 45.0)

    def test_check_clean(self):
        for name in ("riser", "downlifter", "subdrop"):
            m = A.measure(A.Audio(SR, [S.render(name, sr=SR, seed=1)]))
            flags = A.flag(m)
            self.assertFalse([f for f in flags if f.startswith(("CLIP", "DC"))], (name, flags))

    def test_ask(self):
        for words, recipe in (("riser", "riser"), ("build up into the drop", "riser"), ("sub drop", "subdrop"),
                              ("808 boom", "subdrop"), ("downlifter", "downlifter"), ("whoosh", "whoosh")):
            code, res = run("synth", "--ask", words)
            self.assertEqual(code, 0, res)
            self.assertEqual(res["recipe"], recipe, words)


class EdgeCases(unittest.TestCase):
    def test_seconds_must_be_positive(self):
        import contextlib
        import io
        import json
        import tempfile
        import sfx
        with tempfile.TemporaryDirectory() as d:
            for recipe in ("riser", "downlifter", "subdrop"):
                for sec in ("0", "-1"):
                    out = Path(d) / ("%s.wav" % recipe)
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        code = sfx.main(["synth", recipe, "--param", "seconds=" + sec, "--out", str(out)])
                    self.assertEqual(code, 2, buf.getvalue())
                    self.assertIn("seconds must be above 0", json.loads(buf.getvalue())["error"])
                    self.assertFalse(out.exists())

    def test_ask_subdrop_word_orders(self):
        for words in ("bass drop sub", "sub drop", "sub bass drop", "drop the sub", "808 drop sub"):
            self.assertEqual(S.ask(words)["recipe"], "subdrop", words)
        self.assertNotEqual(S.ask("drop the subject")["recipe"] if S.ask("drop the subject")["ok"] else None, "subdrop")


if __name__ == "__main__":
    unittest.main()
