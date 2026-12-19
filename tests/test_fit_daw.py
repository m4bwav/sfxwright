import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "sfxwright" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import sfx_audio as A  # noqa: E402
import sfx_daw as DAW  # noqa: E402
import sfx_fit as FIT  # noqa: E402
import sfx_patch as PT  # noqa: E402

SR = 44100


def tone(freq, seconds=0.3, jump=None, decay=8.0):
    out = []
    for i in range(int(seconds * SR)):
        t = i / SR
        f = freq * (jump[1] if jump and t >= jump[0] else 1)
        out.append(0.8 * math.exp(-decay * t) * (1 if math.sin(2 * math.pi * f * t) >= 0 else -1))
    return A.Audio(SR, [out])


class FitTest(unittest.TestCase):
    def test_pitch_and_jump(self):
        m = FIT.analyse(tone(1000, jump=(0.08, 1.5)))
        self.assertAlmostEqual(m["pitch_hz"], 1000, delta=30)
        self.assertIsNotNone(m["jump"])
        self.assertAlmostEqual(m["jump"][1], 1.5, delta=0.06)
        self.assertAlmostEqual(m["jump"][0], 0.08, delta=0.025)

    def test_modal_plate_fits_as_sines(self):
        sr = 44100
        modes = [(310.0, 0.8, 1.0), (747.0, 1.0, 0.8), (1390.0, 0.5, 0.6), (2290.0, 0.3, 0.4)]
        x = [sum(g * math.exp(-6.9 * i / sr / t) * math.sin(2 * math.pi * f * i / sr) for f, g, t in modes) * 0.3 for i in range(int(sr * 1.5))]
        p = FIT.fit(A.Audio(sr, [x]), name="plate")
        self.assertGreaterEqual(len(p["layers"]), 3)
        self.assertTrue(all(l["source"].get("wave") == "sine" for l in p["layers"]))
        self.assertLess(p["x-fit"]["score"], 8.0)

    def test_fit_is_valid_patch_and_close(self):
        p = FIT.fit(tone(600), name="t")
        self.assertEqual(PT.validate(p), [])
        self.assertIn("osc", [lay["source"]["type"] for lay in p["layers"]])
        self.assertGreater(p["x-fit"]["env_r"], 0.8)
        self.assertTrue(p["ranges"])
        PT.randomize(p, seed=2)

    def test_noise_picks_noise(self):
        import random
        rng = random.Random(1)
        au = A.Audio(SR, [[rng.uniform(-1, 1) * math.exp(-6 * i / SR) for i in range(int(0.4 * SR))]])
        p = FIT.fit(au, refine=False, second_layer=False)
        self.assertEqual(p["layers"][0]["source"]["type"], "noise")


class DawTest(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.wavs = []
        for i, f in enumerate((440, 880)):
            w = self.d / ("t%d.wav" % i)
            A.write_wav(w, tone(f, 0.2))
            self.wavs.append(str(w))

    def test_audacity_files(self):
        placed = DAW.lay_out(self.wavs, gap_s=0.5)
        self.assertAlmostEqual(placed[1][1], 0.7, places=2)
        lof = Path(DAW.audacity_lof(placed, self.d / "a.lof")).read_text()
        self.assertEqual(lof.count('file "'), 2)
        self.assertIn("offset 0.7", lof)
        lab = Path(DAW.audacity_labels(placed, self.d / "l.txt")).read_text().splitlines()
        self.assertEqual(lab[0].split("\t")[2], "t0")

    def test_lmms_xml(self):
        out = DAW.lmms_project(DAW.lay_out(self.wavs), self.d / "p.mmp")
        root = ET.parse(out).getroot()
        self.assertEqual(root.tag, "lmms-project")
        self.assertEqual(len(root.findall(".//audiofileprocessor")), 2)

    def test_bext_roundtrip_keeps_audio(self):
        w = self.wavs[0]
        before = A.read_audio(w).channels[0][:100]
        DAW.write_bext(w, "desc one", date="2026-12-12")
        DAW.write_bext(w, "desc two", date="2026-12-12")
        self.assertEqual(DAW.read_bext(w)["description"], "desc two")
        self.assertEqual(Path(w).read_bytes().count(b"bext"), 1)
        after = A.read_audio(w).channels[0][:100]
        self.assertEqual([round(v, 5) for v in before], [round(v, 5) for v in after])

    def test_cli(self):
        sfx = str(SCRIPTS / "sfx.py")
        r = subprocess.run([sys.executable, sfx, "daw", "detect"], capture_output=True, text=True)
        self.assertTrue(json.loads(r.stdout)["ok"])
        r = subprocess.run([sys.executable, sfx, "fit", self.wavs[0], "--quick", "--out", str(self.d / "f.json")], capture_output=True, text=True)
        self.assertTrue(json.loads(r.stdout)["ok"], r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
