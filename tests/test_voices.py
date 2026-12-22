"""`voices`: a log of play calls against a voice pool.

harvestwright: lost-chocolate-lab http://blog.lostchocolatelab.com/ tier - 2026-12-22
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_sfx import Base, run  # noqa: E402
import sfx_voices as V  # noqa: E402


def sound(sid, length=1.0, **kw):
    return dict({"id": sid, "event": sid, "kind": "one-shot", "variations": 1, "length_s": length, "format": "wav",
                 "route": "synth", "status": "planned", "takes": []}, **kw)


class Voices(Base):
    def go(self, sounds, log, *extra):
        f, g = self.d / "sounds.json", self.d / "calls.csv"
        f.write_text(json.dumps({"schema": 1, "project": "x", "sounds": sounds}), encoding="utf-8")
        g.write_text(log if isinstance(log, str) else "t,id\n" + "".join("%s,%s\n" % c for c in log), encoding="utf-8")
        return run("voices", f, "--log", g, *extra)

    def row(self, res, sid):
        return next(r for r in res["sounds"] if r["id"] == sid)

    def bad(self, sounds, log, word, *extra):
        code, res = self.go(sounds, log, *(extra or ("--pool", 4)))
        self.assertEqual(code, 1, res)
        self.assertIn(word, res["error"])

    def test_low_priority_goes_first_and_a_protected_loss_is_flagged(self):
        s = [sound("warn", priority="high"), sound("step", priority=55), sound("rock", priority=50)]
        code, res = self.go(s, [(0, "step"), (0.1, "rock"), (0.2, "warn")], "--pool", 2)
        self.assertEqual(code, 0)
        self.assertEqual((self.row(res, "rock")["cut"], self.row(res, "step")["full"], self.row(res, "warn")["full"]), (1, 1, 1))
        self.assertAlmostEqual(self.row(res, "rock")["shortest_heard_s"], 0.1)
        self.assertEqual((res["pool_to_lose_nothing"], res["pool_to_keep_protected"], res["flags"]), (3, 1, []))
        code, res = self.go(s, [(0, "warn"), (0.1, "warn")], "--pool", 1)
        self.assertIn("PROTECTED_LOST: warn (priority 80) lost 1 of 2", res["flags"][0])

    def test_a_full_pool_refuses_a_lesser_call(self):
        s = [sound("warn", priority=95), sound("rock", priority=50)]
        _, res = self.go(s, [(0, "warn"), (0.1, "rock")], "--pool", 1)
        self.assertEqual((self.row(res, "rock")["refused"], self.row(res, "warn")["full"]), (1, 1))

    def test_steal_rule_between_equals(self):
        log = [(0, "a"), (0.25, "a")]
        _, old = self.go([sound("a", priority=50)], log, "--pool", 1)
        _, new = self.go([sound("a", priority=50)], log, "--pool", 1, "--steal", "newest")
        self.assertEqual((old["sounds"][0]["cut"], old["sounds"][0]["refused"]), (1, 0))
        self.assertEqual((new["sounds"][0]["cut"], new["sounds"][0]["refused"]), (0, 1))

    def test_own_limit_is_the_smaller_one_and_is_not_a_pool_loss(self):
        s = [sound("rock", priority=90, max_instances=3, playback={"max_voices": 2})]
        _, res = self.go(s, [(0, "rock"), (0.1, "rock"), (0.2, "rock")], "--pool", 8)
        r = res["sounds"][0]
        self.assertEqual((r["lost_to_own_limit"], r["lost_to_pool"], res["peak_voices"], res["flags"]), (1, 0, 2, []))

    def test_back_to_back_calls_do_not_overlap(self):
        # 0.1 + 0.2 is a hair over 0.3 in floating point
        _, res = self.go([sound("a", 0.2)], [(0.1, "a"), (0.3, "a")], "--pool", 1)
        self.assertEqual((res["peak_voices"], res["sounds"][0]["full"]), (1, 2))

    def test_loops_unsorted_logs_and_dur(self):
        s = [sound("wind", 8, kind="loop", priority=45), sound("hit", priority=65)]
        _, res = self.go(s, "t,id,dur\n9,hit,\n0,wind,\n", "--pool", 1)
        self.assertEqual((self.row(res, "wind")["cut"], self.row(res, "hit")["full"]), (1, 1))
        self.assertTrue(any(f.startswith("HELD") and "wind" in f for f in res["flags"]))
        _, res = self.go(s, "t,id,dur\n9,hit,\n0,wind,5\n", "--pool", 1)
        self.assertEqual((self.row(res, "wind")["full"], res["flags"]), (1, []))

    def test_no_priority_is_said(self):
        _, res = self.go([sound("a")], [(0, "a")], "--pool", 1)
        self.assertIn("NO_PRIORITY: counted as 50: a", res["flags"])
        self.assertIsNone(res["pool_to_keep_protected"])  # nothing in the log is protected, so no size is claimed
        self.assertEqual(self.go([sound("a", priority=0)], [(0, "a")], "--pool", 1)[1]["flags"], [])

    def test_a_log_in_milliseconds_is_questioned(self):
        _, res = self.go([sound("a", priority=50)], [(0, "a"), (90500, "a")], "--pool", 1)
        self.assertIn("LONG_LOG", res["flags"][0])

    def test_the_two_pool_sizes_are_exact(self):
        rng = random.Random(5)
        for trial in range(12):
            s = [sound("s%d" % i, rng.uniform(0.05, 2), priority=rng.choice([20, 50, 80, 95]), max_instances=rng.choice([None, 1, 3])) for i in range(6)]
            log = sorted((round(rng.uniform(0, 5), 3), rng.choice(s)["id"], None) for _ in range(60))
            for steal in ("oldest", "newest"):
                first = V.report(s, log, 1, steal)
                for size, keep in ((first["pool_to_lose_nothing"], 0), (first["pool_to_keep_protected"] or 0, 80)):
                    lost = [sum(r["lost_to_pool"] for r in V.report(s, log, n, steal)["sounds"] if r["priority"] >= keep) for n in (max(size, 1), max(size - 1, 1))]
                    self.assertEqual(lost[0], 0)
                    if size > 1:
                        self.assertGreater(lost[1], 0)

    def test_bad_input_is_refused_by_name(self):
        a, ok = [sound("a")], [(0, "a")]
        for log, word in (("", "empty file"), ("t,id\n", "no play calls"), ("time,id\n0,a\n", "columns"), ("t,id,duration\n0,a,1\n", "columns"),
                          ("t,id\n-1,a\n", "0 or more"), ("t,id\nnan,a\n", "number"), ("t,id\nx,a\n", "number"), ("t,id\n0,\n", "no id"),
                          ("t,id\n0,A\n", "not in the list: A"), ("t,id,dur\n0,a,0\n", "above 0"), ("t,id,dur\n0,a,inf\n", "number"), ("t,id\n0,a,3\n", "more cells")):
            self.bad(a, log, word)
        self.bad(a + a, ok, "duplicate")
        for kw, word in (({"priority": "urgent"}, "priority"), ({"priority": 101}, "priority"), ({"priority": -1}, "priority"), ({"priority": "nan"}, "priority"),
                         ({"priority": True}, "priority"), ({"max_instances": 0}, "max_instances"), ({"max_instances": 1.5}, "max_instances"),
                         ({"length_s": 0}, "length_s"), ({"length_s": None}, "length_s")):
            self.bad([dict(sound("a"), **kw)], ok, word)
        self.bad(a, ok, "--pool", "--pool", 0)
        self.bad(a, ok, "--protect", "--pool", 1, "--protect", "nan")
        self.bad(a, ok, "--protect", "--pool", 1, "--protect", 101)
        self.bad([sound("a", playback="x")], ok, "playback")
        (self.d / "calls.csv").write_bytes("t,id\n0,a\n".encode("utf-16"))
        self.assertIn("UTF-8", run("voices", self.d / "sounds.json", "--log", self.d / "calls.csv", "--pool", 1)[1]["error"])
        code, res = run("voices", self.d / "sounds.json", "--log", self.d / "none.csv", "--pool", 1)
        self.assertEqual((code, "no log" in res["error"]), (1, True))
