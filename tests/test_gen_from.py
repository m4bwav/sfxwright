"""`gen --from`: the graph starts from a prepared copy of the source at the noise level asked for.

harvestwright: stable-audio-uses-14 https://artintech.substack.com/p/14-unconventional-uses-of-stable blog - 2026-12-23
"""
import json
import math
import unittest
import unittest.mock

from test_sfx import A, Base, Server, done, run, sfx


class Levels(unittest.TestCase):
    def test_from_the_level_asked_for_down_to_nothing(self):
        for change in (0.05, 0.3, 0.5, 0.85, 0.95):
            for steps in (1, 8, 50):
                v = sfx.noise_levels(change, steps)
                self.assertEqual(len(v), steps + 1)
                self.assertAlmostEqual(v[0], change)  # KSampler's denoise 0.95 with 8 steps starts at 1.0
                self.assertEqual(v[-1], 0)
                self.assertEqual(v, sorted(v, reverse=True))

    def test_at_full_noise_it_is_the_models_own_schedule(self):
        want = [1, 0.9333, 0.8571, 0.7692, 0.6667, 0.5455, 0.4, 0.2222, 0]  # ComfyUI, scheduler simple, 8 steps
        for got, w in zip(sfx.noise_levels(1.0, 8), want):
            self.assertAlmostEqual(got, w, places=4)


