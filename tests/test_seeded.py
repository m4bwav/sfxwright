"""Seeded takes: the portable SplitMix64 RNG matches procwright's, --twice and --range read the takes,
the new retro kinds render, and --mp4 writes a waveform-playhead video through the vendored avclip.py."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "sfxwright" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import sfx_synth as S  # noqa: E402
import avclip  # noqa: E402


def run(*args):
    p = subprocess.run([sys.executable, str(SCRIPTS / "sfx.py")] + list(args), capture_output=True, text=True)
    return json.loads(p.stdout)


class Seeded(unittest.TestCase):
    def test_splitmix_matches_procwright(self):
        # Reference values from procwright pcg.py: Rng(7, "sfxwright", "retro").next64() twice, then below(1000).
        r = S.SplitMix(7, "sfxwright", "retro")
        self.assertEqual(r.next64(), 9711955854668146604)
        self.assertEqual(r.next64(), 15400362517755713089)
        self.assertEqual(r.below(1000), 597)

    def test_default_rng_unchanged_and_splitmix_differs(self):
        a = S.render("retro", sr=22050, seed=7)
        b = S.render("retro", sr=22050, seed=7, rng_kind="python")
        c = S.render("retro", sr=22050, seed=7, rng_kind="splitmix")
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(c, S.render("retro", sr=22050, seed=7, rng_kind="splitmix"))

    def test_splitmix_runs_every_recipe_method(self):
        r = S.SplitMix(1)
        xs = [r.random(), r.uniform(2, 3), r.randrange(5), r.randrange(2, 4), r.randint(1, 2), r.choice("ab"), r.expovariate(2.0), r.gauss(0, 1)]
        self.assertTrue(0 <= xs[0] < 1 and 2 <= xs[1] < 3 and 0 <= xs[2] < 5 and 2 <= xs[3] < 4)
        seq = list(range(10))
        r.shuffle(seq)
        self.assertEqual(sorted(seq), list(range(10)))

    def test_new_retro_kinds(self):
        for k in ("select", "hurt", "teleport"):
            x = S.render("retro", sr=22050, seed=3, kind=k)
            self.assertGreater(len(x), 1000)
            self.assertGreater(max(abs(v) for v in x), 0.1)

    def test_twice(self):
        out = run("synth", "retro", "--twice", "--param", "kind=laser")
        self.assertTrue(out["ok"] and out["twice"]["identical"])

    def test_range(self):
        out = run("synth", "retro", "--range", "5", "--param", "kind=jump")["range"]
        self.assertEqual(out["seeds"], 5)
        self.assertEqual(out["distinct"], 5)
        self.assertLessEqual(out["seconds"]["min"], out["seconds"]["max"])
        flat = run("synth", "beep", "--range", "3")["range"]
        self.assertTrue(flat["samey"])  # beep has no seeded part: every take is the same

    def test_playhead_math(self):
        self.assertEqual(avclip.VERSION, "0.1.2")
        self.assertEqual(avclip.playhead_x(0.0, 44100, 44100), avclip.X0)
        self.assertIn(avclip.playhead_x(1.0, 44100, 44100), (avclip.X1 - 1, avclip.X1))

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_mp4(self):
        with tempfile.TemporaryDirectory() as td:
            out = run("synth", "retro", "--seed", "7", "--out", str(Path(td) / "a.wav"), "--mp4", str(Path(td) / "a.mp4"))
            self.assertTrue(out["ok"])
            self.assertGreater((Path(td) / "a.mp4").stat().st_size, 2000)


if __name__ == "__main__":
    unittest.main()
