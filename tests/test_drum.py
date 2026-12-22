# harvestwright: sos-synth-secrets-percussion https://www.soundonsound.com/series/synth-secrets tier - 2026-12-15
"""synth drum: kick pitch falls with the amplitude, snare noise grows with the hit, hats sit above white noise, the cymbal's
energy climbs then falls, the cowbell's two tones sit 1:1.44 with a two-stage decay, the bell's hum outlasts the strike,
the timpani's principal leads a near-harmonic series and dies first, and --ask sends kit words to it while a bare "kick" stays a melee impact."""
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "sfxwright" / "scripts"))
import sfx_synth as S  # noqa: E402

SR = 22050


def drum(seed=1, **kw):
    return S.drum(SR, random.Random(seed), **kw)


def zc_hz(x, a, b, lp=None):
    s = x[int(a * SR):int(b * SR)]
    if lp:
        s = S._lp(s, lp, SR)
    return sum(1 for i in range(1, len(s)) if (s[i - 1] < 0) != (s[i] < 0)) * SR / 2 / len(s)


def rms_hz(x, a, b):
    """Where the energy sits: sr/(2 pi) x sqrt of slope energy over energy. White noise reads about 4960 Hz at 22050."""
    s = x[int(a * SR):int(b * SR)]
    return SR / (2 * math.pi) * math.sqrt(sum((s[i] - s[i - 1]) ** 2 for i in range(1, len(s))) / sum(v * v for v in s))


def power(s, hz):
    c = 2 * math.cos(2 * math.pi * hz / SR)
    p1 = p2 = 0.0
    for v in s:
        p1, p2 = v + c * p1 - p2, p1
    return p1 * p1 + p2 * p2 - c * p1 * p2


def rms(x, a, b):
    s = x[int(a * SR):int(b * SR)]
    return math.sqrt(sum(v * v for v in s) / len(s))


class Membranes(unittest.TestCase):
    def test_kick_pitch_falls_with_the_amplitude(self):
        for seed in (1, 2):
            x = drum(seed, kind="kick")
            early, late = zc_hz(x, 0.005, 0.04, lp=400), zc_hz(x, 0.12, 0.22, lp=400)
            self.assertGreater(early / late, 1.05, seed)
            self.assertAlmostEqual(late, 55, delta=6)
        soft, hard = (zc_hz(drum(kind="kick", velocity=v), 0.005, 0.04, lp=400) for v in (0.1, 1.0))
        self.assertGreater(hard, soft)  # a harder hit stretches the head more

    def test_tom_follows_hz(self):
        self.assertAlmostEqual(zc_hz(drum(kind="tom", hz=150.0), 0.15, 0.3, lp=600), 150, delta=10)

    def test_snare_shell_tones_and_wires(self):
        x = drum(kind="snare")
        s = x[:int(0.06 * SR)]
        self.assertGreater(power(s, 180), 10 * power(s, 250))
        self.assertGreater(power(s, 330), 10 * power(s, 250))
        soft, hard = (drum(kind="snare", velocity=v) for v in (0.2, 1.0))
        hi = [sum(v * v for v in S._hp(S._hp(y, 2000, SR), 2000, SR)) / sum(v * v for v in y) for y in (soft, hard)]
        self.assertGreater(hi[1], 1.5 * hi[0])


