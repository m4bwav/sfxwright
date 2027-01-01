"""Three squeals for `synth squeal`: hinge, brake and glass (chalk stays in sfx_synth.py, it passed its listen).

The friction solver behind chalk locks onto one mode and holds it. For these three that gave a steady organ tone, which
failed a listen on 2026-12-11. So the slips are drawn here the way recordings show them (RESEARCH.md, R-20270101-2): a
hinge is a train of slips whose rate slides, halves and falls apart into single ticks; a brake is a short, almost pure
tone over the sound of the wheel. No recording of a glass was found: it swells slowly and beats as the finger goes round,
which is the published physics of a rubbed rim.
"""
import math

import sfx_synth as S


def _walk(n, sr, rng, rate, depth):
    """A smooth random curve around 0: new targets `rate` times a second, about `depth` wide."""
    out, a, b = [], rng.gauss(0, depth), rng.gauss(0, depth)
    span = max(2, int(sr / rate))
    k = 0
    for _ in range(n):
        if k >= span:
            a, b, k = b, max(-2.5 * depth, min(2.5 * depth, rng.gauss(0, depth))), 0
        out.append(a + (b - a) * (0.5 - 0.5 * math.cos(math.pi * k / span)))
        k += 1
    return out


def _edge(i, n, rise, fall):
    """Raised-cosine rise and fall, lengths in samples."""
    g = 1.0
    if i < rise:
        g = 0.5 - 0.5 * math.cos(math.pi * i / rise)
    if n - 1 - i < fall:
        g *= 0.5 - 0.5 * math.cos(math.pi * (n - 1 - i) / fall)
    return g


def _put(x, at, v):
    """A slip between two samples: split over both, so that the rate of the train is not rounded to whole samples."""
    i = int(at)
    if 0 <= i < len(x) - 1:
        x[i] += v * (1 - at + i)
        x[i + 1] += v * (at - i)


def hinge(sr, rng, speed, pressure, seconds):
    n = int(seconds * sr)
    x = [0.0] * n
    rate0 = 620.0 * (speed / 0.3) ** 0.6 * 2 ** (0.5 - pressure)  # slips a second: faster swing, higher; harder pressed, lower
    # the door moves in strokes, and sticks between them
    count = 1 if seconds < 0.7 else max(1, min(8, int(seconds / 0.65 + rng.uniform(0.2, 0.9))))
    cuts = [rng.uniform(0.7, 1.4) for _ in range(count)]
    total = sum(cuts)
    t0 = 0.0
    for c in cuts:
        length = seconds * c / total
        rest = min(0.3, length * rng.uniform(0.12, 0.3))
        a, m = int(t0 * sr), int((length - rest) * sr)
        t0 += length
        mid, wide = rate0 * 2 ** rng.uniform(-0.6, 0.6), rng.uniform(0.1, 0.5)  # slides of 0.2 to 1 octave
        high, low = mid * 2 ** wide, mid * 2 ** -wide
        if rng.random() < 0.35:
            high, low = low, high
        bend = rng.uniform(0.5, 1.6)
        wander = _walk(m, sr, rng, 6.0, 0.04)
        level = _walk(m, sr, rng, 9.0, 2.0)
        rough = rng.uniform(0.1, 0.25) + 0.25 * pressure
        ticks = rng.uniform(0.06, 0.16)  # the part of the stroke that starts as single ticks
        at, odd, fold, swap = 0.0, 1, 1.0, rng.expovariate(0.6 + 1.4 * pressure)
        while at < m - 1:
            i = int(at)
            u = i / m
            rate = high * (low / high) ** (u ** bend) * 2 ** wander[i]
            if u < ticks:
                rate *= 0.06 + 0.94 * (u / ticks) ** 2
            if u > 1 - 0.5 * ticks:
                rate *= 0.12 + 0.88 * (1 - u) / (0.5 * ticks)
            swap -= 1.0 / max(rate, 20.0)
            if swap < 0:  # the slips skip every other catch, or catch again
                fold = 1.0 if fold != 1.0 else rng.choice((0.5, 0.5, 2 / 3, 2.0))
                swap = rng.expovariate(0.6 + 1.4 * pressure) * (1.0 if fold == 1.0 else 0.4)
            rate = max(14.0, min(3000.0, rate * fold))
            loose = 0.25 if rate < 90 else 0.006  # single ticks are uneven, a squeal is not
            odd = -odd
            g = 10 ** (level[i] / 20) * (1 + 0.4 * rough * odd) * rng.uniform(0.93, 1.07) * _edge(i, m, 0.012 * sr, 0.03 * sr)
            # one slip carries the same push whatever the rate, so a fast train would be far louder than the ticks
            _put(x, a + at, g * (200.0 / max(rate, 60.0)) ** 0.5)
            at += sr / rate * (1 + rng.gauss(0, loose) if loose < 0.1 else rng.uniform(1 - loose, 1 + loose))
        at = rng.uniform(0.01, 0.06) * sr  # the stuck hinge still gives a tick now and then
        while m + at < length * sr - 0.02 * sr:
            _put(x, a + m + at, rng.uniform(0.15, 0.5))
            at += rng.uniform(0.025, 0.11) * sr
    near = 0.0
    for i in range(n):  # the surfaces also hiss while they slip
        near = max(abs(x[i]), near * 0.9985)
        x[i] += 0.05 * near * rng.uniform(-1, 1)
    x = S._lp(S._lp(x, 2400, sr), 3600, sr)  # a slip takes a fraction of a millisecond
    parts = [(0.35, 0, x)]
    for f, t, g in ((430, 0.02, 0.5), (1150, 0.014, 1.0), (2250, 0.01, 0.8), (3400, 0.007, 0.35)):
        res = S._resonator(x, f * rng.uniform(0.85, 1.18), t * rng.uniform(0.8, 1.3), sr)
        top = max(abs(v) for v in res) or 1.0
        parts.append((g / top, 0, res))
    top = max(abs(v) for v in x) or 1.0
    parts[0] = (0.35 / top, 0, x)
    return S._finish(S._hp(S._mix(n, *parts), 140, sr), sr, peak=0.3 + 0.3 * pressure, fade_ms=20)


