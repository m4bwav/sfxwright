# harvestwright: elseviersoftwarex-softx-d-16-00016 https://github.com/ElsevierSoftwareX/SOFTX-D-16-00016 tier - 2026-12-11
"""synth squeal: a hinge slides and ticks, a brake cries over a slowing wheel, a glass swells and beats; chalk is unchanged."""
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx_audio as A  # noqa: E402
import sfx_synth as S  # noqa: E402

SR = 32000


def peak_hz(x):
    n = 1 << (len(x) - 1).bit_length()
    mags = A.magnitudes(x, size=n)  # Hann window, zero-padded, stdlib FFT
    return mags.index(max(mags)) * SR / n


def level(x, a, b):
    part = x[int(a * len(x)):int(b * len(x))]
    return (sum(v * v for v in part) / len(part)) ** 0.5


def rates(x, lo, hi, step=0.05):
    """Strongest pitch in lo to hi Hz for each window of 64 ms, None where the window is quiet."""
    top, out = level(x, 0, 1), []
    for i in range(0, len(x) - 2048, int(step * SR)):
        w = x[i:i + 2048]
        m = A.magnitudes(w, size=2048)
        a, b = int(lo * 2048 / SR), int(hi * 2048 / SR)
        k = max(range(a, b), key=lambda j: m[j])
        out.append(k * SR / 2048 if level(w, 0, 1) > 0.3 * top else None)
    return out


class Squeal(unittest.TestCase):
    def test_chalk_stays_on_its_modes(self):  # no exact samples here: the solver is chaotic, so they differ per platform
        for seed in (1, 2, 3):
            x = S.squeal(SR, random.Random(seed), kind="chalk")
            self.assertLess(A.spectrum_stats(x, SR)["flatness"], 0.4, seed)
            p = peak_hz(x)
            self.assertTrue(any(abs(p - f) / f < 0.15 for f, _ in S.CHALK), (seed, p))

    def test_hinge_moves(self):
        for seed in (1, 2, 3):
            r = [v for v in rates(S.squeal(SR, random.Random(seed), kind="hinge"), 150, 5000) if v]
            self.assertGreater(len(set(r)), len(r) * 0.4, seed)  # an organ tone stays in one or two bins

    def test_hinge_has_rests(self):
        for seed in (1, 2, 3):
            x = S.squeal(SR, random.Random(seed), kind="hinge")
            self.assertIn(None, rates(x, 150, 5000), seed)

    def test_brake_is_one_tone_and_stops(self):
        for seed in (1, 2, 3):
            x = S.squeal(SR, random.Random(seed), kind="brake")
            self.assertTrue(1900 < peak_hz(S._hp(S._hp(x, 1500, SR), 1500, SR)) < 2800, seed)
            full = x + [0.0] * (int(1.6 * SR) - len(x))  # quiet ends are trimmed
            self.assertLess(level(full, 0.96, 1.0), 0.1 * level(full, 0, 0.9), seed)

    def test_brake_wheel_slows(self):
        x = S.squeal(SR, random.Random(1), kind="brake", pressure=0.0)
        low = S._lp(S._lp(x, 300, SR), 300, SR)
        self.assertGreater(level(low, 0.05, 0.3), 2 * level(low, 0.7, 0.9))

    def test_glass_swells_beats_and_rings(self):
        x = S.squeal(SR, random.Random(1), kind="glass")
        self.assertLess(level(x, 0, 0.03), 0.3 * level(x, 0.3, 0.7))
        w = [level(x, k / 70, (k + 1) / 70) for k in range(14, 50)]
        dips = sum(w[i] < w[i - 1] and w[i] <= w[i + 1] for i in range(1, len(w) - 1))
        self.assertIn(dips, (3, 4, 5, 6))  # 1.8 s at 2.2 beats a second, give or take the grip
        self.assertGreater(level(x, 0.8, 0.85), 0.02 * level(x, 0.3, 0.7))

    def test_length_and_range(self):
        for kind, want in (("hinge", 1.8), ("brake", 1.6), ("glass", 3.5), ("chalk", 1.2)):
            self.assertTrue(0.85 * want < len(S.squeal(SR, random.Random(2), kind=kind)) / SR <= want + 0.01, kind)
        for kind in ("hinge", "brake", "glass"):
            for speed, pressure, seconds in ((0.02, 0.0, 0.2), (1.0, 1.0, 0.5), (0.02, 1.0, 4.0), (1.0, 0.0, 2.0)):
                x = S.squeal(16000, random.Random(5), kind=kind, speed=speed, pressure=pressure, seconds=seconds)
                self.assertTrue(x and max(abs(v) for v in x) <= 0.61 and x[-1] == 0, (kind, speed, pressure, seconds))

    def test_bad_args(self):
        with self.assertRaises(ValueError):
            S.squeal(SR, random.Random(1), kind="violin")
        with self.assertRaises(ValueError):
            S.squeal(SR, random.Random(1), speed=5)
        for s in (0, 0.1, 61):
            with self.assertRaises(ValueError):
                S.squeal(SR, random.Random(1), seconds=s)

    def test_ask(self):
        for words, kind in (("brakes squealing", "brake"), ("chalk on a chalkboard screech", "chalk"),
                            ("finger squeal on a wineglass rim", "glass")):
            r = S.ask(words)
            self.assertEqual(r["recipe"], "squeal", words)
            self.assertEqual(r["params"]["kind"], kind, words)
