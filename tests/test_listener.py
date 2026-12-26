"""scene with a listener track: places in the world heard from a moving, turning camera.

harvestwright: sqv-listener-track https://github.com/Zambrini/squirrel-view-opus-5-6 tier A 2026-12-25"""
import json
import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
from test_sfx import Base, run, A  # noqa: E402
import sfx_listener as LI  # noqa: E402

SR = 8000


def row(x=0.0, y=0.0, yaw=90.0):
    """Z up, looking along yaw degrees: 90 looks along +y, so +x is on the right."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [x, y, 0.0, s, -c, 0.0, c, s, 0.0]


class Listener(Base):
    def setUp(self):
        super().setUp()
        A.write_wav(self.d / "tone.wav", A.Audio(SR, [[0.4 * math.sin(2 * math.pi * 500 * i / SR) for i in range(4 * SR)]]))

    def scene(self, listener, sources, name="out", code=0, **plan):
        p = self.d / "a plan.json"
        plan = dict({"duration": 2, "listener": listener, "sources": sources}, **plan)
        p.write_text(json.dumps({k: v for k, v in plan.items() if v != "drop"}), encoding="utf-8")
        got, r = run("scene", "--plan", p, "--out", self.d / (name + ".wav"), "--sr", SR)
        self.assertEqual(got, code, r)
        return r

    def bad(self, words, listener, sources=None, **plan):
        r = self.scene(listener, [{"file": "tone.wav", "pos": [1, 5, 0]}] if sources is None else sources, "bad", 1, **plan)
        self.assertIsInstance(r, dict, r)
        self.assertIn(words, r["error"])
        self.assertNotIn("\n", r["error"])
        self.assertFalse((self.d / "bad.wav").exists())

    def pitch(self, name, t0, t1):
        x = A.read_audio(self.d / (name + ".wav")).mono()
        z = [i - 1 + x[i - 1] / (x[i - 1] - x[i]) for i in range(int(t0 * SR), int(t1 * SR)) if x[i - 1] < 0 <= x[i]]
        return [SR / (b - a) for a, b in zip(z, z[1:])]

    def test_sides_and_level(self):
        t = {"fps": 10, "frames": [row()] * 20}
        for pos, az in (([5, 0, 0], -90), ([-5, 0, 0], 90), ([0, 5, 0], 0), ([3, 4, 0], -36.9)):
            b = self.scene(t, [{"file": "tone.wav", "pos": pos}])["sources"][0]["blocks"][1]
            self.assertAlmostEqual(b["az"], az, delta=0.1)
            self.assertEqual(b["dist_m"], 5.0)
            self.assertEqual(b["lr_db"] > 1, az > 0)
            self.assertEqual(b["lr_db"] < -1, az < 0)

    def test_same_sound_as_keys(self):
        frames = [row(0.1 * i, 0, 90 + i) for i in range(41)]
        a = self.scene({"fps": 20, "frames": frames}, [{"file": "tone.wav", "pos": [1, 6, 0]}], "a")
        keys = []
        for i, r in enumerate(frames):
            x, y = 1 - r[0], 6.0
            keys.append([i / 20, math.degrees(math.atan2(-(x * r[3] + y * r[4]), x * r[6] + y * r[7])), 0, math.hypot(x, y)])
        self.scene("drop", [{"file": "tone.wav", "keys": keys}], "b")
        x, y = (A.read_audio(self.d / n).channels for n in ("a.wav", "b.wav"))
        self.assertLess(max(abs(p - q) for c, d in zip(x, y) for p, q in zip(c, d)), 1e-3)
        self.assertEqual(a["listener"]["cuts"], [])
        self.assertEqual(a["listener"]["top_speed_mps"], 2.0)

    def test_turning_through_the_back_does_not_sweep_the_front(self):
        # +-180 degrees: the source stays close to straight behind while the head turns 20 degrees across it
        r = self.scene({"fps": 20, "frames": [row(0, 0, 260 + i * 0.5) for i in range(40)]}, [{"file": "tone.wav", "pos": [0, 5, 0]}])
        az = [b["az"] for b in r["sources"][0]["blocks"]]
        self.assertTrue(min(map(abs, az)) > 165 and max(az) > 0 > min(az), az)
        L, R = A.read_audio(self.d / "out.wav").channels
        for i in range(SR // 10, 19 * SR // 10, SR // 20):
            el, er = (sum(v * v for v in c[i:i + 160]) for c in (L, R))
            self.assertLess(abs(math.degrees(math.atan2(math.sqrt(er), math.sqrt(el))) - 45), 10)

    def cut_frames(self, jump=20.0):
        return [row(0.05 * i + (jump if i >= 24 else 0)) for i in range(48)]

    def test_cut_is_found_and_neither_sweeps_nor_chirps(self):
        src = [{"file": "tone.wav", "pos": [10, 8, 0]}]
        r = self.scene({"fps": 24, "frames": self.cut_frames()}, src, "cut", doppler=True)
        self.assertEqual([(c["row"], c["t"], c["moved_m"]) for c in r["listener"]["cuts"]], [(24, 1.0, 20.05)])
        self.scene({"fps": 24, "frames": self.cut_frames(), "cuts": []}, src, "raw", doppler=True)
        off = {n: max(abs(f - 500) for f in self.pitch(n, 0.9, 1.1)) for n in ("cut", "raw")}
        self.assertGreater(off["raw"], 100)
        self.assertLess(off["cut"], 40)
        mids = {}
        for n in off:  # 4 ms windows in which the sound is on neither shot's side
            L, R = A.read_audio(self.d / (n + ".wav")).channels
            mid = 0
            for i in range(int(0.9 * SR), int(1.1 * SR), 32):
                el, er = (sum(v * v for v in c[i:i + 32]) for c in (L, R))
                mid += 35 < math.degrees(math.atan2(math.sqrt(er), math.sqrt(el))) < 55
            mids[n] = mid
        self.assertLess(mids["cut"], mids["raw"])

    def test_fast_moves_are_no_cuts(self):
        ride = LI.Track(24, [row(1.4 * i) for i in range(40)])
        whip = LI.Track(24, [row(0, 0, a) for a in (0, 0, 2, 12, 35, 70, 105, 128, 138, 140, 140)])
        start = LI.Track(24, [row(1.4 * max(0, i - 10)) for i in range(20)])
        slow = LI.Track(2, [row(0, 0, a) for a in (0, 0, 60, 60)])
        self.assertEqual([t.cuts for t in (ride, whip, start, slow)], [[]] * 4)
        self.assertEqual(LI.Track(24, [row(1.4 * i + (9 if i >= 20 else 0)) for i in range(40)]).cuts, [20])  # a cut inside a ride
        self.assertEqual(LI.Track(24, [row(0, 0, 100 * (i >= 5)) for i in range(9)]).cuts, [5])

    def test_shot_runs_on_up_to_the_cut(self):
        t = LI.Track(10, [row(x) for x in (0, 1, 2, 50, 51)])
        self.assertEqual(t.cuts, [3])
        self.assertEqual(LI.Track(10, [row(x) for x in (0, 50, 51, 52)]).cuts, [1])
        for s, x in ((0.05, 0.5), (0.2, 2), (0.29, 2.9), (0.3, 50), (0.45, 51.5), (9, 52), (-1, 0)):
            self.assertAlmostEqual(t.at(s)[0][0], x, places=6)
        self.assertEqual(LI.Track(10, [row(3)]).at(0.7)[0][0], 3)

    def test_source_at_the_listener(self):
        r = self.scene({"fps": 10, "frames": [row(0.05 * i) for i in range(20)]}, [{"file": "tone.wav", "pos": [0.5, 0, 0]}])
        self.assertTrue(all(math.isfinite(b["lr_db"]) for b in r["mix"]))
        side, d, g = LI.Track(10, [row()]).hear([0, 0, 0], 0)
        self.assertEqual((side, d, g), (0.0, 0.0, 1.0))
        self.assertLess(abs(LI.Track(10, [row()]).hear([0.001, 0, 0], 0)[0]), 0.02)  # a hair to the right is not hard right

    def test_track_shorter_than_the_scene_is_said(self):
        r = self.scene({"fps": 10, "frames": [row(i * 0.1) for i in range(10)]}, [{"file": "tone.wav", "pos": [2, 5, 0]}])
        self.assertIn("ends at 1 s", r["warnings"][0])
        r = self.scene({"fps": 10, "frames": [row()] * 20}, [{"file": "tone.wav", "pos": [2, 5, 0]}])
        self.assertEqual(r["warnings"], [])

    def test_centimetres(self):
        frames = [row(100 * i) for i in range(20)]
        r = self.scene({"fps": 10, "frames": frames, "metres_per_unit": 0.01}, [{"file": "tone.wav", "pos": [0, 500, 0]}])
        self.assertEqual(r["sources"][0]["blocks"][0]["dist_m"], 5.0)
        self.assertEqual(r["listener"]["top_speed_mps"], 10.0)
        r = self.scene({"fps": 10, "frames": [row(0)] * 20}, [{"file": "tone.wav", "pos": [0, 900, 0]}])
        self.assertIn("metres_per_unit", r["warnings"][0])

    def test_behind(self):
        lv = {}
        for y in (5, -5):
            for db in (0, 4):
                r = self.scene({"fps": 10, "frames": [row()] * 20, "behind_db": db}, [{"file": "tone.wav", "pos": [0, y, 0]}])
                lv[y, db] = r["mix"][1]["level_db"]
        self.assertAlmostEqual(lv[5, 0], lv[-5, 0], delta=0.02)
        self.assertAlmostEqual(lv[5, 4], lv[5, 0], delta=0.02)
        self.assertAlmostEqual(lv[-5, 4], lv[-5, 0] - 4, delta=0.05)

    def test_moving_source_and_head_locked_source(self):
        r = self.scene({"fps": 10, "frames": [row(0, 0, 90 + 4 * i) for i in range(20)]},
                       [{"file": "tone.wav", "path": [[0, -5, 5, 0], [2, 5, 5, 0]]}, {"file": "tone.wav", "keys": [[0, 90, 0, 1]]}])
        self.assertAlmostEqual(r["sources"][0]["blocks"][0]["az"], 45, delta=0.1)
        self.assertEqual(len({b["lr_db"] for b in r["sources"][1]["blocks"]}), 1)
        self.assertNotIn("az", r["sources"][1]["blocks"][0])

    def test_doppler_plays_a_far_clip_to_its_end(self):
        A.write_wav(self.d / "tick.wav", A.Audio(SR, [[0.4 * math.sin(2 * math.pi * 500 * i / SR) for i in range(SR // 10)]]))
        self.scene({"fps": 10, "frames": [row()] * 20}, [{"file": "tick.wav", "pos": [0, 343, 0]}], doppler=True)
        x = A.read_audio(self.d / "out.wav").mono()
        on = [i / SR for i, v in enumerate(x) if abs(v) > 2e-4]
        self.assertAlmostEqual(on[0], 1.0, delta=0.01)
        self.assertAlmostEqual(on[-1], 1.1, delta=0.01)

    def test_events_at_a_place(self):
        ev = {"name": "bird", "files": ["tone.wav"], "rate_per_min": 60, "pos": [4, 3, 0]}
        r = self.scene({"fps": 10, "frames": [row()] * 20}, "drop", events=[ev], seed=4)
        self.assertGreater(r["events"][0]["count"], 0)
        self.assertLess(min(b["lr_db"] for b in r["mix"] if b["lr_db"] is not None), -3)
        self.bad("not both", {"fps": 10, "frames": [row()]}, "drop", events=[dict(ev, az=3)])
        self.bad("pos", {"fps": 10, "frames": [row()]}, "drop", events=[dict(ev, pos=[1, 2])])
        self.bad("needs a listener", "drop", "drop", events=[ev])

    def test_files(self):
        (self.d / "sub dir").mkdir()
        head = "frame," + ",".join(LI.COLS)
        rows = ["%d,%s" % (i + 1, ",".join(map(str, row(0.1 * i)))) for i in range(20)]
        (self.d / "sub dir" / "my cam.csv").write_text("\ufeff" + "\n".join([head] + rows) + "\n\n", encoding="utf-8")
        (self.d / "cam.json").write_text(json.dumps({"fps": 10, "frames": [row(0.1 * i) for i in range(20)]}), encoding="utf-8")
        src = [{"file": "tone.wav", "pos": [1, 5, 0]}]
        a = self.scene({"file": "sub dir/my cam.csv", "fps": 10}, src, "a")
        b = self.scene("cam.json", src, "b")
        self.assertEqual(a["mix"], b["mix"])
        self.bad("fps", "sub dir/my cam.csv")
        self.bad("different values for fps", {"file": "cam.json", "fps": 24})
        self.bad("cannot read", "nope.json")
        self.bad("cannot read", ".")
        for name, text, words in (("dup.csv", head + ",px\n", "each once"), ("no.csv", "", "header"), ("only.csv", head, "no frames"),
                                  ("gap.csv", "\n".join([head, rows[0], rows[2]]), "frame 3 after 1"), ("word.csv", head + "\n1,a", "row 2"),
                                  ("short.csv", head + "\n1,2", "2 values for 10"), ("twice.json", '{"fps": 10, "fps": 24, "frames": []}', "twice"),
                                  ("nan.csv", "\n".join([head, rows[0].replace("0.0", "nan", 1)]), "frame 0"), ("list.json", "[1]", "object"),
                                  ("deep.json", '{"file": "cam.json"}', "another file")):
            (self.d / name).write_text(text, encoding="utf-8")
            self.bad(words, {"file": name, "fps": 10} if name.endswith("csv") else name)

    def test_a_polywright_camera_file_is_a_track(self):
        # at (1, 2, 3), looking along +y with its right hand to +x, then turned left by 90 degrees; Blender's columns: right, up, back, place
        ahead = [1, 0, 0, 1, 0, 0, -1, 2, 0, 1, 0, 3, 0, 0, 0, 1]
        left = [0, 0, 1, 1, 1, 0, 0, 2, 0, 1, 0, 3, 0, 0, 0, 1]
        base = {"fps": 10, "size": [1920, 1080], "sensor_mm": 36.0}
        shapes = {"camplan": dict(base, frames=[{"frame": i + 1, "t": i / 10, "lens_mm": 35, "matrix_world": m} for i, m in enumerate([ahead] * 10 + [left] * 11)]),
                  "crowd": dict(base, lens_mm=35, matrix_world_rows=[ahead] * 10 + [left] * 11), "still": dict(base, lens_mm=35, matrix_world_rows=ahead)}
        for name, doc in shapes.items():
            (self.d / "camera.json").write_text(json.dumps(doc), encoding="utf-8")
            b = self.scene("camera.json", [{"file": "tone.wav", "pos": [6, 2, 3]}], name)["sources"][0]["blocks"]      # 5 m to the right
            self.assertAlmostEqual(b[0]["az"], -90, delta=0.1)
            self.assertAlmostEqual(b[0]["dist_m"], 5, places=2)
            t = LI.load("camera.json", self.d)
            self.assertAlmostEqual(t.hear([6, 2, 3], 1.5)[0], 1 if name == "still" else 0, places=5)       # turned left: now straight behind
            self.assertEqual(t.cuts, [] if name == "still" else [10])
        for doc, words in ((dict(base, matrix_world_rows=[ahead[:9]]), "16 numbers"), (dict(base, matrix_world_rows=[]), "no frames"),
                           (dict(base, matrix_world_rows="x"), "16 numbers"), (dict(base, matrix_world_rows=[ahead], frames=[]), "both"),
                           (dict(base, frames=[{"matrix_world": ahead}, {}]), "frame 1"), (dict(base, frames=[]), "no frames"),
                           (dict(base, matrix_world_rows=[[ahead[4 * c + r] for r in range(4) for c in range(4)]]), "row by row"),
                           (dict(base, frames=[{"frame": k, "matrix_world": ahead} for k in (1, 5, 9)]), "in order"), (dict(base, matrix_world_rows=[ahead], lens=3), "unknown lens"),
                           (dict(base, matrix_world_rows=[[float("nan")] * 16]), "16 numbers")):
            (self.d / "camera.json").write_text(json.dumps(doc), encoding="utf-8")
            self.bad(words, "camera.json")

    def test_bad_listeners(self):
        ok = [row()] * 4
        nan, inf = float("nan"), float("inf")
        for spec, words in (({}, "fps"), (3, "listener"), ([], "listener"), ({"fps": 10}, "no frames"), ({"fps": 10, "frames": []}, "no frames"),
                            ({"fps": 0, "frames": ok}, "fps"), ({"fps": -5, "frames": ok}, "fps"), ({"fps": nan, "frames": ok}, "fps"),
                            ({"fps": None, "frames": ok}, "fps"), ({"fps": "24", "frames": ok}, "fps"), ({"fps": True, "frames": ok}, "fps"),
                            ({"fps": 10, "frames": [row(nan)]}, "frame 0"), ({"fps": 10, "frames": ok + [row(inf)]}, "frame 4"),
                            ({"fps": 10, "frames": [None]}, "frame 0"), ({"fps": 10, "frames": [row()[:8]]}, "9 numbers"),
                            ({"fps": 10, "frames": [[0] * 9]}, "zero"), ({"fps": 10, "frames": [[0, 0, 0, 1, 0, 0, 1, 0, 0]]}, "right angle"),
                            ({"fps": 10, "frames": ok, "cuts": [0]}, "cuts"), ({"fps": 10, "frames": ok, "cuts": [2, 2]}, "cuts"),
                            ({"fps": 10, "frames": ok, "cuts": [4]}, "cuts"), ({"fps": 10, "frames": ok, "cuts": "2"}, "cuts"),
                            ({"fps": 10, "frames": ok, "metres_per_unit": 0}, "metres_per_unit"), ({"fps": 10, "frames": ok, "behind_db": -3}, "behind_db"),
                            ({"fps": 10, "frames": ok, "behind_db": None}, "behind_db"), ({"fps": 10, "frames": ok, "metre_per_unit": 1}, "unknown")):
            self.bad(words, spec)

    def test_bad_sources(self):
        t = {"fps": 10, "frames": [row()] * 20}
        for s, words in (({}, "one of pos"), ({"position": [1, 2, 3]}, "one of pos"), ({"pos": [1, 2, 3], "keys": [[0, 0, 0, 1]]}, "one of pos"),
                         ({"pos": [1, 2]}, "pos is"), ({"pos": [1, 2, float("nan")]}, "pos is"), ({"pos": "x"}, "pos is"), ({"path": []}, "pos is"),
                         ({"path": [[0, 1, 2, 3], [0, 4, 5, 6]]}, "must rise"), ({"pos": [1, 2, 3], "gain": 3}, "unknown gain"),
                         ({"pos": [1, 2, 3], "gain_db": None}, "gain_db"), ({"pos": [1, 2, 3], "active": [None, 1]}, "active"),
                         ({"keys": [[0, None, 0, 1]]}, "each key")):
            self.bad(words, t, [dict({"file": "tone.wav"}, **s)])
        self.bad("needs a listener", "drop", [{"file": "tone.wav", "pos": [1, 2, 3]}])
        self.bad("each key", "drop", [{"file": "tone.wav", "keys": [[0, float("nan"), 0, 1]]}])
        self.bad("rt60", t, rt60=-1)
        self.bad("duration", t, duration=float("nan"))

    def test_writes_over_nothing_it_did_not_make(self):
        t = {"fps": 10, "frames": [row()] * 20}
        src = [{"file": "tone.wav", "pos": [1, 5, 0]}]
        self.scene(t, src)
        self.scene(t, src)  # its own output may be made again
        plan = self.d / "a plan.json"
        (self.d / "mine.wav").write_bytes(b"mine")
        (self.d / "notes.json").write_text("{}", encoding="utf-8")
        for args in (["--out", self.d / "tone.wav"], ["--out", plan], ["--out", self.d / "mine.wav"],
                     ["--out", self.d / "o.wav", "--report", plan], ["--out", self.d / "o.wav", "--report", self.d / "notes.json"],
                     ["--out", self.d / "o.wav", "--report", self.d / "o.wav"], ["--out", self.d / "o.wav", "--report", self.d / "o.wav.sfx.json"]):
            before = {p: p.read_bytes() for p in self.d.iterdir()}
            code, r = run("scene", "--plan", plan, "--sr", SR, *args)
            self.assertEqual(code, 1, args)
            self.assertIn("choose another name", r["error"])
            self.assertEqual(before, {p: p.read_bytes() for p in self.d.iterdir()}, args)
        with open(self.d / "out.wav", "ab") as f:  # changed by hand since
            f.write(b"\0\0")
        self.assertEqual(run("scene", "--plan", plan, "--out", self.d / "out.wav", "--sr", SR)[0], 1)
        for args in (["--sr", 0], ["--sr", SR, "--width", "nan"]):
            self.assertEqual(run("scene", "--plan", plan, "--out", self.d / "n.wav", *args)[0], 1)


class OldPlans(Base):
    """Plans without a listener, as 0.34.0 took them: each odd value renders the same samples as the plain plan beside it."""

    def setUp(self):
        super().setUp()
        A.write_wav(self.d / "tone.wav", A.Audio(SR, [[0.4 * math.sin(2 * math.pi * 500 * i / SR) for i in range(4 * SR)]]))

    def sound(self, source=None, sr=SR, **plan):
        plan = dict({"duration": 0.5, "sources": [dict({"file": "tone.wav", "keys": [[0, 40, 0, 2]]}, **(source or {}))]}, **plan)
        (self.d / "p.json").write_text(json.dumps(plan), encoding="utf-8")
        for f in self.d.glob("o.wav*"):
            f.unlink()
        code, r = run("scene", "--plan", self.d / "p.json", "--out", self.d / "o.wav", "--sr", sr)
        self.assertEqual(code, 0, (plan, r))
        return A.read_audio(self.d / "o.wav").channels

    def refused(self, words, source=None, **plan):
        plan = dict({"duration": 0.5, "sources": [dict({"file": "tone.wav"}, **(source or {}))]}, **plan)
        (self.d / "p.json").write_text(json.dumps(plan), encoding="utf-8")
        code, r = run("scene", "--plan", self.d / "p.json", "--out", self.d / "no.wav", "--sr", SR)
        self.assertEqual(code, 1, plan)
        self.assertIsInstance(r, dict, r)
        self.assertIn(words, r["error"])
        self.assertNotIn("\n", r["error"])
        self.assertFalse((self.d / "no.wav").exists())

    def test_rt60_zero_and_null_are_dry(self):
        dry, wet = self.sound(), self.sound(room="reverberant")
        self.assertGreater(len(wet[0]), len(dry[0]))
        for room in ("outdoor", "reverberant"):
            for rt60 in (0, 0.0, None, False):
                self.assertEqual(self.sound(room=room, rt60=rt60), dry, (room, rt60))
        self.assertEqual(self.sound(room="reverberant", rt60=1), wet)
        self.assertEqual(len(self.sound(rt60=31, sr=1000)[0]), 31500)
        self.refused("rt60", rt60=-1)
        self.refused("rt60", rt60="1")

    def test_optional_source_fields(self):
        plain = self.sound()
        for key, values in (("active", (0, None, [], [0, 0.5, 9])), ("send_db", (None, 0)), ("gain_db", (0,)), ("loop", (0, None, False)),
                            ("doppler", (0, None, False)), ("keys", ([["0", "40", 0, "2"]],))):
            for v in values:
                self.assertEqual(self.sound({key: v}), plain, (key, v))
        for v in (0, None, []):
            self.assertEqual(self.sound({"keys": v}), self.sound({"keys": [[0, 0, 0, 1]]}), v)
        self.assertEqual(max(map(abs, self.sound({"gain_db": -400})[0])), 0)  # a mute
        self.assertEqual(self.sound({"send_db": None}, room="dry"), self.sound({"send_db": -12}, room="dry"))
        self.refused("gain_db", {"gain_db": None})

    def test_switches(self):
        for key in ("doppler", "loop"):
            self.assertEqual(self.sound({key: 1}), self.sound({key: True}))
            for v in ("no", "false", "yes", "", 2, [], {}):
                self.refused("source 0: %s must be true or false" % key, {key: v})
        self.assertEqual(self.sound(doppler=1), self.sound({"doppler": True}))
        self.assertEqual(self.sound({"doppler": None}, doppler=True), self.sound())  # null switches one source off
        self.refused("doppler must be true or false", doppler="no")

    def test_one_line_for_a_wrong_room_or_no_samples(self):
        for room in ([1], {"dry": 1}, 0, None):
            self.refused("room must be one of", room=room)
        self.refused("shorter than one sample", duration=1e-6)
        self.refused("shorter than one sample", duration=1e-6, room="dry")

    def test_every_named_file_is_an_input(self):
        """A file made by `scene` that the plan names is no output, drawn or not, and neither is a sidecar."""
        self.sound()
        for n in ("rare.wav", "rare.wav.sfx.json"):
            (self.d / n).write_bytes((self.d / n.replace("rare", "o")).read_bytes())
        A.write_wav(self.d / "bare.wav", A.Audio(SR, [[0.1] * 800]))
        plan = {"duration": 1, "events": [{"name": "rare", "files": ["rare.wav", "bare.wav"], "rate_per_min": 0},
                                          {"name": "e", "files": ["tone.wav"], "rate_per_min": 200}]}
        p = self.d / "bare.json"
        p.write_text(json.dumps(plan), encoding="utf-8")
        side = self.d / "q.wav.sfx.json"  # a plan with the name of a sidecar
        side.write_text(json.dumps(plan), encoding="utf-8")
        ok = self.d / "new.wav"
        for plan_file, args in ((p, ["--out", self.d / "rare.wav"]), (p, ["--out", self.d / "bare.wav"]), (p, ["--out", self.d / "bare.wav.sfx.json"]),
                                (p, ["--out", ok, "--report", self.d / "rare.wav"]), (p, ["--out", ok, "--report", self.d / "rare.wav.sfx.json"]),
                                (p, ["--out", ok, "--report", self.d / "bare.wav.sfx.json"]), (p, ["--out", ok, "--report", self.d / "tone.wav.sfx.json"]),
                                (p, ["--out", ok, "--report", self.d / "new.wav.sfx.json"]), (side, ["--out", self.d / "q.wav"])):
            before = {f: f.read_bytes() for f in self.d.iterdir()}
            code, r = run("scene", "--plan", plan_file, "--sr", SR, *args)
            self.assertEqual(code, 1, args)
            self.assertIn("choose another name", r["error"])
            self.assertEqual(before, {f: f.read_bytes() for f in self.d.iterdir()}, args)
        try:
            (self.d / "link.wav").hardlink_to(self.d / "rare.wav")
        except (AttributeError, OSError):  # Python 3.9, or a disk without hard links
            return
        (self.d / "link.wav.sfx.json").write_bytes((self.d / "rare.wav.sfx.json").read_bytes())
        self.assertEqual(run("scene", "--plan", p, "--sr", SR, "--out", self.d / "link.wav")[0], 1)


if __name__ == "__main__":
    unittest.main()