def brake(sr, rng, speed, pressure, seconds):
    n = int(seconds * sr)
    stop = 0.9  # the wheel stands still at this share of the length
    wheel = [max(0.0, 1 - i / (stop * n)) ** 0.8 for i in range(n)]
    # the bed: tyre and pads, lower and quieter as the wheel slows
    cuts = [140 + 900 * (0.5 + speed) * w for w in wheel]
    low = S._sweep_lp(S._noise(n, rng), cuts, sr, 3)
    rub = S._bp(S._noise(n, rng), 1900 * rng.uniform(0.9, 1.1), 0.9, sr)
    turn, bed = rng.random(), []
    for i in range(n):
        turn += (1.0 + 9.0 * speed) * wheel[i] / sr
        bed.append(wheel[i] ** 0.7 * (low[i] * 1.6 + 0.10 * rub[i] * (1 + 0.5 * math.sin(2 * math.pi * turn))))
    top = max(abs(v) for v in bed) or 1.0
    bed = [v / top for v in bed]
    # the squeal: one mode of the disc, in one to three cries, the last one up to the stop
    f0 = rng.uniform(2050, 2650)
    count = 1 if seconds < 0.8 else rng.choice((1, 2, 2, 3))
    tone = [0.0] * n
    end = stop * n
    last = stop + 0.02 - min(0.75, rng.uniform(0.35, 0.9) / seconds)  # the last cry lasts 0.35 to 0.9 s, up to the stop
    spans, a = [], 0.05
    for _ in range(count - 1):
        b = a + rng.uniform(0.12, 0.4) / seconds
        if b < last - 0.04:
            spans.append((a, b))
        a = b + rng.uniform(0.05, 0.3) / seconds
    spans.append((max(0.02, last), stop + 0.02))
    for k, (a, b) in enumerate(spans):
        i0, m = int(a * n), int((b - a) * n)
        if m < 0.05 * sr:
            continue
        f = f0 * (1.0 if k == len(spans) - 1 else rng.uniform(0.97, 1.03))
        drift, shake, lev = _walk(m, sr, rng, 5.0, 0.012), _walk(m, sr, rng, 90.0, 0.005), _walk(m, sr, rng, 8.0, 3.0)
        grain = _walk(m, sr, rng, 180.0, 0.16)
        rise, fall = rng.uniform(0.03, 0.09) * sr, (0.10 if k == len(spans) - 1 else 0.04) * sr
        ph = rng.random()
        second = rng.uniform(1.44, 1.56)  # a neighbour mode, far below
        ph2, loud = 0.0, rng.uniform(0.55, 1.0) if k < len(spans) - 1 else 1.0
        for i in range(m):
            if i0 + i >= n:
                break
            left = (m - i) / fall
            hz = f * (1 + drift[i] + shake[i] + 0.02 * max(0.0, 1 - i / rise) - 0.035 * max(0.0, 1 - left) ** 2)
            ph += hz / sr
            ph2 += hz * second / sr
            g = loud * 10 ** (min(3.0, lev[i]) / 20) * (1 + grain[i]) * _edge(i, m, rise, fall)
            # the harder the pad bites, the less the slip looks like a sine
            tone[i0 + i] += g * (math.sin(2 * math.pi * ph) + (0.03 + 0.06 * pressure) * g * math.sin(4 * math.pi * ph + 0.6)
                                 + 0.02 * pressure * math.sin(6 * math.pi * ph) + 0.05 * math.sin(2 * math.pi * ph2))
    top = max(abs(v) for v in tone) or 1.0
    want = 0.35 + 0.9 * pressure
    return S._finish([b * 0.45 + t * want / top for b, t in zip(bed, tone)], sr, peak=0.3 + 0.3 * pressure, fade_ms=25, attack_ms=12)


