# harvestwright: pe-sfx-category https://www.production-expert.com/production-expert-1/category/Sound+Effects tier - 2026-12-15
"""find: rank a library by how close each sound is to a query, with takes inside long files on --segments."""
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


def thud(seed, seconds=0.4):
    """Low noise through a resonator near 150 Hz, fast attack, long decay."""
    rng = random.Random(seed)
    f0 = 150 * rng.uniform(0.9, 1.1)
    r = math.exp(-math.pi * f0 / 3 / SR)
    c = 2 * r * math.cos(2 * math.pi * f0 / SR)
    y1 = y2 = 0.0
    out = []
    for i in range(int(seconds * SR)):
        y = (2 * rng.random() - 1) * (1 - r) + c * y1 - r * r * y2
        y2, y1 = y1, y
        out.append(y * math.exp(-8 * i / SR))
    top = max(abs(v) for v in out)
    return [0.7 * v / top for v in out]


def beep(seed, seconds=0.15):
    """A bright square-ish tone near 2 kHz with a flat top and a short release."""
    hz = 2000 * random.Random(seed).uniform(0.95, 1.05)
    n = int(seconds * SR)
    return [0.5 * math.copysign(1, math.sin(2 * math.pi * hz * i / SR)) * min(1, i / 40, (n - i) / 200) for i in range(n)]


def write(path, mono):
    A.write_wav(path, A.Audio(SR, [mono]))
    return path


class Print(unittest.TestCase):
    def test_silent_is_none(self):
        self.assertIsNone(A.sound_print([0.0] * 2000, SR))

    def test_level_free(self):
        x = thud(1)
        p, q = A.sound_print(x, SR), A.sound_print([v * 0.1 for v in x], SR)
        self.assertLess(A.print_distance(p, q)["distance"], 0.5)

    def test_unlike_sounds_are_far(self):
        p, q, r = A.sound_print(thud(1), SR), A.sound_print(thud(2), SR), A.sound_print(beep(1), SR)
        self.assertLess(A.print_distance(p, q)["distance"], A.print_distance(p, r)["distance"])


class Find(unittest.TestCase):
    def test_same_kind_ranks_first(self):
        with tempfile.TemporaryDirectory() as d:
            lib = Path(d) / "lib"
            (lib / "sub").mkdir(parents=True)
            for k in range(3):
                write(lib / ("a%d.wav" % k), thud(10 + k))
                write(lib / "sub" / ("b%d.wav" % k), beep(10 + k))
            q = write(Path(d) / "q.wav", thud(99))
            code, res = run("find", q, lib, "--top", "3")
            self.assertEqual(code, 0)
            self.assertEqual(res["searched_files"], 6)
            self.assertEqual(sorted(Path(h["file"]).name for h in res["hits"]), ["a0.wav", "a1.wav", "a2.wav"])
            code, res = run("find", q, lib, "--top", "3", "--flat")
            self.assertEqual(res["searched_files"], 3)

    def test_query_inside_library_is_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            q = write(Path(d) / "q.wav", beep(1))
            write(Path(d) / "other.wav", beep(2))
            code, res = run("find", q, d)
            self.assertEqual(res["searched_files"], 1)
            self.assertEqual(Path(res["hits"][0]["file"]).name, "other.wav")

    def test_segments_find_the_take_inside(self):
        with tempfile.TemporaryDirectory() as d:
            gap = [0.0] * int(0.5 * SR)
            reel = gap + thud(1) + gap + beep(1) + gap + thud(2) + gap
            start = (len(gap) * 2 + len(thud(1))) / SR
            lib = write(Path(d) / "reel.wav", reel)
            q = write(Path(d) / "q.wav", beep(7))
            code, res = run("find", q, lib, "--segments")
            self.assertGreaterEqual(res["searched_items"], 3)
            top = res["hits"][0]
            self.assertLess(abs(top["start_s"] - start), 0.05)
            code, res = run("find", q, lib)
            self.assertEqual(res["searched_items"], 1)

    def test_takes_end_at_the_noise_floor(self):
        rng = random.Random(3)
        hiss = lambda sec: [0.003 * (2 * rng.random() - 1) for _ in range(int(sec * SR))]
        swell = [0.5 * math.sin(math.pi * i / int(0.6 * SR)) ** 3 * (2 * rng.random() - 1) for i in range(int(0.6 * SR))]
        crackles = []
        for k in range(5):  # one burst: five crackles 50 ms apart
            crackles += [0.6 * (2 * rng.random() - 1) * math.exp(-i / (0.002 * SR)) for i in range(int(0.01 * SR))] + [0.0] * int(0.04 * SR)
        parts = [hiss(0.5), thud(1), hiss(0.15), swell, hiss(0.6), crackles, hiss(0.8)]
        edges, t = [], 0.0
        for p in parts:
            edges.append(t)
            t += len(p) / SR
        reel = [v for p in parts for v in p]
        reel = [v + 0.003 * (2 * rng.random() - 1) for v in reel]
        takes = sfx._takes(reel, SR, 4.0)
        self.assertEqual(len(takes), 3, takes)  # thud, the slow whoosh, one crackle burst
        (s1, e1), (s2, e2), (s3, e3) = takes
        self.assertLess(e1, edges[3] + 0.02)  # the thud ends before the whoosh starts
        self.assertLess(abs(s2 - edges[3]), 0.15)  # the whoosh is its own take despite its slow attack
        self.assertLess(e2, edges[5])  # and the gap noise after it is left out
        self.assertLess(abs(s3 - edges[5]), 0.03)
        self.assertLess(e3, edges[6] + 0.05)  # the trailing gap noise is not in the crackle take

    def test_errors(self):
        with tempfile.TemporaryDirectory() as d:
            q = write(Path(d) / "q.wav", beep(1))
            code, res = run("find", q, Path(d) / "missing")
            self.assertEqual((code, res["ok"]), (1, False))
            code, res = run("find", q, d)
            self.assertEqual((code, res["ok"]), (1, False))
            silent = write(Path(d) / "s.wav", [0.0] * 4000)
            code, res = run("find", silent, d)
            self.assertIn("silent", res["error"])


if __name__ == "__main__":
    unittest.main()
