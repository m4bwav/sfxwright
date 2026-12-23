# harvestwright: soundcodex-pd-droid https://www.youtube.com/watch?v=2JSQqL_Nhd0 tier - 2026-12-22
"""synth droid: chatter mixes jumps and slides inside lo..hi, readout loops a stepped pattern, no step clicks, and --ask routes robot words."""
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx_audio as A  # noqa: E402
import sfx_synth as S  # noqa: E402

SR = 16000


def moving_share(freqs):
    """Share of 10 ms frames in which the pitch moves by more than a twentieth of a semitone."""
    hop = SR // 100
    f = freqs[::hop]
    return sum(1 for a, b in zip(f, f[1:]) if abs(math.log2(b / a)) * 12 > 0.05) / (len(f) - 1)


def crossing_hz(x, a, b):
    """Pitch of a clean sine between two times, from its zero crossings."""
    part = x[int(a * SR):int(b * SR)]
    at = [i for i in range(1, len(part)) if part[i - 1] < 0 <= part[i]]
    return (len(at) - 1) * SR / (at[-1] - at[0])


def share_db_above(x, sr, cut):
    size, high, total = 2048, 0.0, 0.0
    for start in range(0, len(x) - size, size * 2):
        for i, v in enumerate(A.magnitudes(x[start:start + size], size)):
            total += v * v
            high += v * v if i * sr / size > cut else 0.0
    return 10 * math.log10(high / total + 1e-15)


class Chatter(unittest.TestCase):
    def test_glide_sets_the_share_of_slides(self):
        for seed in (1, 2, 3):
            share = [moving_share(S._droid_chatter(SR * 8, SR, random.Random(seed), 8.0, 300.0, 3500.0, g)[0]) for g in (0.0, 0.5, 1.0)]
            self.assertLess(share[0], 0.2, seed)
            self.assertLess(share[0] + 0.1, share[1], seed)
            self.assertLess(share[1] + 0.1, share[2], seed)

    def test_pitch_stays_in_range(self):
        for glide in (0.0, 1.0):
            f, a = S._droid_chatter(SR * 4, SR, random.Random(5), 20.0, 400.0, 1600.0, glide)
            self.assertGreaterEqual(min(f), 399.9)
            self.assertLessEqual(max(f), 1600.1)
            self.assertGreaterEqual(min(a), 0.0)
            self.assertLessEqual(max(a), 1.0)

    def test_keeps_the_asked_length(self):
        # A closing pause used to be trimmed off: rate 1, seed 36 gave 1.006 s of 2.
        for rate, seeds in ((1.0, (36, 1, 2)), (4.0, range(1, 9)), (8.0, range(1, 9))):
            for seed in seeds:
                x = S.render("droid", sr=8000, seed=seed, rate=rate)
                self.assertEqual(len(x), 16000, (rate, seed))
                self.assertGreater(max(abs(v) for v in x[-400:]), 0.05, (rate, seed))  # sounding, not padded
        self.assertEqual(len(S.render("droid", sr=8000, seed=3, kind="readout", seconds=1.7)), 13600)

    def test_speaks_at_once(self):
        for seed in range(1, 9):
            x = S.droid(SR, random.Random(seed), voice=0.0)
            self.assertGreater(max(abs(v) for v in x[:int(0.05 * SR)]), 0.1, seed)


