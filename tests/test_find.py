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

    def test_ui_clicks_are_listed(self):
        pip = [0.5 * math.sin(2 * math.pi * 2600 * i / SR) for i in range(int(0.01 * SR))]
        gap = [0.0] * int(0.6 * SR)
        rng = random.Random(5)
        for noise in (0.0, 0.004):
            reel = [v + noise * (2 * rng.random() - 1) for v in (gap + pip) * 4 + gap]
            with tempfile.TemporaryDirectory() as d:
                lib = write(Path(d) / "ui.wav", reel)
                code, res = run("find", write(Path(d) / "q.wav", beep(1)), lib, "--segments")
            starts = sorted(h["start_s"] for h in res["hits"])
            self.assertEqual(len(starts), 4, res["hits"])
            for k, s in enumerate(starts):
                self.assertLess(abs(s - (0.6 + 0.61 * k)), 0.02)

    def takes_in_hiss(self, *sounds, gap=0.5, seed=8):
        """Start of each sound and the takes found, over hiss."""
        rng = random.Random(seed)
        reel, starts = [0.0] * int(gap * SR), []
        for x in sounds:
            starts.append(len(reel) / SR)
            reel += list(x) + [0.0] * int(gap * SR)
        return starts, sfx._takes([v + 0.001 * (2 * rng.random() - 1) for v in reel], SR, 4.0)

    def test_one_long_sound_is_one_take(self):
        rng = random.Random(2)
        rumble = [v * (1 - i / (1.3 * SR)) for i, v in enumerate(thud(4, 1.2))]
        low = [0.0] * int(1.2 * SR)  # 45 to 110 Hz partials that beat against each other
        for _ in range(14):
            f, ph = rng.uniform(45, 110), rng.uniform(0, 6.3)
            low = [v + 0.04 * math.sin(2 * math.pi * f * i / SR + ph) * math.exp(-3 * i / SR) for i, v in enumerate(low)]
        crackles = [0.0] * int(0.8 * SR)
        for k in range(27):  # a crackle about every 30 ms
            at = int((k + rng.random() * 0.4) * 0.029 * SR)
            for i in range(200):
                crackles[at + i] += rng.uniform(0.2, 0.6) * (2 * rng.random() - 1) * math.exp(-i / 30)
        creak = sfx.S.render("creak", SR, 3)
        sounds = [rumble, low, crackles, creak]
        starts, takes = self.takes_in_hiss(*sounds)
        self.assertEqual(len(takes), len(sounds), takes)
        for s, (a, b) in zip(starts, takes):
            self.assertLess(abs(a - s), 0.05)

    def test_a_take_that_starts_in_the_ring_of_the_last_is_its_own(self):
        ring = [0.5 * math.sin(2 * math.pi * 500 * i / SR) * math.exp(-3 * i / SR) for i in range(int(1.5 * SR))]
        step = int(0.6 * SR)  # the ring has dropped 16 dB by then, far above the hiss
        row = [0.0] * (2 * step + len(ring))
        for k in range(3):
            for i, v in enumerate(ring):
                row[k * step + i] += v
        starts, takes = self.takes_in_hiss(row)
        self.assertEqual(len(takes), 3, takes)
        for k, (a, b) in enumerate(takes):
            self.assertLess(abs(a - (starts[0] + 0.6 * k)), 0.05)

    def test_digital_silence_is_not_the_noise_floor(self):
        rng = random.Random(6)
        quiet = [v * 0.3 for v in thud(1)]
        gap = [0.0] * int(0.5 * SR)
        room = [v + 0.002 * (2 * rng.random() - 1) for v in (gap + quiet) * 3 + gap]
        takes = sfx._takes([0.0] * int(1.5 * SR) + room + [0.0] * SR, SR, 4.0)
        self.assertEqual(len(takes), 3, takes)
        for k, (a, b) in enumerate(takes):
            self.assertLess(abs(a - (2.0 + 0.9 * k)), 0.05)
            self.assertLess(b, 2.0 + 0.9 * k + 0.45)

    def test_a_gated_reel_keeps_quiet_and_flat_takes_whole(self):
        flat = [0.05 * math.sin(2 * math.pi * 700 * i / SR) for i in range(int(0.4 * SR))]
        gap = [0.0] * int(0.3 * SR)
        takes = sfx._takes(gap + thud(1) + gap + flat + gap + beep(1) + gap, SR, 4.0)
        self.assertEqual(len(takes), 3, takes)
        self.assertLess(abs(takes[1][0] - 1.0), 0.02)
        self.assertLess(abs(takes[1][1] - 1.4), 0.02)

    def test_a_held_tail_is_not_the_noise_floor(self):
        rng = random.Random(9)
        gap = [0.0] * int(0.5 * SR)
        n = int(0.7 * SR)
        for db in (-20, -26, -40):  # the tail under the attack
            g = 10 ** (db / 20)
            tone = [g * math.sin(2 * math.pi * 430 * i / SR) for i in range(n)]
            hiss = [g * (2 * rng.random() - 1) for i in range(n)]
            for tail in (tone, hiss):
                take = [0.5 * (v * min(1, (n - i) / 400) + math.sin(2 * math.pi * 240 * i / SR) * math.exp(-40 * i / SR)) for i, v in enumerate(tail)]
                takes = sfx._takes((gap + take) * 3 + gap, SR, 4.0)
                self.assertEqual(len(takes), 3, takes)
                for k, (a, b) in enumerate(takes):
                    self.assertLess(abs(a - (0.5 + 1.2 * k)), 0.03)
                    self.assertGreater(b - a, 0.65)
        riser = sfx.S.render("riser", SR, 1)  # starts quiet and noisy: not room noise either
        (a, b), = sfx._takes(gap + riser + gap, SR, 4.0)
        self.assertGreater(b - a, 0.9 * len(riser) / SR)

    def test_a_knock_early_in_a_smooth_ring_is_its_own(self):
        bell = [0.35 * math.sin(2 * math.pi * 640 * i / SR) * math.exp(-2.5 * i / SR) for i in range(2 * SR)]
        rng = random.Random(4)
        for i in range(int(0.15 * SR)):  # 0.35 s in, under 10 dB over the bell
            bell[int(0.35 * SR) + i] += 0.6 * (2 * rng.random() - 1) * math.exp(-40 * i / SR)
        starts, takes = self.takes_in_hiss(bell)
        self.assertEqual(len(takes), 2, takes)
        self.assertLess(abs(takes[1][0] - (starts[0] + 0.35)), 0.05)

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