def glass(sr, rng, speed, pressure, seconds):
    n = int(seconds * sr)
    f0 = rng.uniform(520, 820)
    lift = int(n * (0.72 if seconds > 1 else 0.85))  # the finger leaves, the glass rings on
    round_s = 0.55 * (speed / 0.3)  # turns a second: a speed of 0.3 m/s on a rim of about 9 cm
    grip = _walk(n, sr, rng, 4.0, 1.2)
    bend = _walk(n, sr, rng, 3.0, 0.0006)
    skin = S._bp(S._noise(n, rng), f0 * 2.4, 1.2, sr)
    top = max(abs(v) for v in skin) or 1.0
    rise = (0.75 - 0.35 * pressure) * min(1.0, seconds / 2.0)
    ring = 10 ** (-3 / (rng.uniform(1.3, 2.0) * sr))
    amp, turn, ph, out = 0.0, rng.random(), rng.random(), []
    k_up = 1 - math.exp(-1 / (0.45 * rise * sr))
    buzz = 0.0
    for i in range(n):
        if i < lift:
            amp += k_up * (10 ** (grip[i] / 20) * min(1.0, i / (0.4 * rise * sr)) - amp)
            turn += round_s / sr
        else:
            amp *= ring
        # the pattern of the rim turns with the finger: four loud places a turn, and never quite silent in a room
        beat = 0.72 + 0.28 * math.cos(2 * math.pi * 4 * turn)
        ph += f0 * (1 + bend[i] - 0.003 * amp) / sr
        buzz += 0.002 * ((1.0 if i < lift else 0.0) - buzz)
        a = amp * beat
        s = math.sin(2 * math.pi * ph)
        out.append(a * s + 0.10 * pressure * a * amp * math.sin(4 * math.pi * ph + 0.4) + 0.05 * pressure * a * amp * amp * math.sin(6 * math.pi * ph)
                   + buzz * (0.012 + 0.03 * pressure) * skin[i] / top * (0.4 + max(0.0, s)))
    return S._finish(out, sr, peak=0.3 + 0.3 * pressure, fade_ms=120, attack_ms=25)


KINDS = {"hinge": (hinge, 1.8), "brake": (brake, 1.6), "glass": (glass, 3.5)}  # the recipe and its usual length