class Readout(unittest.TestCase):
    def test_steps_follow_the_rate_and_hold(self):
        x = S.droid(SR, random.Random(2), kind="readout", rate=5.0, voice=0.0)
        for k in range(1, 9):  # each fifth of a second holds one pitch
            first, second = crossing_hz(x, k / 5 + 0.02, k / 5 + 0.1), crossing_hz(x, k / 5 + 0.1, k / 5 + 0.18)
            self.assertAlmostEqual(first, second, delta=0.03 * first, msg=k)

    def test_pattern_closes_on_the_end(self):
        """The step after the last one would be the first again, at lengths and rates that do not divide too."""
        for seconds, rate in ((1.0, 8.0), (2.0, 8.0), (4.0, 8.0), (2.0, 5.0), (1.7, 7.3), (0.2, 30.0)):
            n, steps = int(seconds * SR), round(seconds * rate)
            for seed in range(1, 9):
                f, _ = S._droid_readout(n, SR, random.Random(seed), rate, 300.0, 3000.0)
                at = [math.log(f[int((k + 0.9) * n / steps)] / 300.0, 10) for k in range(steps)]
                self.assertGreater(max(at) - min(at), 0.1, (seconds, rate, seed))
                turns = sum((b - a) % 1.0 for a, b in zip(at, at[1:] + at[:1]))
                self.assertAlmostEqual((at[0] - at[-1]) % 1.0, (at[1] - at[0]) % 1.0, places=2, msg=(seconds, rate, seed))
                self.assertAlmostEqual(turns, round(turns), places=2)

    def test_loop_join_is_like_the_joins_inside(self):
        """Played as a loop, the step from the end to the start dips no longer than any other step: a closing fade made it stand out."""
        def level(x, a, b):
            part = [x[i % len(x)] for i in range(a, b)]
            return math.sqrt(sum(v * v for v in part) / len(part))
        for seconds, rate in ((2.0, 8.0), (1.5, 5.0), (1.7, 7.3)):
            steps, near = round(seconds * rate), int(0.008 * SR)
            for seed in range(1, 5):
                x = S.droid(SR, random.Random(seed), kind="readout", seconds=seconds, rate=rate, lo=1000.0, voice=0.0)
                each = len(x) / steps
                dips = [level(x, int(k * each) - near, int(k * each) + near) / level(x, int((k + 0.2) * each), int((k + 0.8) * each)) for k in range(steps)]
                self.assertGreater(dips[0], 0.93 * min(dips[1:]), (seconds, rate, seed))
                self.assertLess(abs(x[0]) + abs(x[-1]), 0.01)

    def test_glide_refused(self):
        with self.assertRaises(ValueError):
            S.droid(SR, random.Random(1), kind="readout", glide=0.9)

    def test_pattern_repeats(self):
        class Four(random.Random):  # the 4:1 pattern
            def choice(self, seq):
                return 4.0
        f, _ = S._droid_readout(SR * 4, SR, Four(1), 8.0, 300.0, 3000.0)
        step = [f[int((k + 0.5) / 8 * SR)] for k in range(24)]
        self.assertEqual(len({round(v, 3) for v in step[:4]}), 4)
        for a, b in zip(step, step[4:]):
            self.assertAlmostEqual(a, b, delta=0.01 * a)


