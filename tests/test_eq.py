# harvestwright: envato-ai-sound https://elements.envato.com/learn/c/ai-creativity/ai-sound-generation blog - 2026-12-15
"""edit --op highpass, lowpass, bell: second-order filters (RBJ cookbook) checked on sine tones."""
import contextlib
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx  # noqa: E402
import sfx_audio as A  # noqa: E402

SR = 16000


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sfx.main([str(a) for a in argv])
    return code, json.loads(buf.getvalue())


def sine(hz, seconds=0.5, amp=0.5):
    return A.Audio(SR, [[amp * math.sin(2 * math.pi * hz * i / SR) for i in range(int(seconds * SR))]])


def gain_db(before, after):
    """Level change over the second half, after the filter has settled."""
    rms = lambda c: math.sqrt(sum(v * v for v in c[len(c) // 2:]) / (len(c) - len(c) // 2))
    return A.db(rms(after.channels[0]) / rms(before.channels[0]))


def amp_at(c, hz):
    """Amplitude of one frequency over the second half (a single-bin DFT on whole cycles)."""
    seg = c[len(c) // 2:]
    re = sum(v * math.cos(2 * math.pi * hz * i / SR) for i, v in enumerate(seg))
    im = sum(v * math.sin(2 * math.pi * hz * i / SR) for i, v in enumerate(seg))
    return 2 * math.hypot(re, im) / len(seg)


class Response(unittest.TestCase):
    def check(self, kind, hz, tone, want, tol=0.3, **kw):
        x = sine(tone)
        self.assertAlmostEqual(gain_db(x, sfx.eq(x, kind, hz, **kw)), want, delta=tol)

    def test_highpass_corner_and_slope(self):
        self.check("highpass", 200, 200, -3.01)
        self.check("highpass", 200, 2000, 0.0, tol=0.1)
        self.check("highpass", 200, 50, -24.1, tol=0.6)  # two octaves under: 12 dB per octave

    def test_two_stages_meet_at_minus_six(self):
        self.check("highpass", 200, 200, -6.02, stages=2)
        self.check("highpass", 200, 50, -48.2, tol=1.0, stages=2)

    def test_lowpass(self):
        self.check("lowpass", 1000, 1000, -3.01)
        self.check("lowpass", 1000, 100, 0.0, tol=0.1)

    def test_bell_cuts_its_centre_only(self):
        self.check("bell", 4500, 4500, -4.0, gain_db=-4.0, q=1.0)
        self.check("bell", 4500, 300, 0.0, tol=0.1, gain_db=-4.0, q=1.0)
        self.check("bell", 1000, 1000, 6.0, gain_db=6.0, q=1.0)


class Cli(unittest.TestCase):
    def test_highpass_removes_hum_and_keeps_tone(self):
        with tempfile.TemporaryDirectory() as d:
            x = [0.3 * math.sin(2 * math.pi * 50 * i / SR) + 0.3 * math.sin(2 * math.pi * 2000 * i / SR) for i in range(SR // 2)]
            A.write_wav(Path(d) / "in.wav", A.Audio(SR, [x, list(x)]))
            code, res = run("edit", Path(d) / "in.wav", Path(d) / "out.wav", "--op", "highpass", "--hz", 200, "--stages", 2)
            self.assertEqual(code, 0, res)
            y = A.read_audio(Path(d) / "out.wav")
            self.assertEqual(len(y.channels), 2)
            self.assertLess(A.db(amp_at(y.channels[1], 50) / 0.3), -40)
            self.assertAlmostEqual(A.db(amp_at(y.channels[0], 2000) / 0.3), 0.0, delta=0.2)
            side = json.loads((Path(d) / "out.wav.sfx.json").read_text(encoding="utf-8"))
            self.assertIn("highpass", json.dumps(side))

    def test_bell_needs_value_and_hz_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            A.write_wav(Path(d) / "in.wav", sine(1000))
            code, res = run("edit", Path(d) / "in.wav", Path(d) / "o.wav", "--op", "bell", "--hz", 4000)
            self.assertEqual(code, 1)
            self.assertIn("--value", res["error"])
            code, res = run("edit", Path(d) / "in.wav", Path(d) / "o.wav", "--op", "lowpass", "--hz", 9000)
            self.assertEqual(code, 1)
            self.assertIn("45%", res["error"])
            code, res = run("edit", Path(d) / "in.wav", Path(d) / "o.wav", "--op", "highpass")
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
