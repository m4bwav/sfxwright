# harvestwright: tsugi-procedural-foley https://tsugi-studio.com/blog/2022/05/24/procedural-foley-sound-design-1/ tier - 2026-12-15
"""synth cloth, roomtone and chop: movements follow speed, the fan moves the bed, the board knock trails the crunch, and --ask routes the words."""
import contextlib
import io
import json
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx  # noqa: E402
import sfx_audio as A  # noqa: E402
import sfx_synth as S  # noqa: E402

SR = 22050


def movements(x, sr):
    """Rises through 25% of the loudest 20 ms frame after a rest under 10%, and the share of frames under 5%."""
    f = A.rms_frames(x, int(0.02 * sr))
    top = max(f)
    n, armed = 0, True
    for v in f:
        if armed and v > 0.25 * top:
            n, armed = n + 1, False
        elif v < 0.10 * top:
            armed = True
    return n, sum(1 for v in f if v < 0.05 * top) / len(f)


def rms_db(x):
    return 10 * math.log10(sum(v * v for v in x) / len(x) + 1e-20)


class Cloth(unittest.TestCase):
    def test_movements_follow_speed_with_rests(self):
        for seed in (1, 2, 3):  # tuning seeds; seed 7 at speed 3 is held out
            for speed in (1.0, 2.0, 4.0):
                x = S.cloth(SR, random.Random(seed), seconds=4.0, speed=speed)
                n, rest = movements(x, SR)
                self.assertAlmostEqual(n / 4.0, speed, delta=0.1 * speed, msg=(seed, speed))
                self.assertGreater(rest, 0.3, (seed, speed))

    def test_weight_darkens(self):
        c = [A.spectrum_stats(S.cloth(SR, random.Random(1), seconds=2.0, weight=w), SR)["centroid_hz"] for w in (0.0, 0.5, 1.0)]
        self.assertGreater(c[0], c[1])
        self.assertGreater(c[1], c[2])

    def test_bad_params_refused(self):
        for kw in ({"speed": 0}, {"speed": 20}, {"weight": 1.5}, {"seconds": 0.1}):
            with self.assertRaises(ValueError, msg=kw):
                S.cloth(SR, random.Random(1), **kw)


class RoomTone(unittest.TestCase):
    def test_fan_brightens_and_speeds_the_hum(self):
        cents, hums = [], []
        for fan in (0.0, 0.5, 1.0):
            x = S.roomtone(SR, random.Random(1), seconds=3.0, fan=fan, hum=1.0)
            cents.append(A.spectrum_stats(x, SR, size=4096)["centroid_hz"])
            pk = A.tonal_peaks(x, SR)
            self.assertTrue(pk, fan)
            self.assertAlmostEqual(pk[0]["hz"], 100.0 * (0.8 + 0.4 * fan), delta=2.0, msg=fan)
        self.assertLess(cents[0], cents[1])
        self.assertLess(cents[1], cents[2])

    def test_no_hum_is_pure_air(self):
        self.assertEqual(A.tonal_peaks(S.roomtone(SR, random.Random(2), seconds=3.0, hum=0.0), SR), [])

    def test_steady_from_start_to_end(self):
        # A bed starts at full level: no spin-up or spin-down like `motor`.
        x = S.roomtone(SR, random.Random(3), seconds=4.0)
        cut = lambda a, b: x[int(a * SR):int(b * SR)]  # noqa: E731
        mid = rms_db(cut(1.5, 2.5))
        self.assertLess(abs(rms_db(cut(0.2, 0.7)) - mid), 3.0)
        self.assertLess(abs(rms_db(cut(3.3, 3.8)) - mid), 3.0)

    def test_bad_params_refused(self):
        for kw in ({"fan": -0.1}, {"hum": 2}, {"hum_hz": 10}, {"seconds": 0.5}):
            with self.assertRaises(ValueError, msg=kw):
                S.roomtone(SR, random.Random(1), **kw)


class Chop(unittest.TestCase):
    def test_one_onset_per_cut_and_the_board_trails(self):
        for seed in (1, 2, 3):
            for cuts, iv in ((4, 0.4), (8, 0.2)):
                x = S.chop(SR, random.Random(seed), cuts=cuts, interval=iv)
                self.assertEqual(len(A.onsets(x, SR)), cuts, (seed, cuts))
                hi = S._hp(S._hp(x, 3000, SR), 3000, SR)
                lo = S._lp(S._lp(x, 500, SR), 500, SR)
                w = int(0.005 * SR)

                def peak_t(y, a, b):
                    f = [sum(v * v for v in y[s:s + w]) for s in range(a, b, w)]
                    return (a + w * f.index(max(f))) / SR

                for k in range(cuts):
                    a, b = max(0, int((0.01 + 0.95 * k * iv) * SR)), int((0.01 + (k + 0.6) * iv) * SR)
                    lag = peak_t(lo, a, b) - peak_t(hi, a, b)
                    self.assertTrue(0.01 <= lag <= 0.045, (seed, cuts, k, lag))

    def test_cuts_vary(self):
        x = S.chop(SR, random.Random(1), cuts=6, interval=0.3)
        peaks = [max(abs(v) for v in x[int((0.01 + k * 0.3) * SR):int((0.01 + k * 0.3 + 0.15) * SR)]) for k in range(6)]
        self.assertGreater(max(peaks) / min(peaks), 1.05)

    def test_bad_params_refused(self):
        for kw in ({"cuts": 0}, {"interval": 0.05}, {"crunch": 0, "board": 0}, {"board": 2}):
            with self.assertRaises(ValueError, msg=kw):
                S.chop(SR, random.Random(1), **kw)


class Ask(unittest.TestCase):
    def check(self, words, recipe, **params):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = sfx.main(["synth", "--ask", words])
        res = json.loads(buf.getvalue())
        self.assertEqual(code, 0, res)
        self.assertEqual(res["recipe"], recipe, words)
        for k, v in params.items():
            self.assertEqual(res["params"].get(k), v, words)

    def test_slow_cloth_finishes_its_movements(self):
        for seed in (1, 2, 3):
            for speed, seconds in ((0.2, 2.0), (0.3, 2.0), (0.2, 0.5), (0.25, 1.0)):
                x = S.cloth(SR, random.Random(seed), seconds=seconds, speed=speed)
                top = max(abs(v) for v in x)
                tail = max(abs(v) for v in x[-int(0.05 * SR):])
                self.assertLess(tail, 0.1 * top, (seed, speed, seconds))

    def test_words(self):
        self.check("cloth rustle", "cloth")
        self.check("jacket movement", "cloth", weight=0.7)
        self.check("room tone", "roomtone")
        self.check("kitchen extractor fan hum", "roomtone", hum=0.6)
        self.check("knife slicing onion", "chop", crunch=0.8)
        self.check("cutting board", "chop")
        self.check("ceiling fan", "motor")  # a bare fan stays the electric motor
        self.check("electric motor hum", "motor")  # a named machine wins over the room bed
        self.check("hum of a fridge motor", "motor")
        self.check("motor humming", "motor")
        self.check("hvac hum", "roomtone", hum=0.6)


if __name__ == "__main__":
    unittest.main()
