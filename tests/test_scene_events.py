# harvestwright: hn-padluv-poisson https://news.ycombinator.com/item?id=50870160 tier - 2026-12-21
"""scene events: Poisson arrivals per category."""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "sfxwright" / "scripts"))
import sfx  # noqa: E402
import sfx_audio as A  # noqa: E402


def draw(seed=0, dur=600.0, **kw):
    e = dict({"name": "horn", "files": ["a.wav", "b.wav", "c.wav"], "rate_per_min": 6}, **kw)
    return sfx.scene_events({"duration": dur, "seed": seed, "events": [e]})


class SceneEvents(unittest.TestCase):
    def test_counts_and_gaps_are_poisson(self):
        counts, gaps = [], []
        for s in range(200):
            _, m = draw(s)
            t = m[0]["times_s"]
            counts.append(len(t))
            gaps += [b - a for a, b in zip(t, t[1:])]
        mean = sum(counts) / 200
        var = sum((c - mean) ** 2 for c in counts) / 199
        self.assertAlmostEqual(mean, 60, delta=2.5)
        self.assertTrue(0.7 < var / mean < 1.35, var / mean)
        self.assertAlmostEqual(sum(g > 10 for g in gaps) / len(gaps), math.exp(-1), delta=0.03)

    def test_no_file_twice_in_a_row_and_ranges(self):
        src, _ = draw(4, az=[-10, 10], dist=[5, 9], gain_db=-3)
        f = [s["file"] for s in src]
        self.assertTrue(all(a != b for a, b in zip(f, f[1:])))
        for s in src:
            _, az, el, d = s["keys"][0]
            self.assertTrue(-10 <= az <= 10 and el == 0 and 5 <= d <= 9 and s["gain_db"] == -3)

    def test_seeded_and_categories_independent(self):
        self.assertEqual(draw(1), draw(1))
        self.assertNotEqual(draw(1), draw(2))
        one = {"name": "x", "files": ["a.wav"], "rate_per_min": 4}
        two = dict(one, name="y")
        a = sfx.scene_events({"duration": 300, "events": [one]})[1][0]
        b = sfx.scene_events({"duration": 300, "events": [two, one]})[1][1]
        self.assertEqual(a, b)

    def test_min_gap_active_and_zero(self):
        _, m = draw(5, min_gap_s=8, active=[100, 400])
        t = m[0]["times_s"]
        self.assertTrue(t and all(b - a >= 8 for a, b in zip(t, t[1:])) and t[0] >= 100 and t[-1] < 400)
        self.assertEqual(draw(rate_per_min=0)[1][0]["count"], 0)

    def test_negative_start_is_the_scene_start(self):
        t = draw(3, active=[-60, 60])[1][0]["times_s"]
        self.assertEqual(t, draw(3, active=[0, 60])[1][0]["times_s"])
        self.assertTrue(t and min(t) > 0)

    def test_gap_reports_the_rate_it_leaves(self):
        m = draw(1, min_gap_s=10, dur=30000.0, rate_per_min=6)[1][0]
        self.assertEqual(m["rate_with_gap"], 3.0)
        self.assertAlmostEqual(m["count"] / 500, 3.0, delta=0.2)
        self.assertNotIn("rate_with_gap", draw(1)[1][0])

    def test_bad_plans(self):
        nan = float("nan")
        for kw in ({"files": []}, {"files": "a.wav"}, {"rate_per_min": -1}, {"rate_per_min": nan}, {"rate_per_min": None},
                   {"dist": [0, 5]}, {"az": [9, 1]}, {"min_gap_s": -1}, {"active": "x"}, {"rate_per_min": 1e9},
                   {"min_gap": 5}, {"min_gap_s": []}, {"rate_per_min": 10 ** 400}, {"gain_db": 1e5}, {"send_db": "x"}):
            with self.assertRaises(sfx.Fail, msg=str(kw)):
                draw(**kw)
        with self.assertRaises(sfx.Fail):
            sfx.scene_events({"duration": 9, "events": [{"files": ["a"], "rate_per_min": 1, "name": "q"}] * 2})

    def test_doppler_keeps_a_short_far_clip_and_all_files_must_exist(self):
        with tempfile.TemporaryDirectory() as d:
            sr = 8000
            A.write_wav(str(Path(d, "a.wav")), A.Audio(sr, [[0.5 * math.sin(2 * math.pi * 400 * i / sr) for i in range(sr // 10)]]))
            plan = Path(d, "p.json")

            def render(**kw):
                e = dict({"name": "t", "files": ["a.wav"], "rate_per_min": 30, "dist": 40, "az": 0}, **kw)
                plan.write_text(json.dumps({"duration": 8, "seed": 2, "doppler": kw.get("rate_per_min") is None, "events": [e]}), encoding="utf-8")
                return sfx.cmd_scene(sfx.build_parser().parse_args(["scene", "--plan", str(plan), "--out", str(Path(d, "o.wav")), "--sr", str(sr)]))
            rep = render()
            x = A.read_audio(str(Path(d, "o.wav"))).channels[0]
            for t in rep["events"][0]["times_s"][:3]:
                if t < 7.7:  # 40 m is 117 ms late, and the clip still lasts 100 ms
                    self.assertGreater(max(map(abs, x[int((t + 0.13) * sr):int((t + 0.2) * sr)])), 0.003)
            self.assertNotIn("blocks", rep["sources"][0])
            with self.assertRaises(sfx.Fail):
                render(files=["a.wav", "nope.wav"], rate_per_min=0.001)

    def test_render(self):
        with tempfile.TemporaryDirectory() as d:
            sr = 8000
            for n, f in (("a", 400), ("b", 900)):
                A.write_wav(str(Path(d, n + ".wav")), A.Audio(sr, [[0.5 * math.sin(2 * math.pi * f * i / sr) for i in range(sr // 10)]]))
            plan = Path(d, "p.json")
            plan.write_text(json.dumps({"duration": 6, "seed": 2, "events": [
                {"name": "t", "files": ["a.wav", "b.wav"], "rate_per_min": 60, "dist": [1, 2]}]}), encoding="utf-8")
            a = sfx.build_parser().parse_args(["scene", "--plan", str(plan), "--out", str(Path(d, "o.wav")), "--sr", str(sr)]) \
                if hasattr(sfx, "build_parser") else None
            if a is None:
                self.skipTest("no parser factory")
            rep = sfx.cmd_scene(a)
            x = A.read_audio(str(Path(d, "o.wav"))).channels[0]
            self.assertEqual(rep["events"][0]["count"], len(rep["sources"]))
            for t in rep["events"][0]["times_s"]:
                seg = x[int((t + 0.02) * sr):int((t + 0.06) * sr)]
                self.assertGreater(max(map(abs, seg), default=0), 0.01)


if __name__ == "__main__":
    unittest.main()
