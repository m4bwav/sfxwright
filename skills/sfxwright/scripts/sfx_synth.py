"""Procedural sound recipes for sfxwright. Standard library only, deterministic for a seed, no model and no licence question.

The physical models follow published descriptions (Cook, Real Sound Synthesis; Farnell, Designing Sound; for shatter
Warren and Verbrugge 1984; for swing Selfridge, Moffat and Reiss 2017; for drum Reid, Synth Secrets), written fresh from notes; no patches are ported. Retro recipes are a small original take on the sfxr idea. How good each one sounds
is for a blind listen to decide: see references/routes.md.
"""
# harvestwright: open-water https://github.com/Leonxlnx/open-water tier - 2026-12-04
# harvestwright: procedural-fire https://github.com/Leonxlnx/procedural-fire tier - 2026-12-04
# harvestwright: claude-of-duty https://github.com/Leonxlnx/claude-of-duty tier A 2026-12-04
# harvestwright: merge-conflict https://github.com/Leonxlnx/merge-conflict tier - 2026-12-04
# harvestwright: elseviersoftwarex-softx-d-16-00016 https://github.com/ElsevierSoftwareX/SOFTX-D-16-00016 tier - 2026-12-11
# harvestwright: soundcodex-pd-droid https://www.youtube.com/watch?v=2JSQqL_Nhd0 tier - 2026-12-22
# harvestwright: farnell-designing-sound-machines https://mitp-content-server.mit.edu/books/content/sectbyfn/books_pres_0/8375/designing_sound.zip/practical22.html tier - 2026-12-15
# harvestwright: sos-synth-secrets-percussion https://www.soundonsound.com/series/synth-secrets tier - 2026-12-15
# harvestwright: tsugi-procedural-foley https://tsugi-studio.com/blog/2022/05/24/procedural-foley-sound-design-1/ tier - 2026-12-15
import math
import inspect
import random
import re


# --- SplitMix64 RNG, the same generator as procwright's pcg.py Rng ---
# Python's random.Random with a str seed is stable across platforms, but it is
# Mersenne Twister seeded through sha512, which a game engine cannot easily
# reproduce. SplitMix64 is a few lines in any language, so `--rng splitmix`
# gives a take that C#, Lua or GDScript can regenerate from the same seed.
MASK64 = (1 << 64) - 1


def seed_int(*parts):
    """Stable 64-bit seed from any labels; same as procwright's seed_int."""
    import hashlib
    text = "\x1f".join(str(p) for p in parts)
    return int.from_bytes(hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest(), "little")


class SplitMix:
    """SplitMix64 with the random.Random methods the recipes use."""

    def __init__(self, *parts):
        self.s = seed_int(*parts)
        self._g = None

    def next64(self):
        self.s = (self.s + 0x9E3779B97F4A7C15) & MASK64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
        return z ^ (z >> 31)

    def random(self):
        return (self.next64() >> 11) / float(1 << 53)

    def below(self, n):
        if n <= 0:
            raise ValueError("n must be positive")
        limit = (1 << 64) - ((1 << 64) % n)
        while True:
            r = self.next64()
            if r < limit:
                return r % n

    def uniform(self, a, b):
        return a + (b - a) * self.random()

    def randrange(self, a, b=None):
        lo, hi = (0, a) if b is None else (a, b)
        return lo + self.below(hi - lo)

    def randint(self, a, b):
        return a + self.below(b - a + 1)

    def choice(self, seq):
        return seq[self.below(len(seq))]

    def shuffle(self, x):
        for i in range(len(x) - 1, 0, -1):
            j = self.below(i + 1)
            x[i], x[j] = x[j], x[i]

    def expovariate(self, lambd):
        return -math.log(1.0 - self.random()) / lambd

    def gauss(self, mu=0.0, sigma=1.0):
        if self._g is not None:
            z, self._g = self._g, None
            return mu + z * sigma
        u1, u2 = 1.0 - self.random(), self.random()
        r = math.sqrt(-2.0 * math.log(u1))
        self._g = r * math.sin(2 * math.pi * u2)
        return mu + r * math.cos(2 * math.pi * u2) * sigma


def _lp(x, hz, sr):
    a = 1 - math.exp(-2 * math.pi * hz / sr)
    y, out = 0.0, []
    for v in x:
        y += a * (v - y)
        out.append(y)
    return out


def _hp(x, hz, sr):
    return [a - b for a, b in zip(x, _lp(x, hz, sr))]


def _bp(x, hz, q, sr):
    """Two-pole band-pass (RBJ constant peak gain)."""
    w = 2 * math.pi * min(hz, sr * 0.45) / sr
    al = math.sin(w) / (2 * q)
    a0 = 1 + al
    b0, b2, a1, a2 = al / a0, -al / a0, -2 * math.cos(w) / a0, (1 - al) / a0
    x1 = x2 = y1 = y2 = 0.0
    out = []
    for v in x:
        y = b0 * v + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, v, y1, y
        out.append(y)
    return out


def _noise(n, rng):
    return [rng.uniform(-1, 1) for _ in range(n)]


def _coloured(n, rng, colour="white"):
    """White is flat; pink falls 3 dB an octave (even beds, surf, rain wash); brown falls 6 dB (rumble, distant wind) (Boulanger ed., Csound Book ch. 16)."""
    w = _noise(n, rng)
    if colour == "white":
        return w
    if colour == "pink":  # Kellet's economy filter, within about 0.5 dB of -3 dB/octave above 40 Hz at 44.1 kHz
        b0 = b1 = b2 = 0.0
        out = []
        for v in w:
            b0 = 0.99765 * b0 + v * 0.0990460
            b1 = 0.96300 * b1 + v * 0.2965164
            b2 = 0.57000 * b2 + v * 1.0526913
            out.append(b0 + b1 + b2 + v * 0.1848)
    elif colour == "brown":
        y, out = 0.0, []
        for v in w:
            y = 0.998 * y + v * 0.02
            out.append(y)
    else:
        raise ValueError("colour must be white, pink or brown")
    top = max(abs(v) for v in out) or 1.0
    return [v / top for v in out]


def _mix(n, *parts):
    out = [0.0] * n
    for gain, start, p in parts:
        for i, v in enumerate(p):
            j = i + start
            if j >= n:
                break
            out[j] += gain * v
    return out


def _resonator(x, hz, t60, sr):
    r = 10 ** (-3 / (t60 * sr))
    c1, c2 = 2 * r * math.cos(2 * math.pi * min(hz, sr * 0.45) / sr), r * r
    y1 = y2 = 0.0
    out = []
    for v in x:
        y = c1 * y1 - c2 * y2 + v
        y2, y1 = y1, y
        out.append(y)
    return out


def _finish(x, sr, peak=0.7, fade_ms=8.0, attack_ms=0.5):
    """Remove DC, fade to exact zero at both ends, set the peak."""
    if not x:
        return x
    mean = sum(x) / len(x)
    x = [v - mean for v in x]
    x = _trim_silence(x, sr)
    a, f = max(1, int(attack_ms * sr / 1000)), max(1, int(fade_ms * sr / 1000))
    n = len(x)
    for i in range(min(a, n)):
        x[i] *= i / a
    for i in range(min(f, n)):
        x[n - 1 - i] *= i / f
    top = max(abs(v) for v in x) or 1.0
    return [v * peak / top for v in x]


def _trim_silence(x, sr):
    top = max((abs(v) for v in x), default=0.0)
    end = len(x)
    while end > 1 and abs(x[end - 1]) < top * 0.001:
        end -= 1
    return x[:min(len(x), end + int(0.002 * sr))]


