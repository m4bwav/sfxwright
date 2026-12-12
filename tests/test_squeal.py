# harvestwright: elseviersoftwarex-softx-d-16-00016 https://github.com/ElsevierSoftwareX/SOFTX-D-16-00016 tier - 2026-12-11
"""synth squeal: stick-slip friction locks onto a mode and stays tonal; --ask routes squeal words."""
import random
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx_audio as A  # noqa: E402
import sfx_synth as S  # noqa: E402

SR = 32000


def peak_hz(x):
    x = np.asarray(x)
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    return float(np.fft.rfftfreq(len(x), 1 / SR)[spec.argmax()])


class Squeal(unittest.TestCase):
    def test_tonal_and_locked_to_a_mode(self):
        for seed in (1, 2, 3):  # tuning seeds; seed 7 is held out
            for kind, modes in S.SQUEAL_PRESETS.items():
                x = S.squeal(SR, random.Random(seed), kind=kind, speed=0.3, pressure=0.5)
                self.assertLess(A.spectrum_stats(x, SR)["flatness"], 0.4, kind)
                p = peak_hz(x)
                self.assertTrue(any(abs(p - f) / f < 0.15 for f, _ in modes), (kind, p))

    def test_more_tonal_than_noise(self):
        x = S.squeal(SR, random.Random(1), kind="brake", speed=0.3, pressure=0.5)
        rng = random.Random(1)
        noise = [rng.uniform(-1, 1) for _ in x]
        self.assertLess(A.spectrum_stats(x, SR)["flatness"] * 3, A.spectrum_stats(noise, SR)["flatness"])

    def test_bad_args(self):
        with self.assertRaises(ValueError):
            S.squeal(SR, random.Random(1), kind="violin")
        with self.assertRaises(ValueError):
            S.squeal(SR, random.Random(1), speed=5)

    def test_ask(self):
        for words, kind in (("brakes squealing", "brake"), ("chalk on a chalkboard screech", "chalk"),
                            ("finger squeal on a wineglass rim", "glass")):
            r = S.ask(words)
            self.assertEqual(r["recipe"], "squeal", words)
            self.assertEqual(r["params"]["kind"], kind, words)
