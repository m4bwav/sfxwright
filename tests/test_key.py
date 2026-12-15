# harvestwright: asfx-sound-design-guides https://www.asoundeffect.com/blog/sound-design-guides/ tier - 2026-12-15
"""check --key: steady pitches read from the spectrum and flagged when they sit off the music's key (OFF_KEY)."""
import contextlib
import io
import json
import math
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx  # noqa: E402
import sfx_audio as A  # noqa: E402

SR = 22050


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sfx.main([str(a) for a in argv])
    return code, json.loads(buf.getvalue())


def tone(hz, seconds=0.4, harmonics=(1.0,), noise=0.0, seed=1):
    rng = random.Random(seed)
    out = []
    for i in range(int(seconds * SR)):
        t = i / SR
        env = min(1.0, t / 0.005) * math.exp(-3 * t)
        s = sum(a * math.sin(2 * math.pi * hz * (k + 1) * t) for k, a in enumerate(harmonics) if hz * (k + 1) < SR / 2)
        out.append(0.5 * env * (s / sum(harmonics) + noise * (2 * rng.random() - 1)))
    return out


class KeyNames(unittest.TestCase):
    def test_scales(self):
        self.assertEqual(A.key_pitch_classes("A minor"), ("A minor", [0, 2, 4, 5, 7, 9, 11]))
        self.assertEqual(A.key_pitch_classes("Am")[1], [0, 2, 4, 5, 7, 9, 11])
        self.assertEqual(A.key_pitch_classes("C")[1], [0, 2, 4, 5, 7, 9, 11])
        self.assertEqual(A.key_pitch_classes("Eb major")[1], [0, 2, 3, 5, 7, 8, 10])
        self.assertEqual(A.key_pitch_classes("e minor pentatonic")[1], [2, 4, 7, 9, 11])
        self.assertEqual(A.key_pitch_classes("A, C, E"), ("C,E,A", [0, 4, 9]))

    def test_bad_names(self):
        for bad in ("H minor", "A dorian", ",", ""):
            with self.assertRaises(ValueError):
                A.key_pitch_classes(bad)

    def test_note_of(self):
        self.assertEqual(A.note_of(440.0)[1], "A4")
        midi, name, cents = A.note_of(466.16)
        self.assertEqual(name, "A#4")
        self.assertLess(abs(cents), 1)
        self.assertEqual(A.note_of(261.63)[1], "C4")


class TonalPeaks(unittest.TestCase):
    def test_pure_and_harmonic_tones(self):
        p = A.tonal_peaks(tone(440.0), SR)
        self.assertEqual(p[0]["note"], "A4")
        self.assertLess(abs(p[0]["cents"]), 5)
        p = A.tonal_peaks(tone(220.0, harmonics=(1.0, 0.6, 0.5, 0.4, 0.3)), SR)
        self.assertEqual(len(p), 1, p)  # the 5th harmonic (C#) folds into A3, so A minor is not flagged
        self.assertEqual(p[0]["note"], "A3")
        self.assertGreaterEqual(p[0]["harmonics"], 3)

    def test_noise_has_no_pitch(self):
        rng = random.Random(3)
        self.assertEqual(A.tonal_peaks([rng.uniform(-0.5, 0.5) for _ in range(SR)], SR), [])
        self.assertEqual(A.tonal_peaks([0.0] * SR, SR), [])
        self.assertEqual(A.tonal_peaks([0.1] * 100, SR), [])

    def test_two_notes(self):
        mix = [a + b for a, b in zip(tone(440.0), tone(554.37))]  # A4 and C#5
        notes = sorted(p["note"] for p in A.tonal_peaks(mix, SR))
        self.assertEqual(notes, ["A4", "C#5"])

    def test_key_fit_and_shift(self):
        _, pcs = A.key_pitch_classes("A minor")
        self.assertEqual(A.key_fit(A.tonal_peaks(tone(440.0), SR), pcs), [])
        off = A.key_fit(A.tonal_peaks(tone(466.16), SR), pcs)
        self.assertEqual(off[0]["note"], "A#4")
        self.assertAlmostEqual(off[0]["shift_st"], -1.0, delta=0.05)
        off = A.key_fit(A.tonal_peaks(tone(452.0), SR), pcs)  # A4 + 47 cents: between notes
        self.assertEqual(len(off), 1)
        self.assertAlmostEqual(off[0]["shift_st"], -0.47, delta=0.05)
        quiet = [a + 0.02 * b for a, b in zip(tone(440.0), tone(466.16))]  # A# 28 dB down is not heard as a pitch
        self.assertEqual(A.key_fit(A.tonal_peaks(quiet, SR), pcs), [])


class CheckKey(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            good, bad, hiss = Path(d) / "a.wav", Path(d) / "bb.wav", Path(d) / "hiss.wav"
            A.write_wav(good, A.Audio(SR, [tone(440.0, noise=0.05)]))
            A.write_wav(bad, A.Audio(SR, [tone(466.16, noise=0.05)]))
            rng = random.Random(5)
            A.write_wav(hiss, A.Audio(SR, [[0.3 * rng.uniform(-1, 1) * math.exp(-4 * i / SR) for i in range(SR)]]))
            code, out = run("check", good, bad, hiss, "--key", "A minor", "--json")
            self.assertEqual(code, 0)
            flags = {r["file"]: r["flags"] for r in out["files"]}
            self.assertNotIn("OFF_KEY", flags["a.wav"])
            self.assertIn("OFF_KEY", flags["bb.wav"])
            self.assertNotIn("OFF_KEY", flags["hiss.wav"])
            r = {r["file"]: r["readings"] for r in out["files"]}
            self.assertEqual(r["bb.wav"]["key"], "A minor")
            self.assertEqual(r["bb.wav"]["off_key"][0]["note"], "A#4")
            self.assertEqual(r["hiss.wav"]["tonal"], [])
            code, out = run("check", good, "--json")
            self.assertNotIn("key", out["files"][0]["readings"])
            code, out = run("check", good, "--key", "A lydian", "--json")
            self.assertFalse(out["ok"])


if __name__ == "__main__":
    unittest.main()
