# harvestwright: elseviersoftwarex-softx-d-16-00016 https://github.com/ElsevierSoftwareX/SOFTX-D-16-00016 tier - 2026-12-11
"""synth rolling and synth scrape: contact sounds driven by a surface read at speed, and --ask routes roll and drag words."""
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx_audio as A  # noqa: E402
import sfx_synth as S  # noqa: E402

SR = 32000


def centroid(x):
    return A.spectrum_stats(x, SR)["centroid_hz"]


class Contact(unittest.TestCase):
    def test_rolling_faster_is_brighter_bigger_is_darker(self):
        for seed in (1, 2, 3):  # tuning seeds; seed 7 is held out
            cs = [centroid(S.rolling(SR, random.Random(seed), speed=s)) for s in (0.2, 0.8, 2.0)]
            self.assertLess(cs[0], cs[1])
            self.assertLess(cs[1], cs[2])
            cs = [centroid(S.rolling(SR, random.Random(seed), radius=r)) for r in (0.5, 8.0)]
            self.assertGreater(cs[0], cs[1])

    def test_rolling_size_reads_at_both_speeds(self):
        # listen 2026-12-12: the slow marble sounded too heavy and the fast big ball was all boom
        for seed in (1, 2, 3):
            slow = [centroid(S.rolling(SR, random.Random(seed), speed=0.2, radius=r)) for r in (0.5, 8.0)]
            self.assertGreater(slow[0] / slow[1], 4.0)
            fast_big = centroid(S.rolling(SR, random.Random(seed), speed=2.0, radius=8.0))
            self.assertGreater(fast_big / slow[1], 1.8)

    def test_scrape_faster_or_rougher_is_brighter(self):
        for seed in (1, 2, 3):
            cs = [centroid(S.scrape(SR, random.Random(seed), speed=s)) for s in (0.2, 0.8, 2.0)]
            self.assertLess(cs[0], cs[1])
            self.assertLess(cs[1], cs[2])
            cs = [centroid(S.scrape(SR, random.Random(seed), roughness=r)) for r in (0.1, 0.9)]
            self.assertLess(cs[0], cs[1])

    def test_held_out(self):
        slow = centroid(S.scrape(SR, random.Random(7), speed=0.2))
        fast = centroid(S.scrape(SR, random.Random(7), speed=2.0))
        self.assertGreater(fast / slow, 1.5)
        small = centroid(S.rolling(SR, random.Random(7), radius=0.5))
        big = centroid(S.rolling(SR, random.Random(7), radius=8.0))
        self.assertGreater(small, big)

    def test_same_seed_same_sound_and_length(self):
        a = S.render("scrape", sr=SR, seed=4, seconds=0.5)
        self.assertEqual(a, S.render("scrape", sr=SR, seed=4, seconds=0.5))
        self.assertEqual(len(S.render("rolling", sr=SR, seed=4, seconds=0.5)), int(0.5 * SR))

    def test_bad_params_refused(self):
        for fn, kw in ((S.rolling, {"speed": 4}), (S.rolling, {"radius": 0.1}), (S.scrape, {"pressure": 2}),
                       (S.scrape, {"material": "cloth"})):
            with self.assertRaises(ValueError):
                fn(SR, random.Random(1), seconds=0.2, **kw)

    def test_ask_routes_roll_and_drag(self):
        p = S.ask("marble rolling fast on glass")
        self.assertEqual((p["recipe"], p["params"]), ("rolling", {"material": "glass", "speed": 1.5, "radius": 0.8}))
        self.assertEqual(S.ask("scraping metal")["params"], {"material": "metal"})
        for w in ("drag a crate across concrete", "fingernail scratch on plastic", "grinding stone slowly"):
            self.assertEqual(S.ask(w)["recipe"], "scrape", w)
        self.assertEqual(S.ask("hit a metal pipe")["recipe"], "modal")
        self.assertEqual(S.ask("sword swing")["recipe"], "swing")


if __name__ == "__main__":
    unittest.main()
