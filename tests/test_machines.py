# harvestwright: farnell-designing-sound-machines https://mitp-content-server.mit.edu/books/content/sectbyfn/books_pres_0/8375/designing_sound.zip/practical22.html tier - 2026-12-15
"""synth engine and jet: firings follow rpm x cylinders / 120, a rev climbs, the jet whine trails the throttle by the spool lag, and --ask routes vehicle words."""
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx_synth as S  # noqa: E402

SR = 8000


def firing_hz(x, lo=8.0, hi=300.0):
    """Shortest autocorrelation peak of the envelope within 85% of the best one (multiples of a period score alike)."""
    e = S._lp([abs(v) for v in x], 300, SR)
    m = sum(e) / len(e)
    e = [v - m for v in e][:SR]
    lags = list(range(int(SR / hi), int(SR / lo)))
    c = [sum(e[i] * e[i + g] for i in range(0, len(e) - g, 3)) for g in lags]
    top = max(c)
    for k in range(1, len(c) - 1):
        if c[k] >= 0.85 * top and c[k] >= c[k - 1] and c[k] >= c[k + 1]:
            return SR / lags[k]
    return SR / lags[c.index(top)]


def whine_hz(x, a, b):
    """Zero-crossing rate above 1.5 kHz: a rough reading of the turbine pitch."""
    h = S._hp(S._hp(x[a:b], 1500, SR), 1500, SR)
    return sum(1 for i in range(1, len(h)) if (h[i - 1] < 0) != (h[i] < 0)) * SR / 2 / len(h)


class Engine(unittest.TestCase):
    def test_firing_rate_follows_rpm_and_cylinders(self):
        for seed in (1, 2, 3):  # tuning seeds; seed 7 and 1200 rpm x 3, 3600 rpm x 8 are held out
            for rpm, cyl in ((900, 4), (2400, 4), (1500, 6)):
                x = S.engine(SR, random.Random(seed), seconds=1.5, rpm=rpm, cylinders=cyl)
                want = rpm / 120 * cyl
                self.assertAlmostEqual(firing_hz(x[int(0.3 * SR):]), want, delta=0.03 * want, msg=(seed, rpm, cyl))

    def test_rev_climbs(self):
        x = S.engine(SR, random.Random(1), seconds=3.0, rpm=900, rpm_to=4500)
        self.assertGreater(firing_hz(x[int(2.4 * SR):]), 120)

    def test_bad_params_refused(self):
        for kw in ({"rpm": 100}, {"rpm_to": 20000}, {"cylinders": 0}, {"load": 1.5}, {"pipe": 0}, {"seconds": 0}, {"rpm": float("nan")}):
            with self.assertRaises(ValueError, msg=kw):
                S.engine(SR, random.Random(1), **kw)


class Jet(unittest.TestCase):
    def test_whine_rises_with_throttle(self):
        w = [whine_hz(S.jet(SR, random.Random(1), seconds=1.5, throttle=t), SR // 2, int(1.4 * SR)) for t in (0.2, 0.5, 1.0)]
        self.assertLess(w[0], w[1])
        self.assertLess(w[1], w[2])

    def test_spool_lag(self):
        # Step 0.2 to 1.0 at a quarter of the length; one spool time later the whine is part way, not there yet.
        x = S.jet(SR, random.Random(1), seconds=6.0, throttle=0.2, throttle_to=1.0, spool=1.5)
        q = SR // 4
        start, mid, end = (whine_hz(x, int(t * SR), int(t * SR) + q) for t in (0.8, 3.0, 5.6))
        frac = (mid - start) / (end - start)
        self.assertGreater(frac, 0.4)
        self.assertLess(frac, 0.85)

    def test_bad_params_refused(self):
        for kw in ({"throttle": 0}, {"throttle_to": 2}, {"spool": 0}, {"whine": -0.1}, {"seconds": 61}, {"throttle": float("inf")}):
            with self.assertRaises(ValueError, msg=kw):
                S.jet(SR, random.Random(1), **kw)


class Ask(unittest.TestCase):
    def test_vehicle_words(self):
        # Before: every one of these went to the electric motor recipe (about 400 Hz) or nowhere.
        self.assertEqual((S.ask("car engine idling")["recipe"], S.ask("car engine idling")["params"]), ("engine", {"rpm": 800.0}))
        p = S.ask("truck engine revving")
        self.assertEqual((p["recipe"], p["params"]), ("engine", {"cylinders": 6, "rpm_to": 4500.0}))
        self.assertEqual(S.ask("a motorbike")["params"], {"cylinders": 2})
        self.assertEqual(S.ask("jet engine idling")["params"], {"throttle": 0.25})
        self.assertEqual(S.ask("jet engine idling")["recipe"], "jet")
        self.assertEqual(S.ask("jet engine spooling up")["params"], {"throttle": 0.1, "throttle_to": 1.0})
        self.assertEqual(S.ask("electric motor")["recipe"], "motor")
        self.assertEqual(S.ask("car brakes squealing")["recipe"], "squeal")


if __name__ == "__main__":
    unittest.main()
