"""melody: seeded tunes of 3, 4, 6, 8 and 12 notes fill whole bars and never land on a known game tune, the effect peaks
at the bar line where music enters and rings on in the tune's own notes, one seed gives one result, and --check finds a tune inside another."""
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
import sfx_melody as M  # noqa: E402

SR = 11025


def cli(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sfx.main(list(argv))
    return code, json.loads(buf.getvalue().strip().splitlines()[-1])


def rms(x):
    return math.sqrt(sum(v * v for v in x) / max(1, len(x)))


class Tunes(unittest.TestCase):
    def test_every_length_fills_whole_bars_from_the_five_notes(self):
        for count in M.COUNTS:
            for meter in (3, 4):
                for mood, (_, steps) in M.MOODS.items():
                    for seed in range(25):
                        t = M.generate(seed, count, mood, 62, meter)
                        self.assertEqual(len(t), count)
                        self.assertEqual(sum(b for _, b in t) % meter, 0)
                        self.assertTrue({p - 62 for p, _ in t} <= set(steps))
                        self.assertFalse(M.known_tune([p for p, _ in t]))

    def test_shape_repeats_the_cell(self):
        six = [p for p, _ in M.generate(5, 6)]
        self.assertEqual(six[:3], six[3:])
        twelve = [p for p, _ in M.generate(5, 12)]
        self.assertEqual((twelve[:3], twelve[:3][::-1], twelve[:3]), (twelve[3:6], twelve[6:9], twelve[9:]))

    def test_known_tune_is_found_at_any_pitch_and_inside_a_longer_one(self):
        k = [60]
        for step in M.KNOWN[0]:
            k.append(k[-1] + step)
        self.assertTrue(M.known_tune(k) and M.known_tune([p + 5 for p in k]) and M.known_tune([50] + k + [70]))
        self.assertFalse(M.known_tune(k[:4]))

    def test_every_mood_lies_in_its_mode(self):
        for mode, steps in M.MOODS.values():
            self.assertTrue({s % 12 for s in steps} <= set(M.MODES[mode]))

    def test_clashes(self):
        got = M.clashes([("a", [62, 65, 69]), ("b", [60, 62, 65, 69, 71]), ("c", [71, 69, 62]), ("d", [71, 69, 62])])
        self.assertEqual([(g["short"], g["long"]) for g in got], [("a", "b"), ("c", "d")])

    def test_bad_input(self):
        for text in ("H4 A4 B4", "A4:0 B4 C4", "A4 B4", "A4:x B4 C4"):
            with self.assertRaises(ValueError):
                M.parse_play(text)
        with self.assertRaises(ValueError):
            M.generate(1, 5)


class Sound(unittest.TestCase):
    def test_each_instrument_rings_in_the_notes_of_the_tune(self):
        notes = M.parse_play("D4:1 A4:1 F4:2")
        for name in M.INSTRUMENTS:
            x = M.tone(SR, __import__("random").Random(1), 440.0, 0.8, name)
            peaks = A.tonal_peaks(x, SR)
            self.assertIn(9, [p["pc"] for p in peaks], name)
        made = M.build(notes, SR, instrument="ocarina", bpm=240)
        off = A.key_fit(A.tonal_peaks(made["bloom"], SR), {2, 5, 9})
        self.assertEqual(off, [])

    def test_every_effect_builds_to_the_bar_line_and_bleeds_past_it(self):
        for effect in M.EFFECTS:
            made = M.build(M.parse_play("D4:1 A4:1 F4:2"), SR, instrument="harp", effect=effect, bpm=160)
            at = made["spec"]["timing_s"]
            enter = int((at["music_at"] - at["bloom_at"]) * SR)
            b = made["bloom"]
            self.assertGreater(at["bleed"], 0.3, effect)
            self.assertGreater(rms(b[enter:enter + SR // 4]), 0.01, effect)
            self.assertLessEqual(max(abs(v) for v in b), 0.701)
            self.assertLess(max(abs(v) for v in b[-20:]), 0.01, effect)
            if effect in ("sparkle", "dawn", "warp", "rewind"):
                self.assertGreater(rms(b[int(enter * 0.8):enter]), rms(b[:int(enter * 0.2)]), effect)

    def test_one_seed_one_sound(self):
        a, b = (M.build(M.generate(3, 4), SR, 3, "flute", bpm=240) for _ in range(2))
        self.assertEqual((a["bloom"], a["trigger"], a["spec"]), (b["bloom"], b["trigger"], b["spec"]))


class Cli(unittest.TestCase):
    def test_files_contract_and_check(self):
        with tempfile.TemporaryDirectory() as td:
            code, r = cli("melody", "--play", "D4:1 A4:1 F4:2", "--bpm", "240", "--sr", str(SR), "--samples", "--name", "a", "--out", td)
            self.assertEqual(code, 0, r)
            d = json.loads((Path(td) / "a.melody.json").read_text(encoding="utf-8"))
            self.assertEqual((d["format"], d["version"], d["count"], d["trigger_bars"]), ("played-melody", 1, 3, 1))
            self.assertEqual(d["timing_s"]["music_at"], 2.0)
            self.assertEqual([n["beat"] for n in d["notes"]], [0, 1, 2])
            for f in d["files"].values():
                self.assertTrue((Path(td) / f).exists())
                self.assertEqual(sfx.read_side(Path(td) / f)["source"]["licence"], "procedural")
            cli("melody", "--play", "B4 D4:1 A4:1 F4:1", "--bpm", "240", "--sr", str(SR), "--name", "b", "--out", td)
            code, r = cli("melody", "--check", str(Path(td) / "a.melody.json"), str(Path(td) / "b.melody.json"))
            self.assertEqual((code, r["clashes"][0]["short"]), (3, "a"))

    def test_warnings(self):
        with tempfile.TemporaryDirectory() as td:
            k = [62]
            for step in M.KNOWN[3]:
                k.append(k[-1] + step)
            tune = " ".join(M.pitch_name(p) for p in k)
            _, r = cli("melody", "--play", tune, "--bpm", "300", "--sr", str(SR), "--out", td)
            self.assertIn("famous", r["warnings"][0])
            _, r = cli("melody", "--play", "D4 F#4 A4", "--bpm", "300", "--sr", str(SR), "--out", td)
            self.assertIn("F#4", r["warnings"][0])

    def test_refusals(self):
        self.assertEqual(cli("melody", "--notes", "3")[0], 1)
        self.assertEqual(cli("melody", "--notes", "3", "--play", "D4 F4 A4", "--out", "x")[0], 1)


if __name__ == "__main__":
    unittest.main()
