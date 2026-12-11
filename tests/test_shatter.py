"""synth shatter: many pieces bounce out of step where one piece bounces in order, a bigger object is duller, and --ask routes breaking words to it."""
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx_audio as A  # noqa: E402
import sfx_synth as S  # noqa: E402

SR = 32000


def gaps(x):
    """Gaps between measured hits, longer than 9 ms (the reading step is 3 ms)."""
    t = A.onsets(x, SR, merge_ms=6.0)
    return [b - a for a, b in zip(t, t[1:]) if b - a > 0.009]


def rises(g):
    return sum(1 for a, b in zip(g, g[1:]) if b > a + 0.004)


def energy(x, a, b):
    return sum(v * v for v in x[int(a * SR):int(b * SR)])


class Shatter(unittest.TestCase):
    def test_one_piece_bounces_in_order_many_do_not(self):
        # Stone rings for a few ms, so every landing reads as its own hit.
        for seed in (1, 2, 3):  # tuning seeds; seed 7 is held out
            one = gaps(S.shatter(SR, random.Random(seed), material="stone", pieces=1))
            self.assertGreaterEqual(len(one), 3, seed)
            self.assertEqual(rises(one), 0, (seed, one))
            many = gaps(S.shatter(SR, random.Random(seed), material="stone", pieces=12, burst=0))
            self.assertGreaterEqual(len(many), 2 * len(one), seed)
            self.assertGreaterEqual(rises(many), 4, (seed, many))

    def test_many_pieces_fill_the_spectrum(self):
        for seed in (1, 2, 3):
            one = A.spectrum_stats(S.shatter(SR, random.Random(seed), pieces=1), SR)["flatness"]
            many = A.spectrum_stats(S.shatter(SR, random.Random(seed), pieces=12, burst=0), SR)["flatness"]
            self.assertLess(one, 0.02, seed)
            self.assertGreater(many, 4 * one + 0.02, seed)

    def test_bigger_is_duller(self):
        for seed in (1, 2, 3):
            c = [A.spectrum_stats(S.shatter(SR, random.Random(seed), size=s), SR)["centroid_hz"] for s in (0.5, 1.0, 2.0)]
            self.assertGreater(c[0], c[1], (seed, c))
            self.assertGreater(c[1], c[2], (seed, c))

    def test_burst_is_the_first_50_ms_only(self):
        for seed in (1, 2, 3):
            dry, wet = (S.shatter(SR, random.Random(seed), burst=b) for b in (0.0, 1.0))
            head = [energy(x, 0, 0.03) / energy(x, 0.1, 0.4) for x in (dry, wet)]
            self.assertGreater(head[1], 1.5 * head[0], (seed, head))

    def test_powerlaw_draws(self):
        rng = random.Random(1)
        e = sorted(S._powerlaw(rng) for _ in range(4000))
        self.assertGreaterEqual(e[0], 0.01)
        self.assertLessEqual(e[-1], 1.0)
        self.assertGreater(e[2000], 0.025)  # the median of exponent 1.45 over 20 dB is 0.036
        self.assertLess(e[2000], 0.05)

    def test_held_out(self):
        x = S.shatter(SR, random.Random(7))
        m = A.measure(A.Audio(SR, [x]))
        self.assertEqual(A.flag(m), [])
        self.assertAlmostEqual(len(x) / SR, HELD_SECONDS, delta=0.05)
        self.assertAlmostEqual(m["centroid_hz"], HELD_CENTROID, delta=0.1 * HELD_CENTROID)

    def test_same_seed_same_sound_and_bad_params_refused(self):
        self.assertEqual(S.render("shatter", sr=SR, seed=4), S.render("shatter", sr=SR, seed=4))
        for kw in ({"material": "jelly"}, {"size": 0.2}, {"size": 3.5}, {"pieces": 0}, {"pieces": 61}, {"burst": 1.5}):
            with self.assertRaises(ValueError):
                S.shatter(SR, random.Random(1), **kw)

    def test_ask_routes_breaking_words(self):
        p = S.ask("glass breaking")
        self.assertEqual((p["recipe"], p["params"]), ("shatter", {"material": "glass"}))
        self.assertEqual(S.ask("smash a window")["params"], {"material": "glass"})
        self.assertEqual(S.ask("a wooden crate breaks")["params"], {"material": "wood"})
        self.assertEqual(S.ask("waves breaking on the shore")["recipe"], "sea")
        self.assertEqual(S.ask("glass clink")["recipe"], "modal")
        self.assertFalse(S.ask("tearing paper")["ok"])


HELD_SECONDS, HELD_CENTROID = 0.696, 5377.0  # read once on seed 7 after tuning on seeds 1 to 3

if __name__ == "__main__":
    unittest.main()