class Sound(unittest.TestCase):
    def test_voice_adds_sidebands(self):
        """The throat spreads the tone to about 250 Hz either side; without it the energy sits on the step's own pitch."""
        def off_tone(voice):
            x = S.droid(SR, random.Random(4), kind="readout", rate=1.0, voice=voice)
            mags = [v * v for v in A.magnitudes(x[SR // 4:SR // 4 + 4096], 4096)]
            top = max(range(len(mags)), key=mags.__getitem__)
            return 1 - sum(mags[max(0, top - 4):top + 5]) / sum(mags)
        self.assertLess(off_tone(0.0), 0.02)
        self.assertGreater(off_tone(1.0), 0.3)

    def test_steps_do_not_click(self):
        # The CLICK flag of `check` also fires on clean low sines, so ask for the thing itself: energy far above hi.
        for kind in S.DROIDS:
            x = S.droid(44100, random.Random(3), kind=kind, seconds=1.0)
            self.assertLess(share_db_above(x, 44100, 7000), -65, kind)
            planted = list(x)
            planted[len(x) // 2] += 0.5
            self.assertGreater(share_db_above(planted, 44100, 7000), -65, kind)

    def test_edges_and_repeat(self):
        for kw in ({"kind": "chatter"}, {"kind": "readout"}, {"rate": 1, "seconds": 0.2}, {"rate": 30, "lo": 50, "hi": 51}):
            x = S.render("droid", sr=SR, seed=9, **kw)
            self.assertEqual(x, S.render("droid", sr=SR, seed=9, **kw), kw)
            self.assertTrue(all(math.isfinite(v) for v in x), kw)
            self.assertAlmostEqual(max(abs(v) for v in x), 0.7, places=3, msg=kw)
        self.assertTrue(S.render("droid", sr=SR, seed=9, rng_kind="splitmix"))

    def test_bad_params_refused(self):
        nan = float("nan")
        for kw in ({"kind": "speech"}, {"seconds": 0}, {"seconds": nan}, {"rate": 0}, {"rate": -3}, {"rate": nan}, {"rate": 31},
                   {"lo": 0}, {"lo": 900, "hi": 900}, {"lo": 2000, "hi": 500}, {"hi": 9000}, {"hi": nan}, {"glide": 1.1}, {"glide": nan},
                   {"voice": -0.1}, {"voice": nan}):
            with self.assertRaises(ValueError, msg=kw):
                S.droid(44100, random.Random(1), **kw)
        with self.assertRaises(ValueError):
            S.droid(8000, random.Random(1), hi=4000)


class Ask(unittest.TestCase):
    def test_robot_words(self):
        # Before: "no recipe fits these words", or one plain beep.
        for words, kind in (("droid talking", "chatter"), ("a robot chattering", "chatter"), ("computer readout", "readout"),
                            ("robot beeping", "chatter"), ("computer read-outs", "readout"), ("android chatter", "chatter"),
                            ("retro computer data tones loop", "readout"), ("robot voice without words", "chatter"),
                            ("little astromech style robot chirping happily", "chatter"), ("beeps from a tiny robot", "chatter"),
                            ("a beeping robot", "chatter")):
            r = S.ask(words)
            self.assertEqual((r.get("recipe"), r.get("params", {}).get("kind")), ("droid", kind), words)
        self.assertEqual(S.ask("sad robot")["params"], {"rate": 4.0, "kind": "chatter"})

    def test_robot_is_only_a_name(self):
        """Speech and robot actions are refused, as before droid; so is the bare word."""
        for words in ("a robot saying hello", "robot voice says warning intruder", "text to speech robot voice", "maintenance droid says yes",
                      "robot exploding", "robot door opening", "robot vacuum cleaner", "robot powering down", "robot voice: please stand clear",
                      "robot talking about the weather", "people chattering at a robot exhibition", "chirps from an android phone",
                      "telemetry antenna rotating", "whistling robot kettle", "computer data center hum and robot", "robot", "without robot beeps", ""):
            self.assertNotEqual(S.ask(words).get("recipe"), "droid", words)
        self.assertEqual(S.ask("robot tearing metal")["cannot"], ["tearing"])

    def test_a_thing_after_the_sound_word_is_what_sounds(self):
        """ "robot whistling kettle" got droid babble, though "whistling robot kettle" was refused."""
        for words in ("robot whistling kettle", "droid beeping microwave", "robot gurgling drain", "robot chirping whistling teapot",
                      "robot chattering squirrel", "robotic whistling steam valve", "robot whistling old kettle", "robot beeping two microwaves",
                      "robot beeping vending machine", "robot chirping hummingbirds", "robot trilling cellphone", "robot gurgling percolator",
                      "robot beeping while it reads a sentence"):
            r = S.ask(words)
            self.assertFalse(r["ok"], words)  # never a plain beep or a cricket for the robot's own sound word
            self.assertEqual(r["nearest"]["recipe"], "droid", words)
        self.assertIn("'kettle'", S.ask("robot whistling old kettle")["error"])
        self.assertEqual(S.ask("robot beeping lorry")["recipe"], "engine")  # a thing with a recipe of its own gets it

    def test_other_words_leave_the_sound_with_the_robot(self):
        for words in ("robot whistling", "robot beeping angrily", "droid chirping in the distance", "robot babbling nonsense", "robot beeping hello",
                      "robot chirping and beeping", "robot chirping confirmation", "robot beeping 3 times", "droid whistling somewhere",
                      "robot beeping sequence", "robot chatter ambience", "robot chirping robot", "robot beeping louder", "robot gurgling underwater",
                      "robot whistling near a kettle", "robot beeping, cartoon style", "robot beeping: microwave mood", "robot beeping - angry",
                      "droid beeping (small speaker)", "robot beeping.", "robot whistling like a bird"):
            self.assertEqual(S.ask(words).get("recipe"), "droid", words)

    def test_the_named_thing_wins(self):
        for words, recipe in (("robot footsteps on metal", "footstep"), ("robot arm servo motor", "motor"), ("robot punch", "impact"),
                              ("computer mouse click", "click"), ("computer fan hum", "motor"), ("android phone notification", "beep"),
                              ("robot cricket chirping", "cricket"), ("robot laser beeping", "retro"), ("computer beep", "beep")):
            self.assertEqual(S.ask(words).get("recipe"), recipe, words)
        for words in ("computer keyboard typing", "crowd chatter in a cafe", "teeth chattering"):
            self.assertFalse(S.ask(words)["ok"], words)


if __name__ == "__main__":
    unittest.main()
