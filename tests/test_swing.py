"""synth swing: the whistle sits near 0.2 x speed / thickness, the wake adds the rush above it, and --ask routes swing words to it."""
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx_audio as A  # noqa: E402
import sfx_synth as S  # noqa: E402

SR = 32000
SIZE = 2048


def loudest(x):
    """Start of the loudest 64 ms frame, on a 16 ms step."""
    hop = SIZE // 4
    return max(range(0, len(x) - SIZE, hop), key=lambda i: sum(v * v for v in x[i:i + SIZE]))


def whistle_hz(x):
    """Strongest bin of a Hann frame at the loudest point of the swing."""
    i = loudest(x)
    m = A.magnitudes([v * (0.5 - 0.5 * math.cos(2 * math.pi * k / SIZE)) for k, v in enumerate(x[i:i + SIZE])], SIZE)
    return max(range(2, len(m)), key=lambda k: m[k]) * SR / SIZE


def share_above(x, hz):
    """Share of the power above hz, summed over Hann frames."""
    low = high = 0.0
    cut = int(hz * SIZE / SR)
    for i in range(0, len(x) - SIZE, SIZE // 2):
        m = A.magnitudes([v * (0.5 - 0.5 * math.cos(2 * math.pi * k / SIZE)) for k, v in enumerate(x[i:i + SIZE])], SIZE)
        low += sum(v * v for v in m[2:cut])
        high += sum(v * v for v in m[cut:])
    return high / (low + high)


class Swing(unittest.TestCase):
    def test_whistle_follows_speed_over_thickness(self):
        for seed in (1, 2, 3):  # tuning seeds; seed 7 is held out
            for speed, thick in ((30.0, 0.008), (30.0, 0.016), (15.0, 0.008), (40.0, 0.006)):
                top = 0.198 * speed / thick  # the tone at the tip's peak speed; the frame also holds slower moments
                hz = whistle_hz(S.swing(SR, random.Random(seed), speed=speed, thickness=thick))
                self.assertLess(hz, 1.05 * top, (seed, speed, thick))
                self.assertGreater(hz, 0.5 * top, (seed, speed, thick))

    def test_loudest_in_the_middle_and_no_silent_head(self):
        for seed in (1, 2, 3):
            for kw in ({}, {"seconds": 1.2, "speed": 12.0, "thickness": 0.025, "length": 1.5}):
                x = S.swing(SR, random.Random(seed), **kw)
                at = (loudest(x) + SIZE / 2) / len(x)
                self.assertGreater(at, 0.3, (seed, kw))
                self.assertLess(at, 0.75, (seed, kw))
                self.assertNotIn("LEAD_SILENCE", A.flag(A.measure(A.Audio(SR, [x]))), (seed, kw))

    def test_wake_adds_the_rush_above_the_whistle(self):
        for seed in (1, 2, 3):
            dry, wet = (share_above(S.swing(SR, random.Random(seed), wake=w), 2600) for w in (0.0, 0.6))  # 2600 Hz is 3.5 x the whistle
            self.assertGreater(wet, 4 * dry, (seed, dry, wet))

    def test_held_out(self):
        x = S.swing(SR, random.Random(7))
        self.assertEqual(A.flag(A.measure(A.Audio(SR, [x]))), [])
        self.assertAlmostEqual(whistle_hz(x), HELD_HZ, delta=0.12 * HELD_HZ)
        self.assertAlmostEqual(len(x) / SR, HELD_SECONDS, delta=0.04)

    def test_same_seed_same_sound_and_bad_params_refused(self):
        self.assertEqual(S.render("swing", sr=SR, seed=4), S.render("swing", sr=SR, seed=4))
        for kw in ({"seconds": 0.05}, {"speed": 1.0}, {"speed": 90.0}, {"thickness": 0.0}, {"length": 3.0}, {"wake": 1.5}):
            with self.assertRaises(ValueError):
                S.swing(SR, random.Random(1), **kw)

    def test_ask_routes_swing_words(self):
        p = S.ask("sword swing")
        self.assertEqual((p["recipe"], p["params"]), ("swing", {"thickness": 0.006}))
        self.assertEqual(S.ask("swinging a baseball bat hard")["params"], {"thickness": 0.06, "length": 0.85, "speed": 40.0})
        self.assertEqual(S.ask("whoosh")["recipe"], "whoosh")
        self.assertEqual(S.ask("sword hit")["recipe"], "modal")


HELD_HZ, HELD_SECONDS = 687.5, 0.374  # read once on seed 7 after tuning on seeds 1 to 3

if __name__ == "__main__":
    unittest.main()