class Source(Base):
    def tone(self, seconds=0.5, peak=0.5, sr=48000, channels=1, name="s.wav"):
        c = [peak * math.sin(2 * math.pi * 440 * i / sr) for i in range(int(seconds * sr))]
        A.write_wav(self.d / name, A.Audio(sr, [c] * channels))
        return self.d / name

    def test_stereo_whole_frames_and_at_least_a_second(self):
        for seconds, sr in ((0.2, 44100), (1.0, 44100), (2.0, 48000), (1.3, 22050)):
            au, lift = sfx.prepare_source(self.tone(seconds, sr=sr))
            self.assertEqual((len(au.channels), len(au.channels[0]), au.sr), (2, len(au.channels[1]), sr))
            frames = au.n * 44100 / sr / sfx.SA3_FRAME
            self.assertGreaterEqual(frames, math.floor(frames + 1e-6))
            self.assertLess(frames - math.floor(frames + 1e-6), 0.001)  # the encoder drops less than a few samples
            self.assertGreaterEqual(au.seconds, max(1.0, seconds))
            self.assertAlmostEqual(lift, 0, delta=0.03)

    def test_a_quiet_source_is_raised_and_silence_refused(self):
        au, lift = sfx.prepare_source(self.tone(peak=0.02))
        self.assertAlmostEqual(A.db(max(au.channels[0])), -6, places=1)
        self.assertAlmostEqual(lift, 28, delta=0.1)
        A.write_wav(self.d / "none.wav", A.Audio(44100, [[0.0] * 4410]))
        A.write_wav(self.d / "empty.wav", A.Audio(44100, [[]]))
        for f in ("none.wav", "empty.wav"):
            with self.assertRaisesRegex(sfx.Fail, "silent"):
                sfx.prepare_source(self.d / f)

    def test_only_the_part_that_is_sent_sets_the_level(self):
        wave = [0.02 * math.sin(i / 10) for i in range(44100)]
        for name, start in (("quiet", wave), ("silent", [0.0] * 44100)):
            A.write_wav(self.d / (name + ".wav"), A.Audio(44100, [start + [0.9 * math.sin(i / 10) for i in range(88200)]]))
        au, lift = sfx.prepare_source(self.d / "quiet.wav", 1)
        self.assertAlmostEqual(lift, 28, delta=0.1)
        self.assertAlmostEqual(A.db(max(au.channels[0][:44000])), -6, places=1)
        self.assertEqual(sfx.prepare_source(self.d / "quiet.wav")[1], 0)
        with self.assertRaisesRegex(sfx.Fail, "silent"):
            sfx.prepare_source(self.d / "silent.wav", 1)

    def test_seconds_cuts_pads_and_has_a_limit(self):
        f = self.tone(3.0)
        self.assertAlmostEqual(sfx.prepare_source(f, 1.5)[0].seconds, 1.5, delta=0.1)
        self.assertAlmostEqual(sfx.prepare_source(f, 5)[0].seconds, 5, delta=0.1)
        for bad in (0, -1, 381, float("nan"), float("inf")):
            with self.assertRaisesRegex(sfx.Fail, "380"):
                sfx.prepare_source(f, bad)

    def gen(self, *argv, family="sa3"):
        entry = {**done(), "outputs": {"8": {"audio": [{"filename": "x_1.flac"}, {"filename": "x_2.flac"}]}}}
        self.s = Server(entry=entry, files={"x_1.flac": b"one", "x_2.flac": b"two"})
        self.addCleanup(self.s.close)
        model = "stable_audio_3_medium" if family == "sa3" else "stable_audio_open"
        host = {"host": self.s.url, "busy": 0, "save_advanced": False, "routes": [{"ckpt": model + ".safetensors", "model": model, "family": family, "text_encoder": "t", "licence": "stability-community", "ready": True}]}
        with unittest.mock.patch.object(sfx, "probe_host", lambda h: host):
            return run("gen", *argv, "--host", self.s.url, "--out", self.d / "t", "--takes", 2)

    def test_variations_of_a_take_use_its_prompt_and_keep_its_record(self):
        f = self.tone()
        sfx.write_side(f, {"type": "generated", "licence": "stability-community", "prompt": "TrackType: SFX, a thud. Length: 3 seconds", "ai_generated": True},
                       [{"op": "edit"}])
        code, r = self.gen("--from", f, "--change", 0.4)
        self.assertEqual((code, r["prompt"]), (0, "TrackType: SFX, a thud. Length: 1 seconds"), r)
        g = self.s.graphs[0]
        self.assertEqual([g[n]["class_type"] for n in ("5", "6", "9", "10")], ["RepeatLatentBatch", "SamplerCustom", "LoadAudio", "VAEEncodeAudio"])
        self.assertEqual((g["5"]["inputs"]["amount"], g["6"]["inputs"]["cfg"], g["11"]["inputs"]["sampler_name"]), (2, 1.0, "lcm"))
        self.assertAlmostEqual(float(g["12"]["inputs"]["sigmas"].split(",")[0]), 0.4)
        self.assertTrue(self.s.files[g["9"]["inputs"]["audio"]].startswith(b"RIFF"))
        side = sfx.read_side(r["files"][1])
        self.assertEqual([x["licence"] for x in side["source"]], ["stability-community"] * 2)
        self.assertEqual([p["op"] for p in side["processing"]], ["edit", "gen"])
        self.assertEqual((side["parents"], side["processing"][1]["change"]), (["s.wav"], 0.4))
        self.assertNotIn("note", r)

    def test_an_unknown_licence_is_passed_on_and_said(self):
        code, r = self.gen("a whoosh", "--from", self.tone())
        self.assertEqual(code, 0, r)
        self.assertIn("no known licence", r["note"])
        self.assertEqual(sfx.read_side(r["files"][0])["source"][1]["licence"], "unknown")

    def test_what_is_refused(self):
        f = self.tone()
        for argv, why in ((["x", "--from", f, "--change", 0], "--change goes"), (["x", "--from", f, "--change", 1], "--change goes"), (["x", "--from", f, "--change", "nan"], "--change goes"),
                          (["x", "--change", 0.5], "needs --from"), ([], "say what to make"), (["--from", f], "no prompt on record")):
            code, r = self.gen(*argv)
            self.assertEqual((code, self.s.graphs), (1, []))
            self.assertIn(why, r["error"])
        code, r = self.gen("x", "--from", f, family="sao")
        self.assertIn("Stable Audio 3", r["error"])
        for licence, why in (("sonniss-gdc", "restricts use with AI"), ("cc-by-nd", "forbids derivatives")):
            sfx.write_side(f, {"type": "library", "licence": licence})
            code, r = self.gen("x", "--from", f)
            self.assertEqual(code, 1)
            self.assertIn(why, r["error"])
            self.assertEqual(self.gen("x", "--from", f, "--override-licence")[0], 0)

    def test_without_a_host_the_workflow_comes_with_its_source(self):
        wf = self.d / "wf.json"
        _, r = run("gen", "a thud", "--from", self.tone(), "--host", "http://127.0.0.1:9", "--workflow-out", wf)
        self.assertFalse(r["ok"])
        name = json.loads(wf.read_text())["9"]["inputs"]["audio"]
        self.assertEqual(name, "wf.source.wav")
        self.assertEqual(len(A.read_audio(self.d / name).channels), 2)


if __name__ == "__main__":
    unittest.main()
