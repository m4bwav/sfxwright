# harvestwright: m1ckc3s-procedural-sounds https://github.com/m1ckc3s/procedural-sounds tier A 2026-12-11
"""level: a set pulled toward one loudness by its loudest 50 ms window, peak-safe, offsets by file name."""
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


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sfx.main([str(a) for a in argv])
    return code, json.loads(buf.getvalue())


def tone(path, amp, seconds, sr=16000, hz=440.0, pad=0.0):
    n = int(seconds * sr)
    x = [0.0] * int(pad * sr) + [amp * math.sin(2 * math.pi * hz * i / sr) for i in range(n)] + [0.0] * int(pad * sr)
    A.write_wav(path, A.Audio(sr, [x]))


class WinDb(unittest.TestCase):
    def test_tick_in_silence_reads_as_loud_as_long_tone(self):
        sr = 16000
        short = [0.5 * math.sin(2 * math.pi * 440 * i / sr) for i in range(int(0.06 * sr))]
        tick = [0.0] * sr + short + [0.0] * sr
        long_ = [0.5 * math.sin(2 * math.pi * 440 * i / sr) for i in range(sr)]
        self.assertLess(abs(A.win_db(tick, sr) - A.win_db(long_, sr)), 0.5)
        whole = lambda x: A.db(math.sqrt(sum(v * v for v in x) / len(x)))
        self.assertGreater(whole(long_) - whole(tick), 10)

    def test_shorter_than_window(self):
        self.assertAlmostEqual(A.win_db([0.5, -0.5] * 10, 16000), A.db(0.5), places=3)


class Gain(unittest.TestCase):
    def test_strength_and_limits(self):
        self.assertEqual(sfx.level_gain(-30, -20, -18, 0.75, -1), (9.0, "target"))
        self.assertEqual(sfx.level_gain(-30, -3, -18, 1.0, -1), (2.0, "peak"))
        self.assertEqual(sfx.level_gain(-80, -70, -18, 1.0, -1), (24.0, "clamp"))
        self.assertEqual(sfx.level_gain(-10, -2, -18, 0.0, -1), (0.0, "target"))


class Level(unittest.TestCase):
    def test_set_spread_shrinks_and_peaks_stay_under_ceiling(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            tone(d / "a.wav", 0.9, 0.3)
            tone(d / "b.wav", 0.05, 0.3)
            tone(d / "hover_c.wav", 0.3, 0.05, pad=0.4)
            code, r = run("level", d / "a.wav", d / "b.wav", d / "hover_c.wav", "--out", d / "out", "--strength", "1", "--offset", "hover_*=-6")
            self.assertEqual(code, 0)
            rows = {x["file"]: x for x in r["files"]}
            self.assertLess(r["spread_after"]["range_db"], r["spread_before"]["range_db"])
            self.assertEqual(rows["hover_c.wav"]["offset_db"], -6.0)
            self.assertAlmostEqual(rows["hover_c.wav"]["win_after_db"], -24.0, delta=0.05)
            for x in rows.values():
                self.assertLessEqual(x["peak_after_db"], -1.0 + 1e-6)
                out = A.read_audio(d / "out" / x["file"])
                self.assertLessEqual(A.db(max(abs(v) for v in out.channels[0])), -0.9)
            self.assertTrue((d / "out" / "a.wav.sfx.json").is_file())

    def test_bad_strength(self):
        with tempfile.TemporaryDirectory() as d:
            tone(Path(d) / "a.wav", 0.5, 0.1)
            with contextlib.redirect_stderr(io.StringIO()):
                code, _ = run("level", Path(d) / "a.wav", "--out", Path(d) / "o", "--strength", "2")
            self.assertNotEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