def shaker(sr, rng, seconds=0.6, beans=64, res=3200.0, pole=0.96, shakes=1, sound_decay=0.95, system_decay=0.999):
    """Particle collisions through one resonance: gravel, scrapes, ice, maracas (after Cook's PhISEM model)."""
    n = int(seconds * sr)
    k = sr / 22050.0
    sd, syd = sound_decay ** (1 / k), system_decay ** (1 / k)
    gain = math.log(max(beans, 2)) / math.log(4) * 40 / max(beans, 1) / 32768
    c0, c1 = -pole * 2 * math.cos(2 * math.pi * res / sr), pole * pole
    period = max(1, n // max(shakes, 1))
    prob = beans / 1024.0 / k
    tt, e, l, y1, y2 = 7.0, 0.0, 0.0, 0.0, 0.0
    out = []
    for i in range(n):
        if i % period == 0:
            tt = 0.0
        if tt < 2 * math.pi:
            tt += 2 * math.pi / sr / 0.05
            e += (1 - math.cos(tt)) * 200 / k
        e *= syd
        if rng.random() < prob:
            l += gain * e
        x = l * rng.uniform(-1, 1)
        l *= sd
        x -= y1 * c0 + y2 * c1
        y2, y1 = y1, x
        out.append(y1 - y2)
    return _finish(out, sr)


MATERIALS = {
    "wood": ((180, 0.05), (440, 0.04), (930, 0.025), (1720, 0.015)),
    "metal": ((610, 0.9), (1480, 0.7), (2730, 0.5), (4310, 0.35), (6230, 0.2), (8150, 0.12)),
    "glass": ((1240, 0.35), (2960, 0.25), (5170, 0.15), (7900, 0.08)),
    "stone": ((300, 0.03), (830, 0.02), (2100, 0.012), (4200, 0.008)),
    "plastic": ((520, 0.03), (1340, 0.025), (2850, 0.012)),
}


def modal(sr, rng, material="wood", hardness=0.6, size=1.0, seconds=None, strike=None, velocity=None):
    """A struck object: a sum of decaying resonances excited by a short noisy pulse.

    strike (0-1, optional): where it is hit along the object; mode i is weighted by |sin(i*pi*strike)|,
    so a hit at the middle (0.5) drops every second mode and a hit near the end keeps the high ones
    (Bilbao, Numerical Sound Synthesis sec. 1.2.2: modal weights come from the excitation point).
    velocity (0-1, optional): a harder hit is a shorter contact and so a brighter sound (sec. 7.5.1).
    Both left out: the sound is the same as before 0.1.23.
    """
    modes = MATERIALS.get(material)
    if not modes:
        raise ValueError("material must be one of " + ", ".join(sorted(MATERIALS)))
    longest = max(t for _, t in modes)
    seconds = seconds or min(3.0, longest * 7 * size + 0.05)
    n = int(seconds * sr)
    contact = 0.0005 + 0.004 * (1 - hardness)
    bright = 800 + 14000 * hardness
    if velocity is not None:
        v = min(1.0, max(0.0, float(velocity)))
        contact *= 1.6 - 1.2 * v
        bright *= 0.5 + v
    pulse_len = max(4, int(sr * contact))
    pulse = [math.sin(math.pi * i / pulse_len) ** 2 for i in range(pulse_len)]
    exc = [p * (0.6 + 0.4 * rng.uniform(-1, 1)) for p in pulse] + [0.0] * (n - pulse_len)
    exc = _lp(exc, min(bright, sr * 0.45), sr)
    parts = []
    for i, (f, t) in enumerate(modes):
        hz = f / size * rng.uniform(0.985, 1.015)
        res = _resonator(exc, hz, t * size * rng.uniform(0.9, 1.1), sr)
        top = max(abs(v) for v in res) or 1.0
        gain = rng.uniform(0.6, 1.0) / (i + 1) ** (1.3 - hardness * 0.8) / top
        if strike is not None:
            gain *= 0.05 + abs(math.sin((i + 1) * math.pi * min(1.0, max(0.0, float(strike)))))
        parts.append((gain, 0, res))
    return _finish(_mix(n, *parts), sr, attack_ms=0.05)


SURFACES = {
    "gravel": dict(beans=420, res=5200, pole=0.9, body="stone", grit=1.0),
    "wood": dict(beans=24, res=1500, pole=0.92, body="wood", grit=0.25),
    "stone": dict(beans=30, res=3100, pole=0.88, body="stone", grit=0.3),
    "metal": dict(beans=20, res=3800, pole=0.97, body="metal", grit=0.2),
    "grass": dict(beans=300, res=4300, pole=0.75, body=None, grit=1.0),
    "snow": dict(beans=500, res=2100, pole=0.8, body=None, grit=1.0),
    "leaves": dict(litter=True),
}
STEP_PULSES = {  # seconds, then (weight, start, width) of each force pulse as shares of the step
    "walk": (0.42, ((1.0, 0.0, 0.32), (0.55, 0.16, 0.42), (0.75, 0.36, 0.4))),
    "run": (0.24, ((0.5, 0.0, 0.32), (0.5, 0.16, 0.42), (1.0, 0.36, 0.4))),
    "sneak": (0.6, ((0.4, 0.0, 0.32), (0.5, 0.16, 0.42), (0.35, 0.36, 0.4)))}
PAW_SECONDS = {"walk": 0.16, "run": 0.11, "sneak": 0.24}  # one contact, no heel and ball
NAILS_ON = {"wood": 1.0, "stone": 1.0, "metal": 1.0, "gravel": 0.5}  # soft ground takes no clicks
LITTER = {  # ((s, weight) of each contact), then rise and decay in s of the leaves it moves
    "walk": (((0.0, 1.0), (0.17, 0.75)), 0.05, 0.085), "run": (((0.0, 1.0), (0.06, 0.8)), 0.025, 0.05),
    "sneak": (((0.0, 0.7), (0.2, 1.0), (0.36, 0.6)), 0.09, 0.1), "paw": (((0.0, 1.0),), 0.012, 0.045)}
STONES = {  # the same for gravel: heel, ball and the push off, and stones that settle after each
    "walk": (((0.0, 1.0), (0.15, 0.8), (0.3, 0.45)), 0.03, 0.075), "run": (((0.0, 1.0), (0.07, 0.9)), 0.015, 0.055),
    "sneak": (((0.0, 0.6), (0.2, 1.0), (0.4, 0.6)), 0.08, 0.1)}
# low cut and high cut of the bed in Hz, its level, cracks per step, their middle Hz and spread, ring s, level (log10) and spread, thud
LEAF_BED = (400.0, 4000.0, 0.25, 60, 3300.0, 0.45, 0.0004, 0.0021, -0.62, 0.34, 0.35)
STONE_BED = (500.0, 5000.0, 0.26, 40, 2700.0, 0.5, 0.0005, 0.0026, -0.6, 0.34, 0.6)


# harvestwright: sqv-soft-surfaces https://github.com/Zambrini/squirrel-view-opus-5-6 tier A 2026-12-25
def _add_ring(out, sr, i0, hz, tau, gain, phase):
    """Add one tick: a decaying sine from sample i0, tau in s."""
    if hz >= sr * 0.45:
        return
    r, step = math.exp(-1 / (tau * sr)), 2 * math.pi * hz / sr
    for k in range(min(len(out) - i0, int(7 * tau * sr))):
        out[i0 + k] += gain * math.sin(step * k + phase)
        gain *= r


def _litter(sr, rng, weight, contacts, rise, tau, bed=LEAF_BED):
    """Dry leaves, or gravel with its own bed: many brittle cracks, each a ring of 0.4 to 2 ms, spread over the whole step, over the rustle of the leaves
    pushed aside. Crack count, rustle level and envelope were set on recordings of people walking in leaves, see RESEARCH.md."""
    low, high, hush, count, mid, spread, short, long, loud, vary, heavy = bed
    n = int((contacts[-1][0] + rise + 4.5 * tau) * sr)
    env = [0.0] * n
    for at, w in contacts:
        for i in range(int(at * sr), n):
            q = i / sr - at
            env[i] += w * (q / rise if q < rise else math.exp((rise - q) / tau))
    x = _lp(_lp(_hp(_hp(_noise(n, rng), low, sr), low, sr), high, sr), high, sr)
    rms = math.sqrt(sum(v * v for v in x) / n) or 1.0
    out = [hush * v / rms * e for v, e in zip(x, env)]
    total = sum(w for _, w in contacts)
    for at, w in contacts:
        for _ in range(int(count * (0.5 + weight) * w / total * rng.uniform(0.75, 1.25))):
            i0 = int((at + rise * rng.random() + rng.expovariate(1 / tau)) * sr)
            hz = min(11000.0, max(900.0, mid * math.exp(rng.gauss(0.0, spread))))
            t, g = rng.uniform(short, long), w * min(1.3, 10 ** rng.gauss(loud, vary))
            _add_ring(out, sr, i0, hz, t, g, rng.uniform(0, 6.283))
            _add_ring(out, sr, i0, hz * 1.63, t * 0.6, g * 0.5, rng.uniform(0, 6.283))
    thud = [0.0] * n
    _add_ring(thud, sr, 0, rng.uniform(110, 160), 0.02, heavy * weight, 0.0)
    return _finish(_hold_peaks(_mix(n, (1.0, 0, out), (1.0, 0, thud)), sr), sr)


def _hold_peaks(x, sr, crest_db=18.0):
    """Turn single peaks down, 1 ms to each side, until none stands more than crest_db over the RMS. The loudest crack of a step
    sets the peak and with it the level of the take; without this the takes of one set lie 3 to 7 dB apart."""
    w, n = max(1, sr // 1000), len(x)
    for _ in range(3):  # turning peaks down lowers the RMS a little too
        top = math.sqrt(sum(v * v for v in x) / n) * 10 ** (crest_db / 20)
        gain = [1.0] * n
        for i, v in enumerate(x):
            if abs(v) > top:
                for j in range(max(0, i - w), min(n, i + w + 1)):
                    gain[j] = min(gain[j], top / abs(v))
        total = [0.0]
        for g in gain:
            total.append(total[-1] + g)
        x = [v * (total[min(n, i + w + 1)] - total[max(0, i - w)]) / (min(n, i + w + 1) - max(0, i - w)) for i, v in enumerate(x)]
    return x


def _nails(sr, rng, n):
    """The claws of one paw on hard ground: four to seven ticks within about 10 ms, then a short scratch."""
    out = [0.0] * n
    for _ in range(rng.randint(4, 7)):
        i0, hz, g = int(min(0.03, rng.expovariate(1 / 0.0065)) * sr), rng.uniform(1900, 6200), rng.uniform(0.25, 1.0)
        for mult, tau, k in ((1.0, 0.0024, 1.0), (1.47, 0.0016, 0.6), (2.13, 0.0009, 0.45)):
            _add_ring(out, sr, i0, hz * mult, tau, g * k, rng.uniform(0, 6.283))
    scratch = _hp(_lp(_noise(int(0.07 * sr), rng), 8000.0, sr), 1700.0, sr)
    return _mix(n, (1.0, 0, out), (1.0, int(0.002 * sr), [0.2 * v * math.exp(-i / (0.02 * sr)) for i, v in enumerate(scratch)]))


def footstep(sr, rng, surface="gravel", weight=0.6, state="walk", foot="shoe", claws=None):
    """One step: heel, then ball, as three force pulses (heel, outstep, ball) driving a surface texture and a body thud.

    foot="paw" is an animal's single, lighter contact; claws (0-1, 0.6 when left out) adds nail ticks on wood, stone, metal and gravel."""
    s = SURFACES.get(surface)
    if not s:
        raise ValueError("surface must be one of " + ", ".join(sorted(SURFACES)))
    if state not in STEP_PULSES:
        raise ValueError("state must be one of " + ", ".join(sorted(STEP_PULSES)))
    if foot not in ("shoe", "paw"):
        raise ValueError("foot must be shoe or paw")
    for name, v, top in (("weight", weight, 2), ("claws", claws, 1)):
        if v is not None and not (isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= top):
            raise ValueError("%s must be a number from 0 to %d" % (name, top))
    if weight is None:
        raise ValueError("weight must be a number from 0 to 2")
    paw = foot == "paw"
    if claws and not paw:
        raise ValueError("claws needs foot=paw")
    if claws and surface not in NAILS_ON:
        raise ValueError("no claws are heard on %s; claws work on %s" % (surface, ", ".join(sorted(NAILS_ON))))
    if s.get("litter"):
        return _litter(sr, rng, weight, *LITTER["paw" if paw else state])
    if surface == "gravel" and not paw:
        return _litter(sr, rng, weight, *STONES[state], bed=STONE_BED)
    seconds, pulses = (PAW_SECONDS[state], ((1.0, 0.0, 0.8),)) if paw else STEP_PULSES[state]
    n = int(seconds * sr)

    def pulse(x):
        return abs(1.5 * (1 - x) * 3.3333 * (x ** 3 - x)) if 0 <= x <= 1 else 0.0
    force = [0.0] * n
    for wt, start, width in pulses:
        for i in range(n):
            x = (i / n - start) / width
            force[i] += wt * pulse(x)
    k = sr / 22050.0
    c0 = -s["pole"] * 2 * math.cos(2 * math.pi * s["res"] * rng.uniform(0.9, 1.1) / sr)
    c1 = s["pole"] ** 2
    prob = s["beans"] / 1024.0 / k
    l, y1, y2 = 0.0, 0.0, 0.0
    sd = 0.93 ** (1 / k)
    tex = []
    for i in range(n):
        if rng.random() < prob * force[i]:
            l += force[i] * rng.uniform(0.4, 1.0)
        x = l * rng.uniform(-1, 1)
        l *= sd
        x -= y1 * c0 + y2 * c1
        y2, y1 = y1, x
        tex.append(y1 - y2)
    top = max(abs(v) for v in tex) or 1.0
    tex = [v / top for v in tex]
    thump = _lp([force[i] * rng.uniform(-1, 1) for i in range(n)], 120 + 120 * (1 - weight), sr)
    top = max(abs(v) for v in thump) or 1.0
    parts = [(s["grit"], 0, tex), ((0.3 + 0.8 * weight) * (0.4 if paw else 1.0), 0, [v / top for v in thump])]
    if s["body"]:
        parts.append((0.7, 0, modal(sr, rng, s["body"], hardness=0.35, size=(0.6 if paw else 1.2) + weight, seconds=seconds)))
    if paw and surface in NAILS_ON:
        parts.append(((0.6 if claws is None else claws) * NAILS_ON[surface], 0, _nails(sr, rng, n)))
    return _finish(_mix(n, *parts), sr)


def click(sr, rng, hz=5000.0, q=12.0, decay_ms=20.0):
    n = int((decay_ms * 3 + 2) / 1000 * sr)
    d = decay_ms / 1000 * sr
    x = [rng.uniform(-1, 1) * min(1.0, i / max(1, 0.001 * sr)) * math.exp(-i / (d / 2.2)) for i in range(n)]
    return _finish(_bp(x, hz, q, sr), sr, attack_ms=0.2)


def switch(sr, rng, kind="plastic"):
    """A panel switch: low clicks read as plastic and come first, high clicks read as metal and follow about 10 ms later."""
    n = int(0.09 * sr)
    gap = int(0.01 * sr)
    parts = [(1.0, 0, click(sr, rng, 3000 * rng.uniform(0.95, 1.05))), (0.8, int(0.002 * sr), click(sr, rng, 4000 * rng.uniform(0.95, 1.05))),
             (0.6, gap, click(sr, rng, 5000 * rng.uniform(0.95, 1.05))), (0.45 if kind == "plastic" else 0.9, gap + int(0.002 * sr), click(sr, rng, 7000 * rng.uniform(0.95, 1.05)))]
    x = _mix(n, *parts)
    # Short low-passed feedback delay as the body of the case.
    d = int(0.0035 * sr)
    y = 0.0
    for i in range(d, n):
        y += 0.3 * (x[i - d] - y)
        x[i] += 0.45 * y
    return _finish(x, sr, attack_ms=0.1)


def beep(sr, rng, hz=800.0, seconds=0.12, second_hz=None):
    n = int(seconds * sr)
    tones = [hz] if not second_hz else [hz, second_hz]
    each = n // len(tones)
    x = []
    phase = 0.0
    for f in tones:
        for i in range(each):
            phase += 2 * math.pi * f / sr
            ramp = min(1.0, i / (0.003 * sr), (each - i) / (0.003 * sr))
            x.append(math.sin(phase) * ramp)
    return _finish(x, sr, fade_ms=3)


def wind(sr, rng, seconds=8.0, strength=0.5, gentle=False, colour="white"):
    """Wind from a slow speed curve, with a background band and two whistles reading that curve at different delays."""
    n = int(seconds * sr)
    g = _lp(_noise(n, rng), 0.5, sr)
    s = _lp(_noise(n, rng), 3.0, sr)
    speed = []
    for i in range(n):
        base = (math.sin(2 * math.pi * i / sr / max(seconds, 10.0)) + 1) * 0.25 * strength + strength * 0.25
        gust = g[i] * 50 * ((base + 0.5) ** 2 - 0.125) * 0.12
        squall = 0.0 if gentle else s[i] * 50 * (8 * (max(base, 0.4) - 0.4)) ** 2 * 0.04
        speed.append(max(0.0, min(1.0, base + gust + squall)))
    bed = _bp(_coloured(n, rng, colour), 800, 0.6, sr) if colour != "brown" else _lp(_coloured(n, rng, colour), 600, sr)
    bed = [v * (speed[i] + 0.2) for i, v in enumerate(bed)]
    out = [1.0 * v for v in bed]
    for (lo, hi, delay, lev) in ((600, 1000, 0.1, 0.5), (1000, 2000, 1.0, 0.3)):
        if gentle:
            lev *= 0.25
        src = _noise(n, rng)
        y1 = y2 = 0.0
        d = int(delay * sr)
        for i in range(n):
            sp = speed[max(0, i - d)]
            f = lo + (hi - lo) * sp
            r = 0.998
            c1 = 2 * r * math.cos(2 * math.pi * f / sr)
            y = c1 * y1 - r * r * y2 + src[i] * 0.004
            y2, y1 = y1, y
            out[i] += lev * y * (sp + 0.12) ** 2
    if gentle:
        out = _lp(out, 2600, sr)
    return _finish(out, sr, fade_ms=200, attack_ms=200)


def fire(sr, rng, seconds=6.0, crackle=9.0, broadband=0.3, sizes="powerlaw", cluster=0.0):
    """Hiss, lapping and crackle events (after Farnell's fire breakdown).

    broadband: share of each crackle that is raw noise, so crackles hit every band at once (0 is the 0.3.0 sound).
    sizes: powerlaw draws crackle energy from a truncated Pareto (b 1.6 over 20 dB, amplitude E^0.4); uniform is the old draw.
    cluster: Hawkes branching ratio (mean children per crackle, 70 ms kernel); 0 is a plain Poisson stream.
    """
    if not 0 <= broadband <= 1:
        raise ValueError("broadband must be 0..1")
    if sizes not in ("powerlaw", "uniform"):
        raise ValueError("sizes must be powerlaw or uniform")
    if not 0 <= cluster < 1:
        raise ValueError("cluster must be 0..1 (below 1)")
    n = int(seconds * sr)
    w = _noise(n, rng)
    mod = _lp(_noise(n, rng), 40, sr)
    top = max(abs(v) for v in mod) or 1.0
    hiss = _hp([w[i] * (2 * mod[i] / top) ** 4 for i in range(n)], 1000, sr)
    lap = _bp(_lp(_noise(n, rng), 160, sr), 60, 1.2, sr)
    top = max(abs(v) for v in lap) or 1.0
    lap = [max(-0.8, min(0.8, 1.6 * v / top)) for v in lap]
    events = []
    emax = 100.0  # 20 dB energy range

    def crack_at(t):
        size = int(sr * rng.uniform(0.004, 0.03))
        hz = math.exp(rng.uniform(math.log(600), math.log(9000)))
        burst = [rng.uniform(-1, 1) * (1 - i / size) ** 2 for i in range(size)]
        if sizes == "powerlaw":
            e = (1 - rng.random() * (1 - emax ** -0.6)) ** (-1 / 0.6)
            gain = (e / emax) ** 0.4
        else:
            gain = rng.uniform(0.2, 1.0) ** 2
        band = _bp(burst, hz, 2.5, sr)
        if broadband:
            bt = max(abs(v) for v in band) or 1.0
            band = [(1 - broadband) * band[j] / bt + broadband * burst[j] for j in range(size)]
        events.append((gain, int(t * sr), band))

    t = 0.0
    if not cluster:  # same draw order as 0.3.0, so broadband=0 sizes=uniform renders the old sound exactly
        while t < seconds:
            t += rng.expovariate(crackle)
            crack_at(t)
    else:  # Hawkes: immigrants at crackle*(1-cluster), each sets off Poisson(cluster) children ~70 ms later
        times = []
        while True:
            t += rng.expovariate(crackle * (1 - cluster))
            if t >= seconds:
                break
            times.append(t)
        i = 0
        while i < len(times):
            k, p = 0, math.exp(-cluster)
            u, c = rng.random(), p
            while u > c and k < 8:
                k += 1
                p *= cluster / k
                c += p
            for _ in range(k):
                tc = times[i] + rng.expovariate(1 / 0.07)
                if tc < seconds:
                    times.append(tc)
            i += 1
        for t in sorted(times):
            crack_at(t)
    top = 1.0
    crack = _mix(n, *events)
    tc = max(abs(v) for v in crack) or top
    th = max(abs(v) for v in hiss) or top
    return _finish([0.25 * hiss[i] / th + 0.55 * lap[i] + 0.5 * crack[i] / tc for i in range(n)], sr, fade_ms=120, attack_ms=60)


def explosion(sr, rng, seconds=3.5, distance=0.0):
    """Shock, three falling blasts and a low fireball (after Farnell's breakdown). Add debris as separate layers."""
    n = int(seconds * sr)
    shock_n = int(0.012 * sr)
    phase = 0.0
    shock = []
    for i in range(shock_n):
        r = 1 - i / shock_n
        phase += 2 * math.pi * 1000 * r * r / sr
        shock.append(math.sin(phase) * r)
    parts = [(1.0 * (1 - distance), 0, shock)]
    at = int(0.002 * sr)
    for j, (hz, q) in enumerate(((7000, 1.5), (3500, 2.5), (1500, 5.0))):
        size = int(0.03 * sr)
        b = [rng.uniform(-1, 1) * (1 - i / size) for i in range(size)]
        b = _bp(b, hz * (1 - 0.7 * distance), q, sr)
        top = max(abs(v) for v in b) or 1.0
        parts.append((0.9 * (1 - 0.5 * distance) / (j + 1), at, [max(-1, min(1, 2.2 * v / top)) for v in b]))
        at += int(rng.uniform(0.005, 0.03) * sr)
    raw = _noise(n, rng)
    ball = []
    y = 0.0
    rise = 0.1 * sr
    for i in range(n):
        x = i / n
        hz = 40 + 100 * (1 - abs(2 * x - 1)) if x < 0.5 else 140 - 100 * (x - 0.5) * 2
        y += (1 - math.exp(-2 * math.pi * hz / sr)) * (raw[i] - y)
        lev = min(1.0, i / rise) * (1 - x) ** 4
        ball.append(max(-1.0, min(1.0, y * lev * 22)))
    parts.append((0.95, int(0.004 * sr), _hp(ball, 18, sr)))
    return _finish(_mix(n, *parts), sr, fade_ms=60, attack_ms=0.02)


def _doppler(t, speed, near=0.25):
    """Pitch ratio and gain of a source passing a listener at time t (0-1), closest at t=0.5.

    speed is the source speed over the speed of sound. The pitch falls fastest and the level peaks at the
    closest point (Loy, Musimathics vol. 1 sec. 7.12; book rule, checked only by the unit test).
    """
    x = (t - 0.5) * 2
    dist = math.hypot(x, near)
    return 1 / (1 + speed * x / dist), near / dist


def whoosh(sr, rng, seconds=0.8, lo=300.0, hi=4200.0, q=1.2, passby=0.0):
    """Filtered noise with a band sweeping up and back, loudest at the pass; passby=0.05-0.5 bends it like a passing source instead."""
    n = int(seconds * sr)
    x = _noise(n, rng)
    y1 = y2 = 0.0
    out = []
    mid = math.sqrt(lo * hi)
    for i in range(n):
        t = i / n
        shape = math.sin(math.pi * t) ** 2
        f = lo + (hi - lo) * shape
        if passby:
            ratio, gain = _doppler(t, float(passby))
            f, shape = min(hi, mid * ratio), gain * math.sin(math.pi * t) ** 0.5
        w = 2 * math.pi * f / sr
        al = math.sin(w) / (2 * q)
        y = (al * x[i] + 2 * math.cos(w) * y1 - (1 - al) * y2) / (1 + al)
        y2, y1 = y1, y
        out.append(y * shape)
    return _finish(out, sr, fade_ms=20, attack_ms=10)


def creak(sr, rng, seconds=1.2, hz=420.0):
    """Stick-slip: impulses with a shrinking gap, then a pitched pulse train, through a few wood modes."""
    n = int(seconds * sr)
    x = [0.0] * n
    t = 0.0
    gap = 0.05
    while t < seconds:
        i = int(t * sr)
        if i < n:
            x[i] = rng.uniform(0.5, 1.0) * rng.choice((-1, 1))
        prog = t / seconds
        gap = max(1.0 / hz, 0.05 * (1 - prog) ** 2 + 1.0 / hz) * rng.uniform(0.85, 1.15)
        t += gap
    parts = [(1.0, 0, _resonator(x, f, tt, sr)) for f, tt in ((hz, 0.03), (hz * 2.7, 0.02), (hz * 5.1, 0.012))]
    return _finish(_mix(n, *parts), sr, fade_ms=30, attack_ms=1)


def _retro(sr, rng, seconds, f0, f1, duty=0.5, vib=0.0, noise=False, punch=0.0, steps=None):
    n = int(seconds * sr)
    phase = 0.0
    hold = 0
    val = 0.0
    x = []
    for i in range(n):
        t = i / n
        f = f0 * (f1 / f0) ** t if steps is None else steps[min(len(steps) - 1, int(t * len(steps)))]
        if vib:
            f *= 1 + vib * math.sin(2 * math.pi * 14 * i / sr)
        phase += f / sr
        if noise:
            hold += 1
            if hold >= max(1, int(sr / max(f, 1) / 2)):
                val, hold = rng.choice((-1.0, 1.0)), 0
            s = val
        else:
            s = 1.0 if (phase % 1.0) < duty else -1.0
        env = min(1.0, (1 + punch * math.exp(-t * 20)) * (1 - t) ** 1.5)
        x.append(s * env)
    return _finish(_lp(x, 9000, sr), sr, fade_ms=3, attack_ms=0.3)


def retro(sr, rng, kind="coin"):
    """Chip-style sounds: kind coin, laser, jump, hit, explode, powerup, blip, select, hurt or teleport. Pick a seed for a new variation."""
    u = rng.uniform
    if kind == "coin":
        a = u(900, 1300)
        return _retro(sr, rng, u(0.22, 0.32), a, a, duty=0.5, steps=[a, a * u(1.3, 1.5)])
    if kind == "laser":
        return _retro(sr, rng, u(0.12, 0.28), u(1000, 2200), u(120, 300), duty=u(0.15, 0.5))
    if kind == "jump":
        return _retro(sr, rng, u(0.15, 0.28), u(180, 320), u(500, 900), duty=u(0.25, 0.5))
    if kind == "hit":
        return _retro(sr, rng, u(0.08, 0.18), u(1800, 3500), u(150, 400), noise=True, punch=0.5)
    if kind == "explode":
        return _retro(sr, rng, u(0.35, 0.7), u(1200, 2400), u(60, 140), noise=True, punch=0.8)
    if kind == "powerup":
        a = u(300, 500)
        return _retro(sr, rng, u(0.35, 0.55), a, a, duty=0.5, steps=[a * 2 ** (k / 12) for k in (0, 4, 7, 12, 16, 19)])
    if kind == "blip":
        a = u(500, 1200)
        return _retro(sr, rng, u(0.05, 0.09), a, a, duty=u(0.25, 0.5))
    if kind == "select":
        a = u(700, 1100)
        return _retro(sr, rng, u(0.08, 0.14), a, a, duty=0.5, steps=[a, a * 2 ** (u(5, 7) / 12)])
    if kind == "hurt":
        return _retro(sr, rng, u(0.15, 0.3), u(500, 900), u(90, 180), duty=u(0.4, 0.5), vib=u(0.04, 0.1), punch=0.6)
    if kind == "teleport":
        a = u(200, 400)
        return _retro(sr, rng, u(0.4, 0.7), a, a * u(6, 10), duty=0.5, vib=u(0.08, 0.15))
    raise ValueError("retro kind must be coin, laser, jump, hit, explode, powerup, blip, select, hurt or teleport")


def _chirp(sr, rng, size, out, start):
    """One surfacing bubble: a sine whose pitch rises on 1-(1-t)^4, level on a 6th-power decay (Farnell ch. 35)."""
    dur = max(0.008, 0.09 * size)
    f0 = 2000.0 * (1.15 - size) + 300.0 * rng.random()
    n = int(dur * sr)
    ph = 0.0
    amp = 0.1 + size
    for i in range(n):
        t = i / n
        ph += f0 * (1 + 1.5 * (1 - (1 - t) ** 4)) / sr
        j = start + i
        if j >= len(out):
            break
        out[j] += amp * math.sin(2 * math.pi * ph) * (1 - t) ** 6 * min(1.0, i / (0.002 * sr))


def bubbles(sr, rng, seconds=3.0, size=0.5, jitter=0.4, rate=12.0, keep=0.7):
    """Bubbles surfacing in water: pitch from size, Poisson gaps, some events dropped (after Farnell, Designing Sound ch. 35)."""
    n = int(seconds * sr)
    out = [0.0] * n
    t = rng.expovariate(rate)
    while t < seconds:
        if rng.random() < keep:
            s = min(1.0, max(0.05, size + rng.uniform(-jitter, jitter) * size))
            _chirp(sr, rng, s, out, int(t * sr))
        t += rng.expovariate(rate)
    return _finish(_hp(out, 300, sr), sr, fade_ms=20, attack_ms=1)


def rain(sr, rng, seconds=6.0, rate=900.0, surface="hard", bed=0.15, colour="white"):
    """Rain: Poisson-timed parabolic drop clicks (short ones higher), high-passed, over a quiet noise bed; surface=hard|water|mixed (after Farnell ch. 38)."""
    if surface not in ("hard", "water", "mixed"):
        raise ValueError("rain surface must be hard, water or mixed")
    n = int(seconds * sr)
    out = [0.0] * n
    t = rng.expovariate(rate)
    while t < seconds:
        start = int(t * sr)
        if surface == "hard" or (surface == "mixed" and rng.random() < 0.8):
            per = 0.0001 + 0.012 * rng.random() ** 2
            m = max(2, int(per * sr))
            amp = math.sqrt(per / 0.012) * rng.uniform(0.3, 1.0)
            for i in range(m):
                if start + i >= n:
                    break
                u = 2 * i / m - 1
                out[start + i] += amp * (1 - u * u)
        elif rng.random() < 0.05:
            _chirp(sr, rng, rng.uniform(0.05, 0.3), out, start)
        t += rng.expovariate(rate)
    drops = _hp(out, 900, sr)
    noise = _lp(_coloured(n, rng, colour), 2500, sr)
    return _finish(_mix(n, (1.0, 0, drops), (bed, 0, noise)), sr, fade_ms=200, attack_ms=200)


def motor(sr, rng, seconds=2.5, rpm=6000.0, poles=4, spinup=0.3, spindown=0.6, brush=0.05):
    """Small electric motor: torque pulses at rpm/60 x poles, brush noise, fast spin-up and linear spin-down (after Farnell ch. 44); brush above 0.08 trips the CLICK check on purpose."""
    n = int(seconds * sr)
    up, down = int(spinup * sr), int(spindown * sr)
    base = rpm / 60.0
    hiss = _bp(_noise(n, rng), 4000, 0.7, sr)
    ph, x = 0.0, []
    for i in range(n):
        if i < up:
            s = 1 - (1 - i / up) ** 6
        elif i > n - down:
            s = max(0.0, (n - i) / down)
        else:
            s = 1.0
        s *= 1 + 0.004 * math.sin(2 * math.pi * 3.1 * i / sr)
        ph += base * s / sr
        c = math.cos(2 * math.pi * ph * poles)
        pulse = 1 / (1 + 4 * (1 - c))
        click = math.sin(math.pi * (ph % 1.0)) ** 16
        x.append(s * (pulse + brush * click * hiss[i]))
    return _finish(_hp(x, 40, sr), sr, fade_ms=20, attack_ms=5)


def engine(sr, rng, seconds=3.0, rpm=900.0, rpm_to=None, cylinders=4, load=0.4, pipe=1.2):
    """Combustion engine, four-stroke: each cylinder fires once per two turns, so firings come at rpm/120 x cylinders; uneven cylinders give the lope, a resonant exhaust pipe and the block colour it (after Farnell ch. 45)."""
    cylinders = int(cylinders)
    if not 0 < seconds <= 60 or not 300 <= rpm <= 9000 or (rpm_to is not None and not 300 <= rpm_to <= 9000):
        raise ValueError("engine needs seconds in 0..60 and rpm and rpm_to in 300..9000")
    if not 1 <= cylinders <= 12 or not 0 <= load <= 1 or not 0.2 <= pipe <= 4:
        raise ValueError("engine needs cylinders 1..12, load 0..1 and pipe 0.2..4 m")
    n = int(seconds * sr)
    end = rpm if rpm_to is None else rpm_to
    gain = [rng.uniform(0.7, 1.0) for _ in range(cylinders)]  # no two cylinders burn alike: the half-order lope
    burn = _noise(n, rng)
    x = [0.0] * n
    cyc, nxt, k = 0.0, 0.0, 0
    for i in range(n):
        u = i / n
        r = rpm + (end - rpm) * u * u * (3 - 2 * u)
        cyc += r / 120.0 / sr  # one cycle is two crank turns
        if cyc < nxt:
            continue
        period = sr * 120.0 / r / cylinders
        at = i + int(rng.gauss(0, 0.012 * period))  # firing jitter
        w = max(4, int(0.45 * period))
        a = gain[k % cylinders] * rng.uniform(0.92, 1.0)
        for j in range(w):
            p = at + j
            if 0 <= p < n:
                s = j / w
                env = 4 * s * (1 - s)  # parabolic pressure pulse
                x[p] += a * env * (1 + 1.6 * load * burn[p] * (1 - s))
        k += 1
        nxt += 1.0 / cylinders
    d = max(2, int(2 * pipe / 500.0 * sr))  # pipe out and back at about 500 m/s in hot gas
    y, damp, a = [0.0] * n, 0.0, 1 - math.exp(-2 * math.pi * 2200 / sr)
    for i in range(n):
        back = y[i - d] if i >= d else 0.0
        damp += a * (back - damp)
        y[i] = x[i] + 0.62 * damp
    out = _mix(n, (0.7, 0, y), (0.5, 0, _bp(x, 170, 2.5, sr)), (0.25, 0, _bp(x, 560, 4.0, sr)))
    out = _lp(_lp(out, 900 + 3200 * load, sr), 900 + 3200 * load, sr)
    return _finish(_hp(out, 22, sr), sr, fade_ms=60, attack_ms=20)


def jet(sr, rng, seconds=4.0, throttle=0.8, throttle_to=None, spool=1.5, whine=0.5):
    """Jet engine: shaft speed trails the throttle by a slow spool lag; inharmonic blade-pass whine rises with it, a combustion roar opens and brightens with speed squared (after Farnell ch. 47)."""
    if not 0 < seconds <= 60 or not 0.05 <= throttle <= 1 or (throttle_to is not None and not 0.05 <= throttle_to <= 1):
        raise ValueError("jet needs seconds in 0..60 and throttle and throttle_to in 0.05..1")
    if not 0.05 <= spool <= 10 or not 0 <= whine <= 1:
        raise ValueError("jet needs spool 0.05..10 s and whine 0..1")
    n = int(seconds * sr)
    step = int(0.25 * n) if throttle_to is not None else n
    a = 1 - math.exp(-1.0 / (spool * sr))
    s, speed = throttle, []
    for i in range(n):
        s += a * ((throttle if i < step else throttle_to) - s)
        speed.append(s)
    out = [0.0] * n
    parts = ((1180, 0.55), (2470, 1.0), (2490, 0.5), (3610, 0.6), (4870, 0.4), (6230, 0.25))  # stage blade-pass at full speed
    wob = _lp(_noise(n, rng), 2.0, sr)
    for hz, lev in parts:
        ph = rng.random()
        for i in range(n):
            v = speed[i]
            ph += hz * v * (1 + 0.004 * wob[i]) / sr
            out[i] += whine * lev * 0.12 * v ** 1.3 * math.sin(2 * math.pi * ph)
    roar = _sweep_bp(_noise(n, rng), [140 + 2600 * v * v for v in speed], 0.6, sr)
    roar = _sweep_lp(roar, [500 + 9000 * v for v in speed], sr)
    rumble = _lp(_coloured(n, rng, "brown"), 120, sr)
    for i in range(n):
        v = speed[i]
        out[i] += (0.2 + v) ** 1.5 * roar[i] * 1.4 + 0.5 * v * rumble[i]
    return _finish(_hp(out, 25, sr), sr, fade_ms=150, attack_ms=60)


def cricket(sr, rng, seconds=4.0, carrier=4500.0, pulses=7, period=0.7, pulse_rate=58.0):
    """Field cricket: bursts of pulses near 4.5 kHz, pitch drooping 10%, two wings slightly apart (after Farnell ch. 50)."""
    n = int(seconds * sr)
    out = [0.0] * n
    burst = pulses / pulse_rate
    t = 0.0
    while t < seconds:
        start = int(t * sr)
        m = int(burst * sr)
        ph1 = ph2 = 0.0
        for i in range(m):
            j = start + i
            if j >= n:
                break
            u = i / m
            k = int(u * pulses)
            v = (u * pulses) - k
            env = (0.25 + 0.25 * k / max(1, pulses - 1)) * max(0.0, 1 - 4 * (v - 0.5) ** 2) if v < 1 else 0.0
            f = carrier * (1 - 0.1 * u)
            ph1 += (f - 100) / sr
            ph2 += (f + 100) / sr
            s = math.sin(2 * math.pi * ph1) + math.sin(2 * math.pi * ph2) + 0.3 * math.sin(4 * math.pi * ph1)
            out[j] += env * s
        t += period * rng.uniform(0.95, 1.05)
    return _finish(out, sr, fade_ms=20, attack_ms=1)


def pluck(sr, rng, hz=220.0, t60=0.8):
    """Plucked string (Karplus-Strong): a noise-filled delay line fed back through a two-point average; highs die first."""
    n = int(t60 * 1.6 * sr)
    damp = 10 ** (-3.0 / (t60 * float(hz)))
    size = max(2, int(round(sr / float(hz) - 0.5)))
    line = _noise(size, rng)
    mean = sum(line) / size
    line = [v - mean for v in line]  # a DC offset would never decay and would sit under the tail as a floor
    out = []
    for i in range(n):
        j = i % size
        v = line[j]
        out.append(v)
        line[j] = damp * 0.5 * (v + line[(i + 1) % size])
    return _finish(out, sr, attack_ms=2.0)


def granular(sr, rng, seconds=4.0, grain_ms=25.0, density=80.0, hz=1800.0, spread=0.6, q=4.0, colour="white"):
    """Texture bed from short noise grains with Gaussian envelopes at random times and pitches: grains of 5-60 ms stay anonymous, longer ones turn into gestures (Boulanger ed., Csound Book ch. 11)."""
    if not 5.0 <= grain_ms <= 60.0:
        raise ValueError("grain_ms must be 5 to 60; longer grains stop reading as texture")
    n = int(seconds * sr)
    g = max(8, int(grain_ms * sr / 1000))
    src = _coloured(n + g, rng, colour)
    out = [0.0] * (n + g)
    sigma = g / 6.0
    env = [math.exp(-0.5 * ((i - g / 2) / sigma) ** 2) for i in range(g)]
    t = rng.expovariate(density)
    while t < seconds:
        start = int(t * sr)
        f = hz * 2 ** rng.uniform(-spread, spread)
        grain = _bp(src[start:start + g], f, q, sr)
        a = rng.uniform(0.4, 1.0)
        for i in range(len(grain)):
            out[start + i] += a * env[i] * grain[i]
        t += rng.expovariate(density)
    return _finish(out[:n], sr, fade_ms=150, attack_ms=150)


def ir(sr, rng, seconds=1.2, decay=2.2, bright=9000.0, dark=600.0):
    """Reverb impulse response for `edit --op convolve --ir`: seeded noise under a power-law decay, through a one-pole low-pass whose cutoff falls from bright to dark over the tail."""
    n = max(2, int(seconds * sr))
    y, out = 0.0, []
    for i in range(n):
        f = i / n
        hz = bright * (dark / bright) ** f  # exponential fall: the air eats highs first
        a = 1 - math.exp(-2 * math.pi * min(hz, sr * 0.45) / sr)
        y += a * (rng.uniform(-1, 1) - y)
        out.append(y * (1 - f) ** decay)
    return _finish(out, sr, peak=0.7, fade_ms=4.0, attack_ms=0.2)


# harvestwright: open-water https://github.com/Leonxlnx/open-water tier - 2026-12-04
def _vnoise(x, salt):
    """Smooth value noise in 0..1, one random value per integer, smoothstep between."""
    i = math.floor(x)
    f = x - i
    u = f * f * (3 - 2 * f)
    h = lambda k: random.Random("%s:%d" % (salt, k)).random()
    return h(i) * (1 - u) + h(i + 1) * u


def sea(sr, rng, seconds=30.0, hs=2.0, tp=7.3, wind=10.0, foam=0.1):
    """Sea from a sea state: a brown wash gated by a swell at the peak period tp (s), whitecap hiss by foam (0..1), wind U10 (m/s)."""
    if not seconds > 0 or not tp > 0 or hs < 0 or wind < 0 or not 0 <= foam <= 1:
        raise ValueError("sea needs seconds > 0, tp > 0, hs >= 0, wind >= 0 and foam in 0..1")
    n = max(1, int(seconds * sr))
    wn = max(0.0, min(1.0, (wind - 2.0) / 23.0))
    salt = rng.random()
    step = max(1, sr // 200)  # control curves at 200 Hz, held between
    swell, hissgate = [], []
    for k in range(n // step + 2):
        t = k * step / sr
        warp = 3.0 * _vnoise(t / (tp * 3), salt)
        sw = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(2 * math.pi * t / tp + warp)) ** 2
        sw *= 0.6 + 0.6 * _vnoise(t / (tp * 4) + 11, salt)
        swell.append(sw)
        hissgate.append(0.4 + 0.9 * sw * _vnoise(t * 0.9 + 5, salt))
    brown = _hp(_coloured(n, rng, "brown"), 20, sr)
    cut = 260 + 900 * wn
    wash = _lp(_lp(brown, cut, sr), cut, sr)
    top = max(abs(v) for v in wash) or 1.0
    size = 0.7 + 0.15 * min(hs, 6.0)
    hiss = _hp(_hp(_noise(n, rng), 900, sr), 900, sr)
    hi = 1800 + 2600 * wn
    for _ in range(4):
        hiss = _lp(hiss, hi, sr)
    hl = (0.004 + 0.9 * math.sqrt(foam)) * 0.5
    air = _bp(_coloured(n, rng, "pink"), 320 + 700 * wn, 0.8, sr)
    al = (0.008 + 0.32 * wn ** 1.7) * 0.05
    out = []
    for i in range(n):
        k = i // step
        out.append(wash[i] / top * 0.4 * size * swell[k] + hiss[i] * hl * hissgate[k] + air[i] * al)
    return _finish(out, sr, fade_ms=500, attack_ms=500)


# harvestwright: claude-of-duty https://github.com/Leonxlnx/claude-of-duty tier A 2026-12-04
def gunshot(sr, rng, enclosure=0.3, distance=0.0, pitch=1.0):
    """Gunshot: a band-passed noise crack falling 2.4 to 0.7 kHz, a falling sine body, the action click 8 ms later, and a reflected tail whose length and density follow enclosure (0 open street, 1 small room); distance (0..1) takes the crack away first."""
    if not 0 <= enclosure <= 1 or not 0 <= distance <= 1 or not pitch > 0:
        raise ValueError("gunshot needs enclosure and distance in 0..1 and pitch > 0")
    tail_s = 0.45 + 1.55 * enclosure
    n = int((0.25 + tail_s) * sr)
    cn = int(0.09 * sr)  # crack: noise through a band-pass swept down, 0.6 ms rise, about 75 ms fall
    raw, crack = _noise(cn, rng), []
    for i in range(0, cn, 64):
        f = min(1.0, i / (0.06 * sr))
        hz = 2400 * pitch * (700 / 2400) ** f
        seg = _bp(raw[i:i + 64], hz, 0.9, sr)
        crack.extend(seg)
    crack = [v * min(1.0, i / (0.0006 * sr)) * math.exp(-i / (0.018 * sr)) for i, v in enumerate(crack)]
    bn, ph, body = int(0.2 * sr), 0.0, []
    for i in range(bn):  # body: the pressure wave as a sine falling 320 to 58 Hz
        t = i / sr
        ph += 2 * math.pi * max(58.0, 320 * pitch * (58 / (320 * pitch)) ** min(1.0, t / 0.11)) / sr
        body.append(math.sin(ph) * min(1.0, i / (0.001 * sr)) * math.exp(-t / 0.035))
    mech = _hp(_hp([v * math.exp(-i / (0.012 * sr)) for i, v in enumerate(_noise(int(0.07 * sr), rng))], 2600, sr), 2600, sr)
    tn = int(tail_s * sr)  # tail: denser and darker with enclosure; open air gets a late far-wall slap instead
    bright = 4200 - 2600 * enclosure
    tail, y = [], 0.0
    a = 1 - math.exp(-2 * math.pi * bright / sr)
    for i in range(tn):
        f = i / tn
        y += a * (rng.uniform(-1, 1) - y)
        tail.append(y * (1 - f) ** (2.6 - 1.2 * enclosure))
    top = max(abs(v) for v in tail) or 1.0
    tail = [v / top for v in tail]
    near = 1 - distance
    parts = [(0.9 * near ** 2, 0, crack), (0.7 * (0.4 + 0.6 * near), 0, _lp(body, 900 - 600 * distance, sr)),
             (0.18 * near, int(0.008 * sr), mech),
             (0.12 + 0.35 * enclosure + 0.2 * distance, int((0.004 + 0.012 * (1 - enclosure)) * sr), tail)]
    if enclosure < 0.5:
        parts.append((0.25 * (1 - 2 * enclosure), int(0.09 * sr), _lp(crack, 1200, sr)))
    return _finish(_mix(n, *parts), sr, fade_ms=40, attack_ms=0.05)


def impact(sr, rng, size=1.0, crack=0.5):
    """Body impact or melee hit: a sine thump gliding down toward 42 Hz, a triangle knock 380 to 120 Hz, a high-passed noise crack, and a low boom above size 0.8; bigger is deeper, longer and louder."""
    if not 0.3 <= size <= 2.5 or not 0 <= crack <= 1:
        raise ValueError("impact needs size in 0.3..2.5 and crack in 0..1")
    tail = 0.03 * size  # thump decay constant, s
    n = int((0.12 + 12 * tail) * sr)
    f0 = 150 / (0.6 + 0.4 * size)  # bigger starts lower
    ph, thump = 0.0, []
    for i in range(n):
        t = i / sr
        ph += 2 * math.pi * (42 + (f0 - 42) * math.exp(-t / 0.04)) / sr
        thump.append(math.sin(ph) * math.exp(-t / tail))
    kn, ph, knock = int(0.09 * sr), 0.0, []
    for i in range(kn):
        t = i / sr
        ph += (380 * (120 / 380) ** min(1.0, t / 0.06)) / sr
        knock.append((4 * abs(ph % 1 - 0.5) - 1) * math.exp(-t / 0.018))
    cn = int(0.05 * sr)
    burst = _hp(_hp([v * math.exp(-i / (0.009 * sr)) for i, v in enumerate(_noise(cn, rng))], 1700, sr), 1700, sr)
    parts = [(1.0, 0, thump), (0.45 / size ** 0.5, 0, knock), (0.5 * crack / size ** 0.5, 0, burst)]
    if size > 0.8:
        bn, ph, boom = int(12 * tail * sr), 0.0, []
        for i in range(bn):
            t = i / sr
            ph += 2 * math.pi * (30 + 32 * math.exp(-t / 0.08)) / sr
            boom.append(math.sin(ph) * min(1.0, i / (0.004 * sr)) * math.exp(-t / (1.6 * tail)))
        parts.append((0.6 * (size - 0.8), int(0.003 * sr), boom))
    return _finish(_mix(n, *parts), sr, peak=0.4 + 0.2 * size / 2.5, fade_ms=20, attack_ms=0.3)


def _powerlaw(rng, b=1.45, span=100.0):
    """One draw in 1/span..1 from a truncated power law p(E) ~ E^-b."""
    k = b - 1
    return (1 - rng.random() * (1 - span ** -k)) ** (-1 / k) / span


def shatter(sr, rng, material="glass", size=1.0, pieces=12, burst=1.0):
    """Something brittle breaking: a rupture burst, then each piece bouncing on its own shrinking pulse train; material as in modal, size 0.3-3 scales pitch and spread, pieces 1-60, burst 0-1.

    Breaking reads as several damped bounce trains at once, each with its own period and damping, where one
    train alone reads as a bounce (Warren and Verbrugge 1984, J. Exp. Psychol. HPP 10(5), 704-712). Piece
    energies follow a power law, exponent 1.45 over 20 dB (Houle and Sethna 1996 measured 1.3 to 1.6 on
    crumpling clicks; borrowed here for fragments). A smaller piece rings higher and shorter. pieces=1 is a bounce.
    """
    modes = MATERIALS.get(material)
    if not modes:
        raise ValueError("material must be one of " + ", ".join(sorted(MATERIALS)))
    pieces = int(pieces)
    if not 0.3 <= size <= 3 or not 1 <= pieces <= 60 or not 0 <= burst <= 1:
        raise ValueError("shatter needs size in 0.3..3, pieces in 1..60 and burst in 0..1")
    longest = max(t for _, t in modes)
    events = []
    if pieces > 1:  # the object itself, struck once before it comes apart
        events.append((0.9, 0, modal(sr, rng, material, hardness=0.9, size=size, seconds=min(0.5, longest * 3 * size + 0.05))))
    end = 0.0
    for _ in range(pieces):
        e = _powerlaw(rng) if pieces > 1 else 1.0
        psize = size * (0.22 + 0.6 * e ** (1 / 3.0))  # a piece's length goes with the cube root of its share
        ring_s = min(0.4, longest * psize + 0.02)  # a piece lying on the floor is damped: one T60 and no more
        ring = modal(sr, rng, material, hardness=0.85, size=psize, seconds=ring_s)
        amp = e ** 0.4
        t = rng.uniform(0.02, 0.22) * size ** 0.5 if pieces > 1 else 0.0  # the fall before its first landing
        gap = rng.uniform(0.05, 0.2) * (0.5 + 0.5 * e ** 0.25) * size ** 0.5
        rest = rng.uniform(0.45, 0.78)  # restitution: each bounce is this much shorter and softer
        while gap > 0.004 and amp > 0.01:
            events.append((amp, int(t * sr), ring))
            end = max(end, t + ring_s)
            t += gap * rng.uniform(0.94, 1.06)
            gap *= rest
            amp *= rest
    n = int((end + 0.02) * sr)
    if burst and pieces > 1:  # about 50 ms of bright noise as the rupture
        bn = int(0.05 * sr)
        crack = _hp([v * min(1.0, i / (0.001 * sr)) * math.exp(-i / (0.012 * sr)) for i, v in enumerate(_noise(bn, rng))], 2500 / size ** 0.5, sr)
        top = max(abs(v) for v in crack) or 1.0
        events.append((0.8 * burst / top, 0, crack))
    return _finish(_mix(n, *events), sr, fade_ms=10, attack_ms=0.05)


def swing(sr, rng, seconds=0.45, speed=30.0, thickness=0.008, length=0.9, wake=0.2):
    """A blade, bat or stick swung through air: its whistle sits at 0.2 x air speed / thickness; speed is the tip's peak in m/s, thickness and length in metres, wake 0-1 adds the rush.

    Air shed from a cylinder sings at f = St u / d (the aeolian tone). Eight points along the outer part each
    add that tone as narrow-band noise, a drag tone at 2f a tenth as strong and a weak 3f, with intensity
    rising as u^6; the wake is brown noise high-passed at f, rising as u^8 (Selfridge, Moffat and Reiss 2017,
    Applied Sciences 7(11), 1177, CC BY 3.0: equations only, written fresh). St follows Roshko's 1954 fit,
    0.198 (1 - 19.7 / Re), in place of the paper's table. The swing speeds up to the middle and back down,
    as in the paper. No Doppler, no panning: the listener stands at the pivot.
    """
    if not 0.1 <= seconds <= 3 or not 3 <= speed <= 80 or not 0.001 <= thickness <= 0.2 or not 0.2 <= length <= 2.5 or not 0 <= wake <= 1:
        raise ValueError("swing needs seconds 0.1..3, speed 3..80 m/s, thickness 0.001..0.2 m, length 0.2..2.5 m and wake 0..1")
    n = int(seconds * sr)
    arm = 0.35
    tip = length + arm
    step = min(7 * thickness, length / 8)
    hop = 8  # filter coefficients move every 8 samples
    nyq = sr * 0.45
    out = [0.0] * n

    def strouhal(u):
        re = 1.204 * u * thickness / 1.81e-5
        return max(0.05, 0.198 * (1 - 19.7 / re)) if re > 25 else 0.05, re

    for k in range(8):
        frac = (tip - k * step) / tip  # this point's share of the tip speed
        src = _noise(n, rng)
        st = [[0.0, 0.0, 0.0, 0.0] for _ in range(3)]  # x1, x2, y1, y2 per partial
        co = [None, None, None]
        for i in range(n):
            if i % hop == 0:
                u = max(0.5, speed * frac * (1 - abs(2 * i / n - 1)))
                s, re = strouhal(u)
                f = s * u / thickness
                pct = 4.624e-5 * re + 0.9797 if re <= 193260 else 1.27e-10 * re * re - 8.552e-5 * re + 16.5
                q = 100.0 / pct
                g = (u / speed) ** 3
                for j, (mult, lev) in enumerate(((1, 1.0), (2, 0.316), (3, 0.063))):
                    w = 2 * math.pi * min(f * mult, nyq) / sr
                    al = math.sin(w) / (2 * q)
                    co[j] = (al / (1 + al), 2 * math.cos(w) / (1 + al), (1 - al) / (1 + al), g * lev / math.sqrt(al))
            v = src[i]
            acc = 0.0
            for j in range(3):
                b0, a1, a2, lev = co[j]
                z = st[j]
                y = b0 * (v - z[1]) + a1 * z[2] - a2 * z[3]
                z[1], z[0], z[3], z[2] = z[0], v, z[2], y
                acc += lev * y
            out[i] += acc
    top = max(abs(v) for v in out) or 1.0
    out = [v / top for v in out]
    if wake:
        y = lp = 0.0
        rush = []
        for i in range(n):
            u = max(0.5, speed * (1 - abs(2 * i / n - 1)))
            s, _ = strouhal(u)
            y = 0.99 * y + rng.uniform(-1, 1)
            lp += (1 - math.exp(-2 * math.pi * min(s * u / thickness, nyq) / sr)) * (y - lp)
            rush.append((y - lp) * (u / speed) ** 4)
        top = max(abs(v) for v in rush) or 1.0
        out = [out[i] + wake * rush[i] / top for i in range(n)]
    top = max(abs(v) for v in out) or 1.0
    head = next((i for i, v in enumerate(out) if abs(v) > 0.012 * top), 0)  # u^6 leaves the start of the swing silent
    return _finish(out[max(0, head - int(0.005 * sr)):], sr, fade_ms=15, attack_ms=5)

def _surface_table(rng, points, rough):
    """Surface heights along a path, one point per 0.1 mm: smoothed noise, more fine grain as rough rises."""
    pole = 0.97 - 0.5 * rough
    y, out = 0.0, []
    for _ in range(points):
        y = pole * y + (1 - pole) * rng.uniform(-1, 1)
        out.append(y)
    top = max(abs(v) for v in out) or 1.0
    return [v / top for v in out]


def _read_surface(table, pos):
    """Linear interpolation of the table at fractional positions."""
    last = len(table) - 2
    out = []
    for p in pos:
        i = min(last, int(p))
        f = p - i
        out.append(table[i] + f * (table[i + 1] - table[i]))
    return out


def _body(exc, material, sr, rng, size=1.0, damp=1.0, tilt=0.0):
    """Ring an excitation through the material's modes (the MATERIALS table), each normalised and weighted down the series.

    tilt above 0 favours the high modes (a light contact barely moves the low ones)."""
    modes = MATERIALS.get(material)
    if not modes:
        raise ValueError("material must be one of " + ", ".join(sorted(MATERIALS)))
    parts = []
    for i, (f, t) in enumerate(modes):
        res = _resonator(exc, f / size * rng.uniform(0.985, 1.015), max(0.004, t * damp), sr)
        top = max(abs(v) for v in res) or 1.0
        parts.append((rng.uniform(0.6, 1.0) / (i + 1) ** 0.7 / top * (f / 1000.0) ** tilt, 0, res))
    return _mix(len(exc), *parts)


RUMBLE_CUT, RING_TILT, ROAR_GAIN, ROAR_LO, ROAR_HI = 0.8, 0.8, 30.0, 250.0, 1200.0  # tuned by ear, 2026-12-12


def rolling(sr, rng, material="wood", speed=0.5, radius=2.0, seconds=2.5, bumps=0.3):
    """A ball rolling on a surface: the ball rides the surface's peaks, and each change of slope taps the surface's modes.

    speed in m/s (0.05-3), radius in cm (0.3-10), bumps 0-1 adds grit the ball hops over. A faster roll is brighter
    and louder; a bigger ball skips more of the fine grain, so it is darker, and its rotation wobbles slower.
    After Rath and Rocchesso, "Continuous sonic feedback from a rolling ball", IEEE MultiMedia 12(2), 2005, and
    van den Doel, Kry and Pai, "FoleyAutomatic", SIGGRAPH 2001: written fresh from the published idea.
    """
    if not 0.05 <= speed <= 3.0 or not 0.3 <= radius <= 10.0 or not 0.0 <= bumps <= 1.0:
        raise ValueError("speed 0.05-3 m/s, radius 0.3-10 cm, bumps 0-1")
    n = int(seconds * sr)
    step = speed * 10000.0 / sr  # table points per sample
    table = _surface_table(rng, int(n * step) + 4, 0.6)
    for _ in range(int(bumps * speed * seconds * 40)):  # pebbles: short raised spots
        at, w = rng.randrange(len(table) - 40), rng.randint(3, 30)
        h = rng.uniform(1.0, 3.0)
        for k in range(w):
            table[at + k] += h * math.sin(math.pi * k / w)
    h = _read_surface(table, [i * step for i in range(n)])
    # the ball cannot reach into dips narrower than its contact: a running max over the contact width
    win = max(1, min(600, int(math.sqrt(radius / 100.0) * 0.004 * 10000.0 / step)))
    from collections import deque
    dq, path = deque(), []
    for i, v in enumerate(h):
        while dq and h[dq[-1]] <= v:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - win:
            dq.popleft()
        path.append(h[dq[0]])
    force = [0.0, 0.0] + [max(0.0, path[i] - 2 * path[i - 1] + path[i - 2]) for i in range(2, n)]
    rot = speed / (2 * math.pi * radius / 100.0)
    ecc = [1 + 0.35 * math.sin(2 * math.pi * rot * i / sr) for i in range(n)]
    exc = [f * e for f, e in zip(force, ecc)]
    # Hertz contact: a bigger ball stays in contact longer, so the force pulse is smoother and the sound darker
    contact = min(6000.0, 2400.0 / radius * (0.3 + 0.7 * speed ** 0.7))
    exc = _lp(_lp(exc, contact, sr), contact, sr)
    ring = _body(exc, material, sr, rng, size=1.0 + 0.15 * radius, damp=0.6,
                 tilt=RING_TILT * max(0.0, 1.0 - radius / 2.0) * max(0.0, 1.0 - (speed - 0.2) / 1.0))  # the floor rings lower under a heavy ball
    rumble = _lp(_lp(exc, (60 + 120 * speed) / math.sqrt(radius / 2.0), sr), 400, sr)
    gain = (0.4 + 0.6 * min(1.0, speed)) * (0.7 + 0.3 * min(1.0, radius / 4.0))
    # a light ball rolling slowly barely shakes the floor: less rumble, so it reads small (listen 2026-12-12)
    light = 1.0 - RUMBLE_CUT * max(0.0, 1.0 - radius / 2.0) * max(0.0, 1.0 - (speed - 0.2) / 1.0)
    # a heavy ball rolling fast roars in the low mids on top of the boom (listen 2026-12-12)
    roar_w = ROAR_GAIN * max(0.0, speed - 0.5) * max(0.0, (radius - 2.0) / 6.0)
    roar = _hp(_lp(_lp(exc, ROAR_HI, sr), ROAR_HI, sr), ROAR_LO, sr) if roar_w > 0 else [0.0] * n
    out = _mix(n, (1.0, 0, ring), (0.3 * speed, 0, _hp(exc, 1500, sr)),
               (light * (4.0 + 0.6 * radius) / (1.0 + 0.6 * speed), 0, rumble), (roar_w, 0, roar))
    fade = int(0.08 * sr)
    out = [v * gain * min(1.0, i / fade, (n - i) / fade) for i, v in enumerate(out)]
    return _finish(_hp(out, 40, sr), sr, peak=0.3 + 0.4 * min(1.0, speed), fade_ms=20)


def scrape(sr, rng, material="metal", speed=0.5, roughness=0.5, pressure=0.5, seconds=1.2):
    """One drag of an object across a surface: the surface's slope, read at the drag speed, drives its modes.

    The speed swells and falls over the stroke, so pitch and level follow it. speed in m/s at the peak (0.05-3),
    roughness 0-1 more fine grain, pressure 0-1 louder and more of the body. After van den Doel, Kry and Pai,
    "FoleyAutomatic", SIGGRAPH 2001 (scraping as a surface profile read at contact speed): written fresh.
    """
    if not 0.05 <= speed <= 3.0 or not 0.0 <= roughness <= 1.0 or not 0.0 <= pressure <= 1.0:
        raise ValueError("speed 0.05-3 m/s, roughness 0-1, pressure 0-1")
    n = int(seconds * sr)
    vel = [speed * math.sin(math.pi * (i + 0.5) / n) ** 0.6 for i in range(n)]
    pos, p = [], 0.0
    for v in vel:
        pos.append(p)
        p += v * 10000.0 / sr
    table = _surface_table(rng, int(p) + 4, roughness)
    h = _read_surface(table, pos)
    exc = [0.0] + [(h[i] - h[i - 1]) * sr / 10000.0 for i in range(1, n)]  # dh/dt = slope times speed
    ring = _body(exc, material, sr, rng, damp=0.3 + 0.5 * (1 - pressure))
    # the contact patch smooths the finest grain, so brightness rises with speed but saturates instead of turning to hiss
    direct = _lp(_hp(exc, 500, sr), min(3500.0, 1800.0 * math.sqrt(speed / 0.2)) * (0.6 + 0.8 * roughness), sr)
    out = _mix(n, (0.5 + 0.7 * pressure, 0, ring), (0.45, 0, direct))
    return _finish(out, sr, peak=0.3 + 0.4 * pressure, fade_ms=15)


CHALK = ((1650.0, 0.03), (3900.0, 0.02), (5300.0, 0.015))  # contact point modes: (Hz, decay s), first strongest


def squeal(sr, rng, kind="hinge", speed=0.3, pressure=0.5, seconds=None):
    """Friction squeal. kind hinge (slips that slide, halve and tick), brake (a cry over the wheel), glass (a wet finger
    on a rim) or chalk. speed in m/s (0.02-1), pressure 0-1. seconds: by kind, 1.2 to 3.5.

    hinge, brake and glass are in sfx_squeal.py. chalk is a contact dragged at speed under pressure that sticks and
    slips and drives the body's modes: friction weakens as the slip speed rises (static above kinetic), which feeds
    energy into them. After McIntyre, Schumacher and Woodhouse, "On the oscillations of musical instruments", JASA
    74(5), 1983, and Avanzini, Serafin and Rocchesso, "Interactive simulation of rigid body interaction with
    friction-induced sound generation", IEEE TSAP 13(5), 2005: written fresh from the published idea.
    """
    import sfx_squeal  # it uses this module
    if kind != "chalk" and kind not in sfx_squeal.KINDS:
        raise ValueError("kind must be one of " + ", ".join(sorted([*sfx_squeal.KINDS, "chalk"])))
    if not 0.02 <= speed <= 1.0 or not 0.0 <= pressure <= 1.0:
        raise ValueError("speed 0.02-1 m/s, pressure 0-1")
    if seconds is not None and not 0.2 <= seconds <= 60:
        raise ValueError("seconds 0.2-60")
    if kind != "chalk":
        make, usual = sfx_squeal.KINDS[kind]
        return make(sr, rng, speed, pressure, usual if seconds is None else seconds)
    modes, seconds = CHALK, 1.2 if seconds is None else seconds
    over = 4
    n = int(seconds * sr)
    dt = 1.0 / (sr * over)
    ms = [(2 * math.pi * f * rng.uniform(0.98, 1.02), 1.0 / max(0.005, t), 1.0 / (i + 1)) for i, (f, t) in enumerate(modes)]
    q = [0.0] * len(ms)
    v = [0.0] * len(ms)
    fn = 0.2 + 1.8 * pressure  # normal force
    mus, mud, vs = 0.8, 0.3, 0.05 * (0.5 + rng.random())
    kin = sum(g * w * 0.5 for w, d, g in ms) * dt  # contact velocity change per unit force per step
    out = []
    for i in range(n):
        vb = speed * math.sin(math.pi * (i + 0.5) / n) ** 0.5
        acc = 0.0
        for _ in range(over):
            for k, (w, d, g) in enumerate(ms):  # free motion first
                v[k] += (-w * w * q[k] - d * v[k]) * dt
            rel = vb - sum(v)
            need = rel / kin  # the force that would make the contact stick this step
            cap = fn * mus * (1 + 0.1 * (rng.random() - 0.5))
            if abs(need) <= cap:
                force = need
            else:
                force = math.copysign(fn * (mud + (mus - mud) * math.exp(-abs(rel) / vs)), rel)
            for k, (w, d, g) in enumerate(ms):
                v[k] += g * force * w * 0.5 * dt
                q[k] += v[k] * dt
            acc += sum(v)
        out.append(acc / over)
    return _finish(_hp(out, 80, sr), sr, peak=0.3 + 0.3 * pressure, fade_ms=20)


# harvestwright: earshot-motion-recipes https://github.com/Leonxlnx/earshot tier - 2026-12-13
# Motion-design moves (riser, downlifter, sub drop), written fresh from our notes on their anatomy; no earshot code or
# preset numbers. Every parameter below is our own starting point.
def _sweep_bp(x, centres, q, sr):
    """Band-pass with a centre that moves per sample (RBJ constant peak gain, recomputed each sample)."""
    y1 = y2 = 0.0
    out = []
    for v, f in zip(x, centres):
        w = 2 * math.pi * min(f, sr * 0.45) / sr
        al = math.sin(w) / (2 * q)
        y = (al * v + 2 * math.cos(w) * y1 - (1 - al) * y2) / (1 + al)
        y2, y1 = y1, y
        out.append(y)
    return out


def _sweep_lp(x, cuts, sr, poles=2):
    """One-pole low-pass, repeated, with a cutoff that moves per sample."""
    for _ in range(poles):
        y, out = 0.0, []
        for v, f in zip(x, cuts):
            y += (1 - math.exp(-2 * math.pi * f / sr)) * (v - y)
            out.append(y)
        x = out
    return x


def _shepard(sr, n, base, rise, octaves=6):
    """Octave-spaced sines under a bell over log frequency; `rise` (octaves climbed by each sample) can climb forever."""
    out = [0.0] * n
    for k in range(octaves):
        ph = 0.0
        for i in range(n):
            pos = (k + rise[i]) % octaves
            w = math.exp(-0.5 * ((pos - octaves / 2) / (octaves / 5)) ** 2)
            ph += 2 * math.pi * base * 2 ** pos / sr
            out[i] += w * math.sin(ph)
    top = max(abs(v) for v in out) or 1.0
    return [v / top for v in out]


def riser(sr, rng, seconds=2.0, curve=3.0, shepard=0.0, lo=200.0, hi=8000.0, base=110.0, semitones=12.0):
    """Build-up into a hit: noise band opening lo to hi, saw gliding up, tremolo speeding 1 to 8 Hz, level -20 to 0 dB on x^(curve/2), the rest on an accelerating x^curve."""
    if not seconds > 0:
        raise ValueError("seconds must be above 0, got %g" % seconds)
    n = max(1, int(seconds * sr))
    acc = [(i / n) ** max(0.5, curve) for i in range(n)]
    cs = [lo * (hi / lo) ** a for a in acc]
    noise = _sweep_bp(_sweep_bp(_noise(n, rng), cs, 1.4, sr), cs, 1.4, sr)  # two passes: steep skirts keep the start dark
    nt = max(abs(v) for v in noise) or 1.0
    if shepard:
        tone = _shepard(sr, n, base / 4, [a * semitones / 12 for a in acc])
    else:
        tone, ph = [], 0.0
        for a in acc:
            ph = (ph + base * 2 ** (a * semitones / 12) / sr) % 1.0
            tone.append(2 * ph - 1)
    tone = _sweep_lp(tone, [400.0 * 20 ** a for a in acc], sr)  # the tone opens with the noise
    out, tp = [], 0.0
    for i, a in enumerate(acc):
        tp += 2 * math.pi * (1 + 7 * a) / sr
        trem = 1 - 0.35 * a * (0.5 + 0.5 * math.sin(tp))
        # level rides a gentler curve than the filter: on x^3 alone the first half barely moves and reads flat
        g = 10 ** ((-20 + 20 * (i / n) ** max(1.0, curve / 2)) / 20)
        out.append(g * trem * (0.65 * noise[i] / nt + 0.35 * tone[i]))
    return _finish(out, sr, fade_ms=4, attack_ms=30)


def downlifter(sr, rng, seconds=1.5, curve=3.0, lo=200.0, hi=8000.0, base=220.0, semitones=12.0, decay=4.0):
    """Fall after a hit: the riser mirrored on (1-x)^curve, so most change comes first; filter closes, pitch falls, level decays."""
    if not seconds > 0:
        raise ValueError("seconds must be above 0, got %g" % seconds)
    n = max(1, int(seconds * sr))
    g = [(1 - i / n) ** max(0.5, curve) for i in range(n)]
    cs = [lo * (hi / lo) ** v for v in g]
    noise = _sweep_bp(_sweep_bp(_noise(n, rng), cs, 1.4, sr), cs, 1.4, sr)
    nt = max(abs(v) for v in noise) or 1.0
    tone, ph = [], 0.0
    for v in g:
        ph = (ph + base * 2 ** ((v - 1) * semitones / 12) / sr) % 1.0
        tone.append(2 * ph - 1)
    tone = _sweep_lp(tone, [400.0 * 20 ** v for v in g], sr)
    out = []
    for i, v in enumerate(g):
        lvl = 10 ** ((-24 * (1 - v)) / 20) * math.exp(-decay * i / n)
        out.append(lvl * (0.65 * noise[i] / nt + 0.35 * tone[i]))
    return _finish(out, sr, fade_ms=30, attack_ms=3)


def subdrop(sr, rng, seconds=1.2, from_hz=90.0, to_hz=30.0, harmonic=0.25, decay=2.5):
    """Sub drop: a sine gliding from_hz down to to_hz, a soft 2nd harmonic so small speakers hear it, a closing low-pass and a decay."""
    if not seconds > 0:
        raise ValueError("seconds must be above 0, got %g" % seconds)
    n = max(1, int(seconds * sr))
    out, ph, y = [], 0.0, 0.0
    for i in range(n):
        t = i / n
        f = from_hz * (to_hz / from_hz) ** (t ** 0.6)
        ph += 2 * math.pi * f / sr
        v = math.sin(ph) + harmonic * (1 - 0.7 * t) * math.sin(2 * ph)
        cut = 400.0 * (80.0 / 400.0) ** t
        y += (1 - math.exp(-2 * math.pi * cut / sr)) * (v - y)
        out.append(y * math.exp(-decay * t))
    return _finish(out, sr, fade_ms=20, attack_ms=4)


# Drum kit and struck metal, written fresh from notes on Gordon Reid's Synth Secrets percussion parts
# (Sound on Sound, 2001-2002: timpani, bass drum, snare, cymbals, bells, cowbells and claves). No patch is ported.
DRUMS = ("kick", "tom", "snare", "hat", "openhat", "cymbal", "cowbell", "clave", "bell", "timpani")
_DRUM_HZ = {"kick": 55.0, "tom": 110.0, "snare": 180.0, "cowbell": 587.0, "clave": 2500.0, "bell": 440.0, "timpani": 150.0}


def _decaying(n, sr, tau):
    return [math.exp(-i / (tau * sr)) for i in range(n)]


def _blep(t, dt):
    """Polynomial correction near a square's jump, so its edges do not alias into clicks."""
    if t < dt:
        t /= dt
        return t + t - t * t - 1.0
    if t > 1.0 - dt:
        t = (t - 1.0) / dt
        return t * t + t + t + 1.0
    return 0.0


def _metal(n, sr, rng):
    """A dense inharmonic fog: three pairs of square waves, a narrow pulse swinging each carrier's frequency hard (FM)."""
    out = [0.0] * n
    for fm, fc in ((1000.0, 2500.0), (1370.0, 3110.0), (1710.0, 4230.0)):
        fm, fc = fm * rng.uniform(0.98, 1.02), fc * rng.uniform(0.98, 1.02)
        pm, pc = rng.random(), rng.random()
        for i in range(n):
            pm = (pm + fm / sr) % 1.0
            dt = min(0.5, fc * (1.0 + (0.85 if pm < 0.3 else -0.85)) / sr)
            pc = (pc + dt) % 1.0
            out[i] += (1.0 if pc < 0.5 else -1.0) + _blep(pc, dt) - _blep((pc + 0.5) % 1.0, dt)
    return out


def _square(n, sr, hz):
    """Band-limited square: odd harmonics up to Nyquist."""
    out = [0.0] * n
    k = 1
    while hz * k < sr * 0.45:
        w = 2 * math.pi * hz * k / sr
        for i in range(n):
            out[i] += math.sin(w * i) / k
        k += 2
    return out


def drum(sr, rng, kind="kick", hz=None, decay=1.0, velocity=0.7):
    """Drum kit and struck metal from analogue-synth recipes: kick, tom, snare, hat, openhat, cymbal, cowbell, clave, bell, timpani.

    kick and tom: a near-sine whose pitch falls with the amplitude (tension grows with the square of the
    displacement), a short mid-frequency FM cluster and a beater click. snare: two shell tones at hz and 1.83 x hz
    that die fast, plus noise in two bands; a harder hit is noisier. hat, openhat and cymbal: square waves in FM
    pairs through high-pass filters; the cymbal's energy climbs the spectrum for 0.2 s before it decays. cowbell: two
    tones 1:1.44 through a band-pass at 2.64 kHz with a sharp first decay and a slower tail. clave: a pinged
    resonance. bell: stretched partials over an implied pitch hz, near-twin pairs that beat, a short atonal
    strike and a hum an octave below that outlasts the rest. timpani: sines at 1, 1.5, 1.99 and 2.44 x hz with the
    principal dying first, a 0.63 x hz mode that dies fast, and a ring-modulated strike high-passed above hz; velocity
    sets only the level. hz is the pitch (kick 55, tom 110, snare 180, cowbell 587, clave 2500, bell 440, timpani 150;
    ignored by the metal kinds); decay scales every time; velocity 0-1.
    """
    if kind not in DRUMS:
        raise ValueError("kind must be one of " + ", ".join(DRUMS))
    hz = float(hz if hz is not None else _DRUM_HZ.get(kind, 0.0))
    if not 0.2 <= decay <= 4 or not 0 <= velocity <= 1 or (kind in _DRUM_HZ and not 20 <= hz <= 8000):
        raise ValueError("drum needs decay 0.2..4, velocity 0..1 and hz 20..8000")
    v = velocity
    if kind in ("kick", "tom"):
        tau = (0.12 if kind == "kick" else 0.16) * decay
        n = int((7 * tau + 0.05) * sr)
        bend = (0.1 + 0.3 * v * v) if kind == "kick" else (0.05 + 0.2 * v * v)
        env = _decaying(n, sr, tau)
        body, ph = [0.0] * n, 0.0
        for i in range(n):
            ph += 2 * math.pi * hz * (1 + bend * env[i] * env[i]) / sr
            body[i] = (math.sin(ph) + 0.11 * math.sin(3 * ph)) * env[i]
        m = int(0.15 * sr)
        mid, pm, pc = [0.0] * m, 0.0, 0.0
        for i in range(m):  # dense partials between 250 Hz and 1 kHz, gone in tens of ms
            pm += hz * 2.9 / sr
            pc += hz * 7.3 * (1 + 2.5 * math.sin(2 * math.pi * pm)) / sr
            mid[i] = math.sin(2 * math.pi * pc) * math.exp(-i / (0.025 * sr))
        mid = _bp(_hp(mid, 250, sr), 500, 0.7, sr)
        click = [w * math.exp(-i / (0.003 * sr)) for i, w in enumerate(_noise(int(0.03 * sr), rng))]
        click = _lp(click, 2500 + 6000 * v, sr)
        out = _mix(n, (1.0, 0, body), ((0.25 if kind == "kick" else 0.45) * (0.4 + v), 0, mid), (0.5 * v, 0, click))
        return _finish(_hp(out, 15, sr), sr, fade_ms=10, attack_ms=0.3)  # no DC left to sit under the tail
    if kind == "snare":
        n = int(0.6 * decay * sr + 0.05 * sr)
        out = [0.0] * n
        for f, tau, a in ((hz, 0.09, 1.0), (hz * 330.0 / 180.0, 0.06, 0.6)):
            for i in range(n):
                out[i] += a * math.sin(2 * math.pi * f * i / sr) * math.exp(-i / (tau * decay * sr))
        noise = _lp(_noise(n, rng), 9000, sr)
        wires = _hp(_hp(noise, 2500, sr), 2500, sr)
        hiss = 0.3 + 1.4 * v
        for i in range(n):
            out[i] += hiss * (1.4 * wires[i] * math.exp(-i / (0.12 * decay * sr)) + 0.6 * noise[i] * math.exp(-i / (0.04 * decay * sr)))
        return _finish(out, sr, fade_ms=10, attack_ms=1.0)
    if kind in ("hat", "openhat"):
        tau = (0.025 if kind == "hat" else 0.2) * decay
        n = int((6 * tau + 0.02) * sr)
        x = _metal(n, sr, rng)
        for _ in range(4):  # the cut follows the rate, so the hat sits above white noise at 22.05, 44.1 and 48 kHz alike
            x = _hp(x, max(6000.0, 0.3 * sr), sr)
        top = max(abs(a) for a in x) or 1.0
        x = [a / top for a in x]
        tick = _bp(_noise(int(0.02 * sr), rng), 3500, 1.5, sr)
        env = _decaying(n, sr, tau)
        out = _mix(n, (1.0, 0, [a * b for a, b in zip(x, env)]), (0.3 * v, 0, [w * math.exp(-i / (0.002 * sr)) for i, w in enumerate(tick)]))
        return _finish(out, sr, fade_ms=5, attack_ms=2.0)
    if kind == "cymbal":
        n = int((0.2 + 1.45 * decay) * sr)  # the 0.2 s rise, then a tail that scales with decay
        x = _metal(n, sr, rng)
        rise = int(0.2 * sr)
        ping = _sweep_bp(x, [1000 + 3000 * max(0.0, 1 - i / rise) for i in range(n)], 1.5, sr)
        cuts = [2640 + 5400 * (i / rise if i < rise else max(0.0, 1 - (i - rise) / (3.7 * decay * sr))) for i in range(n)]
        lows = _sweep_lp(x, cuts, sr)
        # the darkening waits for the 0.2 s rise, so a short cymbal still blooms before it dies
        tail = _sweep_lp([a - b for a, b in zip(x, lows)], [3000 + 13000 * math.exp(-max(0, i - rise) / (0.5 * decay * sr)) for i in range(n)], sr)
        out = [0.0] * n
        for i in range(n):  # the highs die first, so the end is darker than the bloom
            tail[i] *= math.exp(-max(0, i - rise) / (0.4 * decay * sr))
            out[i] = (0.5 + v) * ping[i] * math.exp(-i / (0.05 * sr)) + 0.5 * tail[i]
        return _finish(out, sr, fade_ms=150 * decay, attack_ms=1.0)
    if kind == "cowbell":
        n = int(0.7 * decay * sr)
        x = [a + b for a, b in zip(_square(n, sr, hz), _square(n, sr, hz * 1.44))]
        x = _mix(n, (1.0, 0, _bp(x, 2640, 1.2, sr)), (0.35, 0, x))
        out = [s * (0.75 * math.exp(-i / (0.008 * sr)) + 0.25 * math.exp(-i / (0.12 * decay * sr))) for i, s in enumerate(x)]
        return _finish(out, sr, fade_ms=10, attack_ms=2.0)
    if kind == "clave":
        n = int(0.2 * sr)
        # a softer hit is a longer contact, but never a full period, or a high clave turns into a low thump
        w = max(1, min(int((1.2 - v) * 0.0008 * sr), int(0.5 * sr / hz)))
        exc = [math.sin(math.pi * (i + 0.5) / w) ** 2 for i in range(w)] + [0.0] * (n - w)
        return _finish(_resonator(exc, hz, 0.06 * decay, sr), sr, fade_ms=5, attack_ms=0.1)
    if kind == "timpani":
        # the kettle's air pulls the radial modes onto a near-harmonic series over the principal (the 1,1 mode);
        # the principal dies first, so the end of a long note can sound a fifth or an octave higher
        taus = [1.5 * decay * r for r in (0.45, 0.73, 0.91, 0.84)]
        n = int((5 * max(taus) + 0.05) * sr)
        out = [0.0] * n
        for r, a, tau in zip((1.0, 1.5, 1.99, 2.44), (1.0, 0.8, 0.6, 0.2), taus):
            if hz * r >= sr * 0.45:
                break
            w, k = 2 * math.pi * hz * r / sr, math.exp(-1 / (tau * sr))
            g = a
            for i in range(n):
                out[i] += g * math.sin(w * i)
                g *= k
        w, g, k = 2 * math.pi * hz * 0.63 / sr, 0.3, math.exp(-1 / (0.06 * decay * sr))
        for i in range(int(0.5 * decay * sr)):  # the 0,1 mode under the principal: circular, so it radiates and dies fast
            out[i] += g * math.sin(w * i)
            g *= k
        # the strike: dense enharmonic partials from two sawtooths multiplied (ring modulation), high-passed so
        # almost nothing sits below the principal, gone in tens of ms
        m = int(0.3 * sr)
        saws = []
        for f in (hz * 2.9, hz * 2.523):  # 100 : 87, placed above the series so the cluster sits over it
            s, ph = [0.0] * m, 2 * math.pi * rng.random()
            k = 1
            while f * k < min(2500.0, sr * 0.11):  # summed harmonics, the product under 5 kHz, so no edge clicks
                w = 2 * math.pi * f * k / sr
                for i in range(m):
                    s[i] += math.sin(w * i + k * ph) / k
                k += 1
            saws.append(s)
        ring = [a * b for a, b in zip(*saws)]
        for _ in range(3):
            ring = _hp(ring, 1.2 * hz, sr)
        ring = _lp(_lp(ring, 3000.0, sr), 3000.0, sr)  # where both saws jump together the product spikes; round it off
        top = max(abs(a) for a in ring) or 1.0
        for i in range(m):
            out[i] += 2.5 * ring[i] / top * math.exp(-i / (0.035 * sr))
        top = max(abs(a) for a in out)
        end = next(i for i in range(n - 1, -1, -1) if abs(out[i]) > 0.0063 * top)
        out = out[:end + int(0.01 * sr)]  # stop near -44 dB; a 0.4 s fade takes it to zero
        # the cavity holds the pitch, so a harder hit is only louder (velocity sets the level, not the timbre)
        return _finish(out, sr, peak=0.7 * (0.25 + 0.75 * v), fade_ms=400, attack_ms=1.0)
    # bell: three phases, an atonal strike, a stretched near-harmonic body that warbles, a hum that lingers
    n = int(5.3 * decay * sr)
    out = [0.0] * n
    for k, (r, a) in enumerate(((2.0, 1.0), (3.0, 0.8), (4.0, 0.7), (5.05, 0.4), (6.12, 0.3), (8.3, 0.2))):
        f = hz * r
        if f >= sr * 0.45:
            break
        beat = rng.uniform(0.6, 1.6)
        tau = 1.4 * decay / (1 + 0.45 * k)
        w1, w2 = 2 * math.pi * f / sr, 2 * math.pi * (f + beat) / sr
        for i in range(n):
            out[i] += a * 0.5 * (math.sin(w1 * i) + math.sin(w2 * i)) * math.exp(-i / (tau * sr))
    m = int(0.25 * sr)
    for i in range(m):  # the strike: two-operator FM, gone in a few tens of ms
        t = i / sr
        out[i] += 0.6 * (0.4 + v) * math.sin(2 * math.pi * hz * 5.43 * t + 4 * math.sin(2 * math.pi * hz * 7.11 * t)) * math.exp(-t / 0.03)
    # hum: two sines an octave apart, a little off, slow in; the lower outlives the body (1.4) and carries the end
    for f, tau in ((hz / 2, 2.8), (hz * 1.003, 1.2)):
        w = 2 * math.pi * f / sr
        for i in range(n):
            t = i / sr
            out[i] += 0.3 * math.sin(w * i) * (1 - math.exp(-t / 0.3)) * math.exp(-t / (tau * decay))
    return _finish(out, sr, fade_ms=700 * decay, attack_ms=1.0)  # a long fade: the hum dies away
# harvestwright: tsugi-procedural-foley https://tsugi-studio.com/blog/2022/05/24/procedural-foley-sound-design-1/ tier - 2026-12-15
# Kitchen foley (cloth, room tone, chopping), written fresh from our notes on Tsugi's two-part GameSynth breakdown
# (prose read only; their patch files were not opened). Every number below is our own starting point.
def _smooth_curve(n, rate, sr, rng):
    """A smooth random curve in 0..1: one random knot every 1/rate s, smoothstep between (value noise)."""
    knots = [rng.random() for _ in range(int(n * rate / sr) + 3)]
    out = []
    for i in range(n):
        x = i * rate / sr
        k = int(x)
        f = x - k
        u = f * f * (3 - 2 * f)
        out.append(knots[k] * (1 - u) + knots[k + 1] * u)
    return out


def _rms_norm(x):
    r = math.sqrt(sum(v * v for v in x) / max(1, len(x))) or 1.0
    return [v / r for v in x]


def cloth(sr, rng, seconds=2.0, speed=2.0, weight=0.5):
    """Cloth movement: three narrow noise bands under a train of soft swells (one per movement, with rests between) and a smooth random flutter; speed is movements a second (0.2-12), weight 0-1 lowers and darkens the bands."""
    if not 0.2 <= seconds <= 60:
        raise ValueError("seconds must be 0.2 to 60")
    if not 0.2 <= speed <= 12:
        raise ValueError("speed must be 0.2 to 12 movements a second")
    if not 0 <= weight <= 1:
        raise ValueError("weight must be 0 to 1")
    moves, k = [], 0
    while True:  # (start, length, level) per movement; each fills about 60% of its slot, the rest is a pause
        t0 = (k + 0.15 + rng.uniform(-0.1, 0.1)) / speed
        if t0 >= seconds and moves:
            break
        moves.append((int(t0 * sr), int(rng.uniform(0.45, 0.75) / speed * sr), rng.uniform(0.4, 1.0)))
        k += 1
    # the take is never shorter than its first movement, so a slow cloth at the default length still finishes one
    n = max(int(seconds * sr), moves[0][0] + moves[0][1] + int(0.03 * sr))
    w = _noise(n, rng)
    top = min(6500.0 * 0.5 ** (1.5 * weight), sr * 0.4)  # silk near 6.5 kHz, a heavy coat near 2.3 kHz
    body = _mix(n, *[(g, 0, _bp(w, top * r, 5.0, sr)) for g, r in ((0.6, 0.25), (1.0, 0.5), (0.7, 0.85))])
    swell = [0.0] * n
    for s0, m, a in moves:
        m = min(m, n - s0)  # a later movement cut by the end is shaped to fit, so it still comes to rest
        for i in range(m):
            swell[s0 + i] += a * math.sin(math.pi * i / m) ** 2
    flutter = _smooth_curve(n, 4.0 * speed, sr, rng)  # the fabric's own catch and release inside a movement
    out = [v * s * (0.55 + 0.45 * f) for v, s, f in zip(body, swell, flutter)]
    return _finish(out, sr, fade_ms=20, attack_ms=5)


def roomtone(sr, rng, seconds=10.0, fan=0.4, hum=0.3, hum_hz=100.0):
    """Indoor air bed: a pink rumble low-passed at 1.2-2.2 kHz, two narrow fan bands in the low mids drifting slowly, and a beating motor hum; fan 0-1 opens the rumble, widens the bands and speeds the fan."""
    if not 1 <= seconds <= 300:
        raise ValueError("seconds must be 1 to 300")
    if not (0 <= fan <= 1 and 0 <= hum <= 1):
        raise ValueError("fan and hum must be 0 to 1")
    if not 30 <= hum_hz <= 400:
        raise ValueError("hum_hz must be 30 to 400")
    n = int(seconds * sr)
    cut = 1200.0 + 1000.0 * fan
    rumble = _rms_norm(_lp(_lp(_coloured(n, rng, "pink"), cut, sr), cut, sr))
    spin = 0.8 + 0.4 * fan  # a harder-working fan turns faster: bands and hum move up together
    q = 14.0 - 10.0 * fan  # wider bands as the fan works harder
    bands = []
    for base, rate in ((260.0, 0.13), (470.0, 0.21)):
        ph = rng.uniform(0, 2 * math.pi)
        centres = [base * spin * (1 + 0.03 * math.sin(2 * math.pi * rate * i / sr + ph)) for i in range(n)]
        bands.append(_rms_norm(_sweep_bp(_noise(n, rng), centres, q, sr)))
    f0 = hum_hz * spin
    tone = [0.0] * n
    for k, g in ((1, 1.0), (2, 0.5), (3, 0.25)):  # each partial as a pair 0.3 Hz apart: a slow beat in place of a chorus
        for d in (-0.15, 0.15):
            p0 = rng.uniform(0, 2 * math.pi)
            step = 2 * math.pi * (k * f0 + d) / sr
            for i in range(n):
                tone[i] += g * math.sin(p0 + step * i)
    tone = _rms_norm(tone)
    fb = 0.4 + 0.6 * fan
    mix = [r + fb * (a + b) * 0.7 + hum * 1.5 * t for r, a, b, t in zip(rumble, bands[0], bands[1], tone)]
    return _finish(_lp(mix, 5000, sr), sr, fade_ms=150, attack_ms=150)


WOOD_BOARD = ((190.0, 0.07), (450.0, 0.05), (920.0, 0.03))  # (Hz, t60 s): a chopping board's low and mid knock


def chop(sr, rng, cuts=4, interval=0.4, crunch=0.7, board=0.6):
    """Knife cuts on a board: a short saturated crunch of noise grains, high-passed, then a wood knock 30 ms later so the two do not mask; each cut varies about 15% in length and level."""
    cuts = int(cuts)
    if not 1 <= cuts <= 64:
        raise ValueError("cuts must be 1 to 64")
    if not 0.12 <= interval <= 3:
        raise ValueError("interval must be 0.12 to 3 s")
    if not (0 <= crunch <= 1 and 0 <= board <= 1) or crunch + board == 0:
        raise ValueError("crunch and board must be 0 to 1, not both 0")
    n = int(((cuts - 1) * interval + 0.45) * sr)
    out = [0.0] * n
    for k in range(cuts):
        start = int((0.01 + k * interval + (rng.uniform(-0.08, 0.08) * interval if k else 0.0)) * sr)
        m = int(0.1 * (1 + rng.uniform(-0.15, 0.15)) * sr)  # about 0.1 s of blade through the food
        level = 1 + rng.uniform(-0.15, 0.15)
        grains, g = [], 0.0
        for i in range(m):
            if rng.random() < 900.0 / sr:  # a new grain about 900 times a second
                g = rng.uniform(0.3, 1.0)
            g *= 0.995
            grains.append(rng.uniform(-1, 1) * g)
        bite = [math.tanh(3.0 * v) for v in grains]  # saturation: the crisp edge
        bite = _hp(_hp(_hp(bite, 1500, sr), 1500, sr), 1500, sr)  # leave the lows and mids to the board
        env = [min(1.0, i / (0.003 * sr)) * (1 - i / m) ** 1.5 for i in range(m)]
        for i in range(m):
            j = start + i
            if j < n:
                out[j] += crunch * level * 1.6 * bite[i] * env[i]
        hit = int(0.004 * sr)
        burst = [rng.uniform(-1, 1) * (1 - i / hit) for i in range(hit)] + [0.0] * int(0.12 * sr)
        knock = _mix(len(burst), *[(0.02, 0, _resonator(burst, hz, t60, sr)) for hz, t60 in WOOD_BOARD])
        at = start + int(0.03 * sr)  # the knock lags the crunch by 30 ms so neither buries the other
        for i, v in enumerate(knock):
            if at + i < n:
                out[at + i] += board * level * v
    return _finish(out, sr, fade_ms=20, attack_ms=0.5)


DROIDS = ("chatter", "readout")


def _droid_chatter(n, sr, rng, rate, lo, hi, glide):
    """Pitch and level per sample from one restless clock: every tick picks a new pitch and either jumps or slides to it."""
    base = 1.0 / rate
    span = math.log(hi / lo)
    snap = 0.004  # a jump still takes 4 ms, so it does not click
    logf, level = math.log(lo) + 0.5 * span, 0.0
    f_to, f_step, l_to, l_step = logf, 0.0, 0.0, 0.0
    tick, left = base, 0
    freqs, levels = [], []
    for i in range(n):
        if left <= 0:
            if rng.random() < 1 / 3:
                tick = base * rng.choice((0.5, 1.0))  # the clock itself changes its mind
            left = max(1, int(tick * sr))
            f_to = math.log(lo) + rng.random() * span
            f_step = (f_to - logf) / (sr * (base if rng.random() < glide else snap))
            # a slide aims a full beat ahead, so a half-length tick cuts it off: the unfinished word
            if rng.random() < 0.5 or level < 0.05:
                pause = i > 0 and n - i > 3 * base * sr  # speak at once and up to the end; pause only in between
                l_to = rng.choice((0.0, 0.6, 1.0)) if pause else 1.0
                l_step = (l_to - level) / (sr * (base if rng.random() < 0.5 else snap))
        left -= 1
        logf = min(f_to, logf + f_step) if f_step > 0 else max(f_to, logf + f_step)
        level = min(l_to, level + l_step) if l_step > 0 else max(l_to, level + l_step)
        freqs.append(math.exp(logf))
        levels.append(level)
    return freqs, levels


def _droid_readout(n, sr, rng, rate, lo, hi):
    """One slow ramp sampled each time a faster one wraps. Whole steps and whole ramps fit the length, so the pitch pattern closes on the end."""
    steps = max(1, round(n / sr * rate))
    turns = max(1, round(steps / rng.choice((2.5, 3.0, 4.0, 5.0, 5.2))))
    start = rng.random()
    span = math.log(hi / lo)
    smooth = 1 - math.exp(-1 / (0.002 * sr))
    each = n / steps / sr
    logf = None
    freqs, levels = [], []
    for i in range(n):
        beat = i * steps / n
        k = int(beat)
        held = (start + k * turns / steps) % 1.0  # the slow ramp, as it stood when the fast one last wrapped
        target = math.log(lo) + held * span
        logf = target if logf is None else logf + smooth * (target - logf)
        into, to_go = (beat - k) * each, (1 - (beat - k)) * each
        freqs.append(math.exp(logf))
        levels.append(max(0.0, min(1.0, into / 0.003, to_go / 0.006)))
    return freqs, levels


def droid(sr, rng, seconds=2.0, kind="chatter", rate=8.0, lo=300.0, hi=3500.0, glide=None, voice=0.5):
    """Wordless machine talk from a sine: kind=chatter (a droid's babble) or readout (a computer's looping tones); rate steps a second, lo and hi Hz, glide 0-1 share of slides (chatter only, 0.5), voice 0-1 throat.

    voice multiplies the sine by a synthetic throat (buzz below 250 Hz in syllables), the ring modulation that makes
    it sound alive. A readout's pitch pattern closes on the end of the file, so it loops; rate moves to the nearest whole
    number of steps in the length. After Sound Codex's Pure Data tutorials, which credit Farnell, Designing Sound.
    """
    if kind not in DROIDS:
        raise ValueError("kind must be " + " or ".join(DROIDS))
    if not 0.2 <= seconds <= 60:
        raise ValueError("seconds must be 0.2 to 60")
    if not 1 <= rate <= 30:
        raise ValueError("rate must be 1 to 30 steps a second")
    if not 50 <= lo < hi <= 8000:
        raise ValueError("lo and hi must be 50 to 8000 Hz, lo below hi")
    if hi > 0.45 * sr:
        raise ValueError("hi must stay under 0.45 x the sample rate")
    if kind == "readout" and glide is not None:
        raise ValueError("glide is for kind=chatter; a readout only steps")
    glide = 0.5 if glide is None else glide
    if not (0 <= glide <= 1 and 0 <= voice <= 1):
        raise ValueError("glide and voice must be 0 to 1")
    n = int(seconds * sr)
    if kind == "readout":
        freqs, levels = _droid_readout(n, sr, rng, rate, lo, hi)
    else:
        freqs, levels = _droid_chatter(n, sr, rng, rate, lo, hi, glide)
    throat = [1.0] * n
    if voice > 0:
        pitch = _smooth_curve(n, 3.0, sr, rng)
        syllable = _smooth_curve(n, 5.0, sr, rng)
        ph, buzz = 0.0, []
        for p in pitch:
            ph += (90 + 90 * p) / sr
            buzz.append(2 * (ph % 1.0) - 1)
        buzz = _lp(_lp(buzz, 250, sr), 250, sr)
        top = max(abs(v) for v in buzz) or 1.0
        throat = [(1 - voice) + voice * (0.35 + 0.65 * s) * b / top for s, b in zip(syllable, buzz)]
    ph, out = 0.0, []
    for f, a, t in zip(freqs, levels, throat):
        ph += f / sr
        out.append(math.sin(2 * math.pi * ph) * a * t)
    # every readout step rises from zero and falls back to it, so a fade on top would only make the loop's join longer than the others
    out = _finish(out, sr, fade_ms=0, attack_ms=0) if kind == "readout" else _finish(out, sr, fade_ms=10, attack_ms=2)
    return out + [0.0] * (n - len(out))  # _finish trims quiet ends; the asked length stays


RECIPES = {"shaker": shaker, "modal": modal, "footstep": footstep, "click": click, "switch": switch, "beep": beep, "wind": wind,
           "fire": fire, "explosion": explosion, "whoosh": whoosh, "creak": creak, "retro": retro,
           "bubbles": bubbles, "rain": rain, "motor": motor, "engine": engine, "jet": jet, "cricket": cricket, "pluck": pluck, "ir": ir, "granular": granular,
           "sea": sea, "gunshot": gunshot, "impact": impact, "shatter": shatter, "swing": swing,
           "rolling": rolling, "scrape": scrape, "squeal": squeal,
           "cloth": cloth, "roomtone": roomtone, "chop": chop, "droid": droid,
           "riser": riser, "downlifter": downlifter, "subdrop": subdrop, "drum": drum}


# harvestwright: earshot https://github.com/Leonxlnx/earshot tier A 2026-12-03
# Plain words to a recipe: a small table written fresh from our own recipes (idea only, no vocabulary copied).
# Each rule: recipe, trigger words, fixed params, and {param: {word: value}} picked from the words.
ASK_RULES = [
    ("riser", {"riser", "risers", "rise", "rising", "buildup", "uplifter", "swell", "tension"}, {},
     {"shepard": {"endless": 1.0, "shepard": 1.0, "infinite": 1.0}}),
    ("downlifter", {"downlifter", "downsweep", "fall", "falling", "dropoff"}, {}, {}),
    ("subdrop", {"subdrop", "808", "subboom"}, {}, {}),
    ("rain", {"rain", "raining", "rainy", "drizzle", "downpour", "raindrops", "shower"}, {},
     {"surface": {"roof": "hard", "tin": "hard", "window": "hard", "pavement": "hard", "car": "hard", "street": "hard",
                  "puddle": "water", "pond": "water", "lake": "water", "river": "water", "sea": "water"}}),
    ("footstep", {"step", "steps", "footstep", "footsteps", "footfall", "walk", "walking", "run", "running", "sneak", "sneaking",
                  "paws", "pawstep", "pawsteps"}, {},
     {"surface": dict({w: w for w in SURFACES if w != "leaves"}, leaflitter="leaves"),
      "foot": {w: "paw" for w in ("paw", "paws", "pawstep", "pawsteps", "dog", "cat", "wolf", "fox", "squirrel")}, "state": {"run": "run", "running": "run", "sneak": "sneak", "sneaking": "sneak"}}),
    ("retro", {"coin", "pickup", "laser", "jump", "powerup", "blip", "8bit", "chiptune", "arcade"}, {"kind": "coin"},
     {"kind": {"coin": "coin", "laser": "laser", "jump": "jump", "powerup": "powerup", "blip": "blip"}}),
    ("creak", {"creak", "creaky", "creaking", "hinge", "squeak"}, {}, {}),
    ("whoosh", {"whoosh", "swoosh", "swish", "swipe", "passby"}, {}, {}),
    ("wind", {"wind", "windy", "gust", "gusts", "howling", "breeze", "gale"}, {}, {"gentle": {"breeze": True}}),
    ("sea", {"sea", "ocean", "surf", "waves", "wave", "shore", "beach", "seaside"}, {}, {}),
    ("fire", {"fire", "campfire", "bonfire", "fireplace", "crackle", "crackling"}, {}, {}),
    ("gunshot", {"gunshot", "gunshots", "gunfire", "gun", "rifle", "pistol", "shot", "shots", "shoot", "shooting", "carbine"}, {},
     {"enclosure": {"room": 0.9, "indoors": 0.9, "inside": 0.9, "corridor": 0.8, "hallway": 0.8, "alley": 0.6,
                    "street": 0.25, "outdoors": 0.0, "outside": 0.0, "field": 0.0, "open": 0.0},
      "distance": {"distant": 0.7, "far": 0.7, "faraway": 0.8}}),
    ("explosion", {"explosion", "explode", "blast", "boom", "detonation"}, {}, {}),
    ("bubbles", {"bubble", "bubbles", "bubbling", "boiling", "gurgle"}, {}, {}),
    ("jet", {"jet", "jets", "turbine", "turbofan", "jetliner", "airliner", "afterburner"}, {},
     {"throttle": {"idle": 0.25, "idling": 0.25, "taxi": 0.3, "taxiing": 0.3, "takeoff": 1.0, "full": 1.0, "startup": 0.1, "spoolup": 0.1},
      "throttle_to": {"startup": 0.9, "spoolup": 1.0, "shutdown": 0.05, "spooldown": 0.05}}),
    ("engine", {"engine", "car", "truck", "lorry", "motorbike", "motorcycle", "scooter", "outboard", "tractor", "exhaust",
                "rev", "revs", "revving", "v8"}, {},
     {"cylinders": {"motorbike": 2, "motorcycle": 2, "scooter": 1, "outboard": 2, "truck": 6, "lorry": 6, "tractor": 4, "v8": 8},
      "rpm": {"idle": 800.0, "idling": 800.0, "cruising": 2500.0, "racing": 6000.0},
      "rpm_to": {"rev": 4500.0, "revs": 4500.0, "revving": 4500.0},
      "load": {"straining": 0.9, "labouring": 0.9, "laboring": 0.9}}),
    # motor before roomtone: on a tie ("electric motor hum") the named machine wins over the bed
    ("motor", {"motor", "drill", "fan", "servo"}, {}, {}),
    ("roomtone", {"roomtone", "hvac", "ventilation", "vent", "extractor", "aircon", "hum", "humming"}, {},
     {"fan": {"quiet": 0.1, "idle": 0.2, "office": 0.3, "cooking": 0.8, "busy": 0.8, "loud": 0.9},
      "hum": {"hum": 0.6, "humming": 0.6}}),
    ("cricket", {"cricket", "crickets", "chirping"}, {}, {}),
    ("switch", {"switch", "toggle", "lightswitch"}, {}, {}),
    ("beep", {"beep", "beeping", "alarm", "ping", "notification"}, {}, {}),
    ("click", {"click", "clicking", "tick"}, {}, {}),
    ("impact", {"punch", "punches", "kick", "kicks", "smack", "melee", "impact", "impacts", "thud", "slug"}, {},
     {"size": {"heavy": 2.0, "big": 1.8, "huge": 2.4, "hard": 1.6, "light": 0.5, "small": 0.5, "soft": 0.6, "quick": 0.6}}),
    ("shatter", {"shatter", "shatters", "shattering", "shattered", "break", "breaks", "breaking", "broke", "broken", "smash", "smashes", "smashing", "smashed"}, {},
     {"material": dict({w: w for w in MATERIALS}, window="glass", windshield="glass", pane="glass", bottle="glass", jar="glass",
                       crate="wood", plank="wood", rock="stone", brick="stone", tile="stone")}),
    ("rolling", {"roll", "rolls", "rolling", "rolled", "marble", "marbles"}, {},
     {"material": dict({w: w for w in MATERIALS}, concrete="stone", tile="stone", table="wood", floorboards="wood"),
      "speed": {"slow": 0.2, "slowly": 0.2, "gentle": 0.2, "fast": 1.5, "quickly": 1.5},
      "radius": {"marble": 0.8, "marbles": 0.8, "ball": 3.0, "bowling": 10.0, "boulder": 10.0}}),
    ("scrape", {"scrape", "scrapes", "scraping", "scraped", "scratch", "scratching", "drag", "drags", "dragging", "dragged",
                "grind", "grinding", "friction", "slide", "sliding"}, {},
     {"material": dict({w: w for w in MATERIALS}, concrete="stone", tile="stone", table="wood"),
      "speed": {"slow": 0.2, "slowly": 0.2, "fast": 1.5, "quickly": 1.5},
      "pressure": {"heavy": 0.9, "hard": 0.9, "light": 0.2, "lightly": 0.2}}),
    ("squeal", {"squeal", "squeals", "squealing", "screech", "screeches", "screeching", "brakes", "chalkboard", "chalk"}, {},
     {"kind": {"brake": "brake", "brakes": "brake", "car": "brake", "tyres": "brake", "tires": "brake", "chalk": "chalk",
               "chalkboard": "chalk", "blackboard": "chalk", "hinge": "hinge", "door": "hinge", "gate": "hinge",
               "glass": "glass", "rim": "glass", "wineglass": "glass"},
      "speed": {"slow": 0.1, "slowly": 0.1, "fast": 0.6, "quickly": 0.6},
      "pressure": {"heavy": 0.9, "hard": 0.9, "light": 0.2, "lightly": 0.2}}),
    ("swing", {"swing", "swings", "swinging", "swung", "slash", "slashes", "slashing"}, {},
     {"thickness": {"sword": 0.006, "blade": 0.006, "knife": 0.004, "dagger": 0.004, "whip": 0.004, "club": 0.012, "golf": 0.012,
                    "stick": 0.025, "broom": 0.025, "staff": 0.03, "pole": 0.03, "bat": 0.06},
      "length": {"knife": 0.25, "dagger": 0.3, "bat": 0.85, "club": 1.1, "golf": 1.1, "staff": 1.6, "pole": 1.8},
      "speed": {"fast": 40.0, "hard": 40.0, "slow": 15.0, "lazy": 12.0}}),
    ("drum", {"drum", "drums", "kickdrum", "snare", "snares", "hihat", "openhat", "cymbal", "cymbals", "tom", "toms",
              "cowbell", "clave", "claves", "bell", "bells", "churchbell", "handbell", "timpani", "timpano", "timp", "timps",
              "kettledrum"}, {},
     {"kind": {"kickdrum": "kick", "snare": "snare", "snares": "snare", "hihat": "hat", "openhat": "openhat", "cymbal": "cymbal",
               "cymbals": "cymbal", "tom": "tom", "toms": "tom", "cowbell": "cowbell", "clave": "clave", "claves": "clave",
               "bell": "bell", "bells": "bell", "churchbell": "bell", "handbell": "bell", "timpani": "timpani",
               "timpano": "timpani", "timp": "timpani", "timps": "timpani", "kettledrum": "timpani"},
      "hz": {"churchbell": 220.0, "handbell": 880.0, "floor": 80.0}}),
    ("cloth", {"cloth", "clothes", "clothing", "fabric", "rustle", "rustles", "rustling", "jacket", "coat", "sleeve", "garment"}, {},
     {"weight": {"silk": 0.1, "light": 0.2, "shirt": 0.3, "denim": 0.7, "jacket": 0.7, "coat": 0.8, "leather": 0.9, "heavy": 0.9},
      "speed": {"slow": 0.8, "slowly": 0.8, "fast": 5.0, "quick": 5.0, "quickly": 5.0, "frantic": 8.0}}),
    ("chop", {"chop", "chops", "chopping", "chopped", "cutting", "slice", "slices", "slicing", "sliced", "dice", "dicing", "mince", "mincing"}, {},
     {"crunch": {"onion": 0.8, "onions": 0.8, "carrot": 0.9, "carrots": 0.9, "celery": 1.0, "lettuce": 1.0, "cabbage": 1.0,
                 "herbs": 0.3, "bread": 0.5, "meat": 0.2},
      "interval": {"fast": 0.18, "quick": 0.2, "quickly": 0.2, "slow": 0.7, "slowly": 0.7}}),
    ("modal", {"hit", "knock", "clink", "clang", "strike", "tap", "chime", "ding", "bonk"}, {},
     {"material": {w: w for w in MATERIALS}}),
]
# Verbs no recipe can do: say so instead of handing back a struck tone for a tear.
ASK_CANNOT = {"splinter", "tear", "tearing", "rip", "ripping"}
# Words for a noise that any machine makes. Alone they name a recipe, but they are no evidence against a named source.
ASK_LOOSE = {"hum", "humming"}


# Robot words are only a name: "robot door opening" is a door. So droid is asked for by name plus a sound of its kind, or by
# nothing but the name and a mood or the word sound; every token not listed here counts as unknown.
ROBOTS = {"robot", "robots", "robotic", "droid", "droids", "bot", "bots", "cyborg", "cyborgs", "android", "androids"}
ROBOT_TALK = re.compile(r"(chatter|babbl|jabber|gibber|gibberish|mumbl|mutter|grumbl|warbl|burbl|gurgl|chirp|chirrup|twitter|trill|whistl|beep|bleep|"
                        r"bloop|blip|boop|argu|bicker|chitchat|wordless)(e|s|es|ed|ing|y)?")
ROBOT_VOICE = {"voice", "voices", "language", "talk", "talks", "talking"}  # may well mean speech: every other word must be known
ROBOT_SPEECH = re.compile(r"sa(y|ys|ying|id)|sp(eaks?|eaking|oken|eech)|tts|words?|sentences?|dialogue|announc\w*|narrat\w*|recit\w*|"
                          r"tell(s|ing)?|read(s|ing)?|count(s|ing)?|sing(s|ing)?|voiceover|asks?|asking")
ROBOT_MOODS = {"excited": 14.0, "excitedly": 14.0, "frantic": 14.0, "panicked": 14.0, "fast": 14.0, "angry": 12.0, "angrily": 12.0,
               "nervous": 12.0, "happy": 10.0, "happily": 10.0, "sad": 4.0, "sadly": 4.0, "slow": 4.0, "slowly": 4.0, "sleepy": 3.0}
MACHINES = {"computer", "computers", "mainframe", "supercomputer", "console", "probe"}
MACHINE_TALK = re.compile(r"readouts?|telemetry|tones|(beep|bleep|bloop|blip)(s|ing)|chatter(ing)?|thinking|processing|calculating|computing")
ROBOT_FEEL = set("cute friendly curious scared frightened lonely confused bored calm sound sounds sfx noise noises".split()) | set(ROBOT_MOODS) | ROBOT_VOICE
ROBOT_KNOWN = set("a an the of from by in on at to for and with its it itself this that my some is are little small tiny big huge loud "
                  "quiet soft short long quick old new vintage retro futuristic scifi sci fi alien "
                  "space spaceship starship ship bridge terminal helper sidekick companion pet style type like effect effects game loop looping data wordless "
                  "electronic digital blinking busy".split()) | (ROBOT_FEEL - ROBOT_VOICE)
# Things with a sound of their own. After "robot whistling" or "robot beeping" one of these is what sounds: a "robot whistling old
# kettle" is a kettle. Any other word there leaves the sound with the robot. Words in -er, -or, -phone, -bird and so on count by their form.
SOUNDERS = set("""
kettle teapot samovar microwave oven stove fridge washing vacuum faucet tap sink drain bath bathtub shower toilet pipe pipeline sewer furnace machine
appliance alarm door gate lock hinge radio television tv fax keyboard laptop till fan dashboard atm kiosk metronome treadmill lift escalator crosswalk
crossing traffic sonar radar gadget toy doll siren horn foghorn car van lorry bus tram train locomotive engine motorbike bike moped crane forklift
ambulance ferry submarine jet drone rocket missile taxi vehicle sparrow robin finch canary budgie parakeet parrot cockatiel crow raven magpie jay thrush lark wren
starling swallow dove pigeon owl hawk eagle kestrel falcon gull seagull duck duckling goose geese turkey chicken hen cockerel chick penguin
nightingale cricket cicada bee wasp fly mosquito insect bug beetle frog toad gecko lizard snake dog puppy wolf wolves fox cat kitten lion bear monkey
chimp chimpanzee ape gorilla squirrel chipmunk marmot mouse mice rat pig sheep lamb goat cow horse donkey dolphin whale orca seal bat animal creature
troll man woman men women boy girl child children kid baby babies infant person people crowd audience guest neighbour student choir soprano monk
priest drunk referee coach shepherd postman couple family teeth tooth stomach belly tummy nose wind draft draught breeze brook stream creek pond lake
fountain spring volcano lava swamp mud waterfall rain storm sea ocean leaves water aquarium tank flute piccolo bagpipe harmonica ocarina organ violin
guitar piano trumpet chime harp drum kazoo drill saw pump turbine valve vent steam gas leak tyre tire balloon firework bottle grenade bomb arrow
bullet shell torpedo""".split())
SOUNDER_FORM = re.compile(r".{2,}(er|or|phone|bird|kettle|watch|clock|bell|boat|plane|cycle|truck|tone)|clock|watch|phone|bird|bell|boat|plane|truck")
NOT_SOUNDERS = set("""answer stinger filler opener closer filter chapter character layer power computer danger anger wonder laughter cheer whisper
stutter flutter glitter number order letter corner error terror horror minor major color humor favor indoor outdoor underwater after another other either neither
rather together whenever however forever never ever under over upper lower inner outer super hyper proper eager sober clever tender bitter silver later
longer shorter louder quieter softer faster slower quicker higher deeper closer nearer further farther harder lighter heavier weaker stronger brighter
darker bigger smaller better angrier happier sadder calmer center monotone semitone overtone undertone""".split())
# Where a noun phrase ends: what comes after these is where, when or with whom.
PHRASE_END = set("""a an the its his her their our my your some any this that these those it itself him himself herself them themselves about above across
after against along alongside amid amidst among amongst around as aboard at atop before behind below beneath beside besides between beyond but by despite
down during except for from if in inside into like near nearby next of off on onto or and out outside over past per round since so than then through
throughout till to toward towards under underneath until up upon via when whenever where while with within without because""".split())


def _ask_droid(low):
    """(params, matched words) when the words ask for robot babble or computer tones, (None, [word]) when that word takes the robot's sound away, else None."""
    low = re.sub(r"\b(without|with no|no)( any)? words\b", "wordless", low)
    low = re.sub(r"\bread[\s-]outs?\b", "readout", low)
    low = re.sub(r"\bcontrol panel\b", "console", low)
    at = list(re.finditer(r"[a-z0-9]+", low))
    toks = [m.group() for m in at]
    # a comma, colon, bracket or free-standing dash after token i ends the phrase; "one-shot" and "robot's" do not
    ends = [bool(re.search(r"[^\w\s'\u2019-]|\s-|-\s|--", low[m.end():n.start()])) for m, n in zip(at, at[1:])] + [True]
    speech = next((t for t in toks if ROBOT_SPEECH.fullmatch(t)), None)
    talk = [bool(ROBOT_TALK.fullmatch(t)) for t in toks]
    fits = [t in ROBOT_KNOWN for t in toks]
    near = [f or t in ROBOT_VOICE for f, t in zip(fits, toks)]  # "robot voice, wordless"

    def reach(i, wanted):
        """Index of the first wanted word after i with only known words between, else None."""
        for j in range(i + 1, len(toks)):
            if wanted(j):
                return j
            if not near[j]:
                return None

    def taken_by(j):
        """The thing that makes the sound at j in the robot's place ("kettle" in "robot whistling old kettle"), else None."""
        while not ends[j] and talk[j + 1]:
            j += 1
        for k in range(j + 1, len(toks)) if toks[j].endswith("ing") else ():
            if ends[k - 1] or toks[k] in PHRASE_END:
                break
            forms = {toks[k], re.sub(r"s$", "", toks[k]), re.sub(r"es$", "", toks[k])}
            if forms & SOUNDERS or (not forms & NOT_SOUNDERS and not talk[k] and any(SOUNDER_FORM.fullmatch(f) for f in forms)):
                return toks[k]

    rate = next(({"rate": ROBOT_MOODS[t]} for t in toks if t in ROBOT_MOODS), {})
    for i, t in enumerate(toks):
        if t in ROBOTS and not (i and toks[i - 1] in ("no", "not", "without")):
            j = reach(i, lambda j: talk[j])
            if j is not None:
                other = speech or taken_by(j)
                return (None, [other]) if other else (dict(rate, kind="chatter"), {t, toks[j]})
        if speech:
            continue
        if talk[i] and toks[i + 1:i + 2] and toks[i + 1] in ("of", "from", "by"):
            j = reach(i + 1, lambda j: toks[j] in ROBOTS)
            if j is not None and all(fits[j + 1:j + 2]):
                return dict(rate, kind="chatter"), {t, toks[j]}
        if talk[i] and t.endswith("ing") and toks[i + 1:i + 2] and toks[i + 1] in ROBOTS and all(fits[i + 2:i + 3]):
            return dict(rate, kind="chatter"), {t, toks[i + 1]}  # "a beeping robot", not "a whistling robot kettle"
    if speech:
        return None
    names = [t for t in toks if t in ROBOTS]
    feel = set(toks) & ROBOT_FEEL
    if names and feel and names[0][:7] != "android" and all(f or t in ROBOTS for f, t in zip(near, toks)):
        return dict(rate, kind="chatter"), {names[0]} | feel
    for i, t in enumerate(toks):
        j = reach(i, lambda j: MACHINE_TALK.fullmatch(toks[j])) if t in MACHINES else i if t in ("readout", "readouts", "telemetry") else None
        alone = t not in MACHINES  # "telemetry" with no machine named: nothing else may be unknown
        if j is not None and (all(f or MACHINE_TALK.fullmatch(u) or u in MACHINES for f, u in zip(fits, toks)) if alone
                              else all(f or MACHINE_TALK.fullmatch(u) for f, u in zip(fits[j + 1:j + 2], toks[j + 1:j + 2]))):
            return dict(rate, kind="readout"), {t, toks[j]}
    return None


def ask(words):
    """Map plain words to (recipe, params). Returns a dict with ok false when nothing fits or a verb is out of reach."""
    low = re.sub(r"\bbuild[\s-]*ups?\b", "buildup", words.lower())  # two-word moves become one token
    low = re.sub(r"\bsub[\s-]*(bass[\s-]*)?drops?\b", "subdrop", low)
    low = re.sub(r"\b(bass|808)[\s-]*drops?[\s-]*sub\b|\bdrops?[\s-]*(the[\s-]*)?sub(bass)?\b", "subdrop", low)  # other orders
    low = re.sub(r"\bdrop[\s-]*off\b", "dropoff", low)
    low = re.sub(r"\broom[\s-]*tones?\b", "roomtone", low)
    low = re.sub(r"\bair[\s-]*con(ditioning|ditioner)?\b", "aircon", low)
    low = re.sub(r"\bspool(ing)?[\s-]*(up|down)\b", r"spool\2", low)
    low = re.sub(r"\bdown[\s-]*(lifter|sweep)s?\b", r"down\1", low)
    low = re.sub(r"\b(kick|bass)[\s-]*drums?\b|\b808[\s-]*kicks?\b", "kickdrum", low)
    low = re.sub(r"\bkettle[\s-]*drums?\b", "kettledrum", low)
    low = re.sub(r"\bhi[\s-]*hats?\b", "hihat", low)
    low = re.sub(r"\bopen(ed)?[\s-]*hihat\b", "openhat", low)
    low = re.sub(r"\b(church|hand)[\s-]*bells?\b", r"\1bell", low)
    low = re.sub(r"\bleaf[\s-]*litter\b|\b((dry|dead|fallen|autumn|crunchy|crisp|on|in|over|through|across)[\s-]+)+leaves\b", "leaflitter", low)  # "he leaves" is no surface
    toks = re.findall(r"[a-z0-9]+", low)
    toks = [t[:-1] if t.endswith("s") and t[:-1] in MATERIALS else t for t in toks]
    tset = set(toks)
    best = None
    for recipe, trig, fixed, picks in ASK_RULES:
        hit = sorted(tset & trig)
        chosen = dict(fixed)
        used = list(hit)
        for param, table in picks.items():
            for t in toks:
                if t in table:
                    chosen[param] = table[t]
                    used.append(t)
                    break
        if recipe == "modal" and not hit and "material" in chosen:
            hit = []  # a bare material word is not a strike
        score = len(hit) * 2 + len(set(used) - set(hit))  # a word already counted as a trigger earns no second point as a pick
        if set(hit) <= ASK_LOOSE:
            score = min(score, 2)  # one trigger's worth: "quiet", "loud" or "office" must not lift a hum over the named machine
        if hit and (best is None or score > best[0]):
            best = (score, recipe, chosen, sorted(set(used)))
    blocked = sorted(tset & ASK_CANNOT)
    params, words = (None if blocked else _ask_droid(low)) or (None, [])
    # another recipe keeps the request unless all it saw was the robot's own beep, chirp or blip
    if words and (not best or all(params and t in words or ROBOT_TALK.fullmatch(t) for t in best[3])):
        if params:
            return {"ok": True, "recipe": "droid", "params": params, "matched": sorted(words)}
        return {"ok": False, "error": "no recipe does %r; use gen or a library. If the robot itself makes the sound, without words, use droid" % words[0],
                "nearest": {"recipe": "droid", "params": {"kind": "chatter"}}}
    if blocked:
        nearest = None
        if best:
            nearest = {"recipe": best[1], "params": best[2]}
        else:
            mat = next((t for t in toks if t in MATERIALS), None)
            if mat:
                nearest = {"recipe": "modal", "params": {"material": mat}}
        return {"ok": False, "error": "no recipe does %r; use gen or a library" % blocked[0], "cannot": blocked, "nearest": nearest}
    if not best:
        return {"ok": False, "error": "no recipe fits these words; use gen or a library", "nearest": None}
    return {"ok": True, "recipe": best[1], "params": best[2], "matched": best[3]}


def describe():
    """Every recipe with its parameters and first doc line, so nobody has to read this file."""
    out = {}
    for name, fn in RECIPES.items():
        sig = inspect.signature(fn)
        doc = (fn.__doc__ or "").strip().splitlines()
        out[name] = {"params": {k: v.default for k, v in sig.parameters.items() if k not in ("sr", "rng")}, "does": doc[0] if doc else ""}
    out["modal"]["materials"] = sorted(MATERIALS)
    out["drum"]["kinds"] = list(DRUMS)
    out["droid"]["kinds"] = list(DROIDS)
    return out


def render(name, sr=44100, seed=1, rng_kind="python", **params):
    """rng_kind "python" (default, every existing take) or "splitmix" (portable, see SplitMix)."""
    if name not in RECIPES:
        raise ValueError("unknown recipe %s; have %s" % (name, ", ".join(sorted(RECIPES))))
    if rng_kind not in ("python", "splitmix"):
        raise ValueError("rng must be python or splitmix")
    rng = random.Random("%s:%s" % (name, seed)) if rng_kind == "python" else SplitMix(seed, "sfxwright", name)
    return RECIPES[name](sr, rng, **params)
