"""footstep on dry leaves, and an animal's foot with claws.

harvestwright: sqv-soft-surfaces https://github.com/Zambrini/squirrel-view-opus-5-6 tier A 2026-12-25"""
import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
from test_sfx import Base, run, Y  # noqa: E402

SR = 22050


def step(seed=1, rng="python", **p):
    return Y.render("footstep", SR, seed, rng, **p)


def cracks(x):
    """Short peaks: 1 ms maxima above 400 Hz that stand 9 dB over the median of the 21 ms around them."""
    x = Y._hp(Y._hp(x, 400.0, SR), 400.0, SR)
    ms = SR // 1000
    e = [20 * math.log10(max(abs(v) for v in x[i:i + ms]) + 1e-6) for i in range(0, len(x) - ms, ms)]
    top, n = max(e), 0
    for i in range(10, len(e) - 10):
        mid = sorted(e[i - 10:i + 11])[10]
        n += e[i] >= e[i - 1] and e[i] > e[i + 1] and e[i] > mid + 9 and e[i] > top - 30
    return n


class Surfaces(Base):
    def test_leaves_crack_and_last(self):
        n = {s: sum(cracks(step(i, surface=s)) for i in range(1, 7)) / 6 for s in ("leaves", "gravel", "grass", "snow")}
        self.assertGreater(n["leaves"], 4)
        self.assertGreater(n["gravel"], 2)
        self.assertLess(max(n["grass"], n["snow"]), 1.5)
        secs = {k: len(step(surface="leaves", **p)) / SR for k, p in (("walk", {}), ("run", {"state": "run"}), ("sneak", {"state": "sneak"}), ("paw", {"foot": "paw"}))}
        self.assertTrue(secs["paw"] < secs["run"] < secs["walk"] < secs["sneak"], secs)

    def test_every_foot_on_every_surface(self):
        for surface in Y.SURFACES:
            for foot in ("shoe", "paw"):
                for state in Y.STEP_PULSES:
                    x = step(2, "splitmix", surface=surface, foot=foot, state=state)
                    self.assertAlmostEqual(max(map(abs, x)), 0.7, places=3)
                    self.assertTrue(all(map(math.isfinite, x)))
                    self.assertEqual((x[0], x[-1]), (0.0, 0.0))
        for sr in (8000, 96000):
            self.assertTrue(Y.render("footstep", sr, 1, surface="leaves", weight=0))

    def test_a_set_of_leaf_takes_is_level(self):
        # one loud crack used to set the peak of a take, and the rest of it came out 3 to 7 dB lower than its neighbours
        for name, p in (("shoe", []), ("paw", ["foot=paw"]), ("run", ["state=run"]), ("gravel", ["surface=gravel"]), ("gravelrun", ["surface=gravel", "state=run"])):
            for seed in (1, 7, 13):
                d = self.d / ("%s%d" % (name, seed))
                args = [a for kv in (p if "gravel" in name else ["surface=leaves"] + p) for a in ("--param", kv)]
                self.assertEqual(run("synth", "footstep", *args, "--takes", 6, "--seed", seed, "--sr", SR, "--out", d)[0], 0)
                code, r = run("set", d)
                self.assertEqual((code, r["flags"]), (0, []), (name, seed, r["rms_spread_db"]))

    def test_seeded_and_not_samey(self):
        self.assertEqual(step(5, surface="leaves"), step(5, surface="leaves"))
        code, r = run("synth", "footstep", "--param", "surface=leaves", "--range", 5, "--sr", SR)
        self.assertEqual((code, r["range"]["samey"]), (0, False))

    def test_claws(self):
        def high(x):
            y = Y._hp(Y._hp(x, 3000.0, SR), 3000.0, SR)
            return sum(v * v for v in y) / sum(v * v for v in x)
        for surface in ("wood", "stone"):
            e = [sum(high(step(i, surface=surface, foot="paw", claws=c)) for i in range(1, 5)) for c in (0, 0.5, 1)]
            self.assertTrue(e[0] * 2 < e[1] < e[2], e)

    def test_bad_params(self):
        for p, words in ((["claws=0.5"], "foot=paw"), (["foot=paw", "surface=snow", "claws=0.5"], "no claws"), (["foot=hoof"], "shoe or paw"),
                         (["state=hop"], "state must be"), (["surface="], "surface must be"), (["surface=moss"], "leaves"), (["weight=-1"], "weight"),
                         (["weight=nan"], "weight"), (["weight="], "weight"), (["weight=9"], "weight"), (["foot=paw", "claws=2"], "claws")):
            code, r = run("synth", "footstep", "--out", self.d / "x.wav", *[a for kv in p for a in ("--param", kv)])
            self.assertEqual(code, 1, p)
            self.assertIn(words, r["error"])
            self.assertFalse((self.d / "x.wav").exists())

    def test_ask(self):
        for words, want in (("footsteps in dry leaves", {"surface": "leaves"}), ("running through leaf litter", {"surface": "leaves", "state": "run"}),
                            ("dog walking on a wood floor", {"surface": "wood", "foot": "paw"}), ("paws on stone", {"surface": "stone", "foot": "paw"}),
                            ("he leaves, footsteps on gravel", {"surface": "gravel"}), ("cat paws in autumn leaves", {"surface": "leaves", "foot": "paw"})):
            r = Y.ask(words)
            self.assertEqual((r.get("recipe"), r.get("params")), ("footstep", want), words)
        self.assertFalse(Y.ask("dog barking").get("ok"))
        self.assertNotEqual(Y.ask("wind in the leaves").get("recipe"), "footstep")


if __name__ == "__main__":
    unittest.main()
