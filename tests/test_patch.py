# harvestwright: m1ckc3s-procedural-sounds https://github.com/m1ckc3s/procedural-sounds tier A 2026-12-11
"""sfxwright-patch: render, validate, upgrade, randomize, ear-safety check and the CLI."""
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SK = ROOT / "skills" / "sfxwright"
sys.path.insert(0, str(SK / "scripts"))
import sfx  # noqa: E402
import sfx_audio as A  # noqa: E402
import sfx_patch as P  # noqa: E402

STARTERS = sorted((SK / "patches").glob("*.json"))


def base():
    return {"format": "sfxwright-patch", "version": 1, "name": "t", "sr": 22050,
            "layers": [{"id": "a", "source": {"type": "noise"}, "length_s": 0.1, "env": {"decay_s": 0.08}}]}


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sfx.main(list(argv))
    return code, json.loads(buf.getvalue())


class Patch(unittest.TestCase):
    def test_starters_render_nonsilent_under_minus_1_dbfs(self):
        self.assertGreaterEqual(len(STARTERS), 6)
        for f in STARTERS:
            p = P.load(f)
            self.assertEqual(P.validate(p), [], f.name)
            chans, sr = P.render(p, sr=22050)
            peak = max(abs(v) for c in chans for v in c)
            self.assertGreater(peak, 0.05, f.name)
            self.assertLessEqual(peak, 10 ** (-1 / 20) + 1e-9, f.name)
            self.assertEqual(P.check(p), [], f.name)

    def test_deterministic_by_seed(self):
        p = P.load(SK / "patches" / "whoosh.json")
        a, _ = P.render(p, seed=4, sr=22050)
        b, _ = P.render(p, seed=4, sr=22050)
        c, _ = P.render(p, seed=5, sr=22050)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_validation_errors(self):
        p = base()
        p["layers"][0]["source"] = {"type": "osc", "wave": "kazoo"}
        p["layers"][0]["gain_db"] = 99
        p["mods"] = [{"from": "nope", "to": "a.wobble", "depth": 1}]
        errs = " ".join(P.validate(p))
        for bit in ("wave", "freq_hz", "gain_db", "mods[0].from", "mods[0].to"):
            self.assertIn(bit, errs)
        q = base()
        q["bogus"] = 1
        self.assertTrue(P.validate(q))

    def test_unknown_x_keys_survive(self):
        p = base()
        p["x-editor"] = {"colour": "red"}
        p["layers"][0]["x-note"] = "kept"
        p["ranges"] = {"/layers/0/length_s": [0.05, 0.2]}
        self.assertEqual(P.validate(p), [])
        P.render(p)
        q = P.randomize(p, seed=2, amount=1.0)
        self.assertEqual(q["x-editor"], {"colour": "red"})
        self.assertEqual(q["layers"][0]["x-note"], "kept")

    def test_version_mismatch_is_clear(self):
        p = base()
        p["version"] = 2
        with self.assertRaisesRegex(P.PatchError, "newer than this sfxwright reads"):
            P.render(p)
        p["format"] = "zzfx"
        self.assertIn("format", P.validate(p)[0])

    def test_upgrade_path_runs(self):
        old = base()
        old["version"] = 0
        self.assertTrue(P.validate(old))  # versions start at 1
        saved = dict(P.UPGRADERS)
        try:
            P.VERSION = 2
            P.UPGRADERS[1] = lambda p: dict(p, version=2, upgraded=True)
            self.assertTrue(P.upgrade(base())["upgraded"])
        finally:
            P.VERSION = 1
            P.UPGRADERS.clear()
            P.UPGRADERS.update(saved)

    def test_randomize_stays_in_range(self):
        p = P.load(SK / "patches" / "coin.json")
        for seed in range(8):
            q = P.randomize(p, seed=seed, amount=1.0)
            for ptr, (lo, hi) in p["ranges"].items():
                self.assertTrue(lo <= P._get(q, ptr) <= hi)
        self.assertEqual(P.randomize(p, seed=3, amount=0.0)["layers"], p["layers"])
        self.assertNotEqual(P.randomize(p, seed=3, amount=0.8)["layers"], p["layers"])

    def test_safety_flags(self):
        p = base()
        p["layers"] = [{"id": "beam", "source": {"type": "osc", "wave": "square", "freq_hz": 4000}, "length_s": 3.0, "env": {"sustain": 0.8}}]
        p["fx"] = [{"type": "delay", "time_s": 0.1, "feedback": 0.9}]
        flags = {f["flag"] for f in P.check(p)}
        self.assertEqual(flags, {"LOUD_LONG_HIGH", "RUNAWAY_FEEDBACK"})
        p["layers"][0]["gain_db"] = -20
        p["fx"] = []
        self.assertEqual(P.check(p), [])

    def test_registry_extends(self):
        P.register_source("dc", lambda s, n, sr, rng, pitch: [1.0] * n)
        try:
            p = base()
            p["layers"][0]["source"] = {"type": "dc"}
            self.assertEqual(P.validate(p), [])
        finally:
            del P.SOURCES["dc"]

    def test_every_effect_and_mod_renders(self):
        p = base()
        p["layers"][0].update(pan=0.3, filter={"type": "lp", "cutoff_hz": 2000, "env": {"to_hz": 300}},
                              fx=[{"type": "distortion", "drive": 4}, {"type": "bitcrush", "bits": 6, "rate_hz": 8000}])
        p["layers"].append({"id": "o", "source": {"type": "osc", "wave": "saw", "freq_hz": 300}, "length_s": 0.1, "pitch": {"end_ratio": 2}})
        p["layers"].append({"id": "r", "source": {"type": "resonator", "freq_hz": 600, "t60_s": 0.2}, "length_s": 0.2})
        p["layers"].append({"id": "k", "source": {"type": "recipe", "recipe": "click"}})
        p["lfos"] = {"l": {"rate_hz": 6}}
        p["mods"] = [{"from": "l", "to": d, "depth": 0.5} for d in ("o.pitch", "o.amp", "a.cutoff", "a.pan")]
        p["fx"] = [{"type": "delay", "time_s": 0.05, "feedback": 0.3}, {"type": "reverb", "seconds": 0.3}]
        chans, sr = P.render(p)
        self.assertEqual(len(chans), 2)
        self.assertGreater(len(chans[0]), 0.2 * sr)

    def test_schema_matches_registry(self):
        s = json.loads((SK / "schema" / "sfxwright-patch.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(s["properties"]["format"]["const"], P.FORMAT)
        self.assertEqual(s["properties"]["version"]["const"], P.VERSION)
        text = json.dumps(s)
        for name in list(P.SOURCES) + list(P.EFFECTS):
            self.assertIn('"const": "%s"' % name, text)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            code, res = run("patch", "starters", "--out", d)
            self.assertEqual(code, 0)
            f = Path(d) / "ui_click.json"
            self.assertEqual(run("patch", "validate", str(f))[1]["errors"], [])
            code, res = run("patch", "render", str(f), "--out", str(Path(d) / "c.wav"), "--sr", "22050")
            self.assertEqual(code, 0)
            self.assertGreater(A.read_audio(Path(d) / "c.wav").n, 0)
            code, res = run("patch", "randomize", str(f), "--seed", "2", "--out", str(Path(d) / "v.json"))
            self.assertEqual(code, 0)
            bad = copy.deepcopy(base())
            bad["version"] = 9
            (Path(d) / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            code, res = run("patch", "render", str(Path(d) / "bad.json"), "--out", str(Path(d) / "b.wav"))
            self.assertNotEqual(code, 0)
            self.assertIn("newer", " ".join(res.get("errors", [res.get("error", "")])))


if __name__ == "__main__":
    unittest.main()