class Metal(unittest.TestCase):
    def test_hats_brighter_than_white_noise(self):
        for seed in (1, 2):
            h, o = drum(seed, kind="hat"), drum(seed, kind="openhat")
            self.assertGreater(rms_hz(h, 0, len(h) / SR), 5500)
            self.assertLess(len(h) / SR, 0.25)
            self.assertGreater(len(o), 4 * len(h))

    def test_cymbal_blooms_upward_then_darkens(self):
        for seed in (1, 2):
            x = drum(seed, kind="cymbal")
            a, b, c = rms_hz(x, 0, 0.01), rms_hz(x, 0.08, 0.2), rms_hz(x, 0.75 * len(x) / SR, len(x) / SR)
            self.assertGreater(b, 1.1 * a, seed)
            self.assertLess(c, b, seed)

    def test_hats_brighter_than_white_noise_at_every_rate(self):
        for sr in (22050, 44100, 48000):
            noise = S._noise(sr // 4, random.Random(5))
            ref = sr / (2 * math.pi) * math.sqrt(sum((noise[i] - noise[i - 1]) ** 2 for i in range(1, len(noise))) / sum(v * v for v in noise))
            for kind in ("hat", "openhat"):
                for seed in (1, 11):
                    x = S.drum(sr, random.Random(seed), kind=kind)
                    hz = sr / (2 * math.pi) * math.sqrt(sum((x[i] - x[i - 1]) ** 2 for i in range(1, len(x))) / sum(v * v for v in x))
                    self.assertGreater(hz, ref, (sr, kind, seed))

    def test_short_cymbal_still_blooms(self):
        for decay in (0.2, 0.3, 0.4):
            x = drum(11, kind="cymbal", decay=decay)
            self.assertGreater(rms_hz(x, 0.08, 0.2), 1.1 * rms_hz(x, 0, 0.01), decay)
            self.assertLess(rms_hz(x, 0.75 * len(x) / SR, len(x) / SR), rms_hz(x, 0.08, 0.2), decay)

    def test_soft_high_clave_still_rings_at_its_pitch(self):
        for sr in (22050, 48000):
            for hz in (5000.0, 8000.0):
                for v in (0.0, 0.15, 0.3):
                    s = S.drum(sr, random.Random(1), kind="clave", hz=hz, velocity=v)[:int(0.03 * sr)]
                    zc = sum(1 for i in range(1, len(s)) if (s[i - 1] < 0) != (s[i] < 0)) * sr / 2 / len(s)
                    self.assertAlmostEqual(zc, hz, delta=0.06 * hz, msg=(sr, hz, v))

    def test_cowbell_two_tones_two_stages(self):
        x = drum(kind="cowbell", hz=600.0)
        s = x[:int(0.3 * SR)]
        self.assertGreater(power(s, 600), 20 * power(s, 720))
        self.assertGreater(power(s, 864), 20 * power(s, 720))
        d1 = 20 * math.log10(rms(x, 0, 0.005) / rms(x, 0.025, 0.035)) / 25
        d2 = 20 * math.log10(rms(x, 0.025, 0.035) / rms(x, 0.1, 0.15)) / 95
        self.assertGreater(d1, 3 * d2)

    def test_clave_is_a_short_ping(self):
        x = drum(kind="clave")
        self.assertAlmostEqual(zc_hz(x, 0, 0.02), 2500, delta=150)
        self.assertLess(len(x) / SR, 0.15)

    def test_bell_hum_outlasts_the_strike(self):
        x = drum(kind="bell", hz=440.0, decay=0.6)
        early, late = x[:int(0.2 * SR)], x[int(0.7 * len(x)):]
        share = [power(s, 220) / (sum(v * v for v in s) * len(s)) for s in (early, late)]
        self.assertGreater(share[1], 2 * share[0])

    def test_bell_hum_carries_the_end_of_the_note(self):
        # Reid: the sub-harmonic an octave down dominates the bell's final moments. Share of the energy at hz/2, from
        # 70% of the note to the start of the fade; a steady sine alone reads 1.
        for sr, hz, decay in ((22050, 110.0, 0.3), (22050, 440.0, 1.0), (22050, 1760.0, 2.0), (44100, 440.0, 0.2), (48000, 880.0, 0.5)):
            for seed in (1, 2):
                x = S.drum(sr, random.Random(seed), kind="bell", hz=hz, decay=decay)
                s = x[int(0.7 * len(x)):int(0.86 * len(x))]
                hum = 2 * power(s, hz / 2 * SR / sr) / (len(s) * sum(v * v for v in s))
                self.assertGreater(hum, 0.5, (sr, hz, decay, seed))


class Timpani(unittest.TestCase):
    # Reid's kettle drum: principal 1,1 mode with overtones near 1.5, 1.99 and 2.44 x the principal, amplitudes about
    # 5:4:3:1, the principal dying first; a short ring-modulated strike above it; velocity sets loudness only.
    def test_principal_and_near_harmonic_overtones(self):
        x = drum(kind="timpani")
        e = x[int(0.02 * SR):int(0.25 * SR)]
        p = {k: power(e, 150 * k) for k in (0.63, 1.0, 1.5, 1.99, 2.44)}
        self.assertEqual(max(p, key=p.get), 1.0)
        m = x[int(0.3 * SR):SR]
        self.assertGreater(min(power(m, 225), power(m, 298.5)), 10 * max(power(m, 187.5), power(m, 262.5)))

    def test_pitch_can_leap_up_as_the_principal_dies(self):
        x = drum(kind="timpani", hz=120.0)
        late = x[int(1.6 * SR):int(2.6 * SR)]
        self.assertGreater(power(late, 180), power(late, 120))

    def test_strike_is_short_and_above_the_principal(self):
        x = drum(kind="timpani")
        hp = x
        for _ in range(4):
            hp = S._hp(hp, 480, SR)

        def share(a, b):
            return sum(v * v for v in hp[int(a * SR):int(b * SR)]) / sum(v * v for v in x[int(a * SR):int(b * SR)])
        self.assertGreater(share(0, 0.04), 5 * share(0.5, 0.8))

    def test_velocity_changes_loudness_not_pitch(self):
        soft, hard = (drum(kind="timpani", velocity=v) for v in (0.2, 1.0))
        self.assertAlmostEqual(zc_hz(soft, 0.05, 0.3, lp=180), zc_hz(hard, 0.05, 0.3, lp=180), delta=2)
        self.assertGreater(max(map(abs, hard)), 1.5 * max(map(abs, soft)))


class Contract(unittest.TestCase):
    def test_bad_params_refused(self):
        for kw in ({"kind": "gong"}, {"decay": 0.1}, {"decay": 5}, {"velocity": 1.5}, {"kind": "kick", "hz": 5}, {"kind": "bell", "hz": 9000}):
            with self.assertRaises(ValueError, msg=kw):
                drum(**kw)

    def test_every_kind_renders_clean(self):
        for k in S.DRUMS:
            x = S.render("drum", sr=SR, seed=2, kind=k, decay=0.5)
            self.assertLessEqual(max(abs(v) for v in x), 0.71, k)
            self.assertLess(abs(x[-1]), 0.01, k)
        self.assertEqual(S.describe()["drum"]["kinds"], list(S.DRUMS))

    def test_ask_kit_words(self):
        # Before: kick drum went to the melee impact, 808 kick to the sub drop, bell to modal wood, the rest to nothing.
        want = {"kick drum": "kick", "808 kick": "kick", "bass drum": "kick", "snare drum": "snare", "closed hi-hat": "hat",
                "open hi hat": "openhat", "crash cymbal": "cymbal", "cowbell": "cowbell", "claves": "clave", "floor tom": "tom",
                "church bell": "bell", "timpani": "timpani", "kettle drum": "timpani", "timps": "timpani"}
        for words, kind in want.items():
            p = S.ask(words)
            self.assertEqual((p["recipe"], p["params"]["kind"]), ("drum", kind), words)
        self.assertEqual(S.ask("kick")["recipe"], "impact")
        self.assertEqual(S.ask("808 boom")["recipe"], "subdrop")
        self.assertEqual(S.ask("metal clang")["recipe"], "modal")


if __name__ == "__main__":
    unittest.main()
