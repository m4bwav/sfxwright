# harvestwright: m1ckc3s-procedural-sounds https://github.com/m1ckc3s/procedural-sounds tier A 2026-12-11
"""sfxwright-patch: a versioned JSON synth patch format and its renderer. Standard library only.

A patch is layers (one source each: oscillator, noise, resonator or any sfx_synth recipe) with an envelope, a pitch
envelope, a filter with its own envelope, gain, pan and start time; LFOs routed by a mod matrix; an effects chain per
layer and on the master; a master section. Keys starting "x-" are kept and ignored. New source and effect types join
through register_source / register_effect. Older versions are upgraded step by step through UPGRADERS. The format is
documented in references/patch.md and schema/sfxwright-patch.schema.json.
"""
import copy
import json
import math
import random
from pathlib import Path

import sfx_synth as S

FORMAT = "sfxwright-patch"
VERSION = 1
MAX_SECONDS = 30.0
WAVES = ("sine", "square", "saw", "triangle", "pulse")
CURVES = ("linear", "exp")
FILTERS = ("lp", "hp", "bp")
MOD_DESTS = ("pitch", "amp", "cutoff", "pan")  # depth units: semitones, 0..1 gain dip, octaves, pan units

SOURCES = {}
EFFECTS = {}
UPGRADERS = {}  # version n -> function(patch) returning version n+1


class PatchError(ValueError):
    pass


def register_source(name, render, check=None):
    """render(src, n, sr, rng, pitch_hz) -> list of n floats; pitch_hz is a per-sample list or None. check(src, where) -> errors."""
    SOURCES[name] = (render, check or (lambda s, w: []))


def register_effect(name, render, check=None):
    """render(fx, x, sr, rng) -> list (any length >= len(x) allowed for tails)."""
    EFFECTS[name] = (render, check or (lambda s, w: []))


# ---------- sources ----------

def _osc_wave(wave, ph, duty):
    p = ph % 1.0
    if wave == "sine":
        return math.sin(2 * math.pi * p)
    if wave == "saw":
        return 2 * p - 1
    if wave == "triangle":
        return 4 * p - 1 if p < 0.5 else 3 - 4 * p
    return 1.0 if p < (duty if wave == "pulse" else 0.5) else -1.0


def _src_osc(src, n, sr, rng, pitch):
    wave, duty = src.get("wave", "sine"), float(src.get("duty", 0.5))
    fm = src.get("fm") or {}
    ratio, depth = float(fm.get("ratio", 0)), float(fm.get("depth", 0))
    det = 2 ** (float(src.get("detune_cents", 0)) / 1200)
    ph = mph = 0.0
    out = []
    for i in range(n):
        f = pitch[i] * det
        if depth:
            mph += f * ratio / sr
            f += depth * f * math.sin(2 * math.pi * mph)
        ph += f / sr
        out.append(_osc_wave(wave, ph, duty))
    return out


def _chk_osc(src, w):
    e = []
    if src.get("wave", "sine") not in WAVES:
        e.append("%s.wave must be one of %s" % (w, ", ".join(WAVES)))
    if not 0.01 <= float(src.get("duty", 0.5)) <= 0.99:
        e.append("%s.duty must be 0.01..0.99" % w)
    e += _num(src, "freq_hz", w, 10, 20000, True)
    return e


def _src_noise(src, n, sr, rng, pitch):
    return S._coloured(n, rng, src.get("colour", "white"))


def _chk_noise(src, w):
    return [] if src.get("colour", "white") in ("white", "pink", "brown") else ["%s.colour must be white, pink or brown" % w]


def _src_resonator(src, n, sr, rng, pitch):
    exc = [0.0] * n
    burst = max(1, int(float(src.get("burst_ms", 2.0)) * sr / 1000))
    for i in range(min(n, burst)):
        exc[i] = rng.uniform(-1, 1)
    y = S._resonator(exc, pitch[0] if pitch else float(src.get("freq_hz", 440)), float(src.get("t60_s", 0.5)), sr)
    top = max((abs(v) for v in y), default=0.0) or 1.0
    return [v / top for v in y]


def _chk_resonator(src, w):
    return _num(src, "freq_hz", w, 20, 20000, True) + _num(src, "t60_s", w, 0.005, 20)


def _src_recipe(src, n, sr, rng, pitch):
    x = S.render(src["recipe"], sr=sr, seed=int(src.get("seed", rng.randrange(1 << 30))), **(src.get("params") or {}))
    return (x + [0.0] * n)[:n]


def _chk_recipe(src, w):
    if src.get("recipe") not in S.RECIPES:
        return ["%s.recipe must be one of %s" % (w, ", ".join(sorted(S.RECIPES)))]
    if not isinstance(src.get("params", {}), dict):
        return ["%s.params must be an object" % w]
    return []


register_source("osc", _src_osc, _chk_osc)
register_source("noise", _src_noise, _chk_noise)
register_source("resonator", _src_resonator, _chk_resonator)
register_source("recipe", _src_recipe, _chk_recipe)


# ---------- effects ----------

def _fx_distortion(fx, x, sr, rng):
    d = float(fx.get("drive", 2.0))
    k = math.tanh(d) or 1.0
    mix = float(fx.get("mix", 1.0))
    return [(1 - mix) * v + mix * math.tanh(d * v) / k for v in x]


def _fx_bitcrush(fx, x, sr, rng):
    q = 2 ** (int(fx.get("bits", 8)) - 1)
    hold = max(1, int(round(sr / float(fx.get("rate_hz", sr)))))
    out, cur = [], 0.0
    for i, v in enumerate(x):
        if i % hold == 0:
            cur = round(v * q) / q
        out.append(cur)
    return out


def _fx_delay(fx, x, sr, rng):
    d = max(1, int(float(fx.get("time_s", 0.2)) * sr))
    fb, mix = float(fx.get("feedback", 0.35)), float(fx.get("mix", 0.3))
    tail = int(d * math.log(0.001) / math.log(max(fb, 1e-3))) if fb > 0 else d
    n = len(x) + min(tail, int(MAX_SECONDS * sr))
    buf = x + [0.0] * (n - len(x))
    wet = [0.0] * n
    for i in range(d, n):
        wet[i] = buf[i - d] + fb * wet[i - d]
    return [buf[i] + mix * wet[i] for i in range(n)]


def _fx_reverb(fx, x, sr, rng):
    """Small Schroeder room: four combs in parallel, two all-passes in series (Schroeder 1962)."""
    secs, mix, damp = float(fx.get("seconds", 1.2)), float(fx.get("mix", 0.25)), float(fx.get("damp", 0.3))
    n = len(x) + int(secs * sr)
    buf = x + [0.0] * (n - len(x))
    wet = [0.0] * n
    for ms in (29.7, 37.1, 41.1, 43.7):
        d = int(ms * sr / 1000)
        g = 10 ** (-3 * (ms / 1000) / secs)
        y, lp = [0.0] * n, 0.0
        for i in range(n):
            fbv = y[i - d] if i >= d else 0.0
            lp = fbv * (1 - damp) + lp * damp
            y[i] = buf[i] + g * lp
            wet[i] += y[i] * 0.25
    for ms, g in ((5.0, 0.7), (1.7, 0.7)):
        d = int(ms * sr / 1000)
        y = [0.0] * n
        for i in range(n):
            xd = wet[i - d] if i >= d else 0.0
            yd = y[i - d] if i >= d else 0.0
            y[i] = -g * wet[i] + xd + g * yd
        wet = y
    return [buf[i] * (1 - mix) + wet[i] * mix for i in range(n)]


def _chk_fx(lims):
    def chk(fx, w):
        e = []
        for k, (lo, hi) in lims.items():
            e += _num(fx, k, w, lo, hi)
        return e
    return chk


register_effect("distortion", _fx_distortion, _chk_fx({"drive": (0.1, 50), "mix": (0, 1)}))
register_effect("bitcrush", _fx_bitcrush, _chk_fx({"bits": (1, 24), "rate_hz": (100, 192000)}))
register_effect("delay", _fx_delay, _chk_fx({"time_s": (0.001, 2), "feedback": (0, 0.95), "mix": (0, 1)}))
register_effect("reverb", _fx_reverb, _chk_fx({"seconds": (0.1, 10), "mix": (0, 1), "damp": (0, 0.95)}))


# ---------- load, upgrade, validate ----------

def _num(d, key, where, lo, hi, required=False):
    if key not in d:
        return ["%s.%s is required" % (where, key)] if required else []
    v = d[key]
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return ["%s.%s must be a number" % (where, key)]
    if not lo <= v <= hi:
        return ["%s.%s=%s outside %s..%s" % (where, key, v, lo, hi)]
    return []


def upgrade(p):
    """Bring a patch to VERSION. Newer patches stop with a clear error; older ones run each upgrader in turn."""
    if not isinstance(p, dict) or p.get("format") != FORMAT:
        raise PatchError('not an sfxwright patch: "format" must be "%s"' % FORMAT)
    v = p.get("version")
    if not isinstance(v, int) or v < 1:
        raise PatchError('"version" must be a whole number >= 1')
    if v > VERSION:
        raise PatchError("patch version %d is newer than this sfxwright reads (%d); update sfxwright" % (v, VERSION))
    p = copy.deepcopy(p)
    while p["version"] < VERSION:
        if p["version"] not in UPGRADERS:
            raise PatchError("no upgrade path from version %d" % p["version"])
        p = UPGRADERS[p["version"]](p)
    return p


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise PatchError("cannot read patch %s: %s" % (path, e))


def _env_errors(env, w):
    e = []
    for k in ("attack_s", "decay_s", "release_s", "hold_s"):
        e += _num(env, k, w, 0, MAX_SECONDS)
    e += _num(env, "sustain", w, 0, 1)
    if env.get("curve", "exp") not in CURVES:
        e.append("%s.curve must be linear or exp" % w)
    return e


def validate(p):
    """Errors as a list of strings; empty means the patch renders. Unknown x- keys are fine anywhere."""
    try:
        p = upgrade(p)
    except PatchError as e:
        return [str(e)]
    e = []
    known = {"format", "version", "name", "description", "sr", "seed", "layers", "lfos", "mods", "fx", "master", "ranges"}
    e += ["unknown top-level key %r (prefix extensions with x-)" % k for k in p if k not in known and not k.startswith("x-")]
    e += _num(p, "sr", "patch", 8000, 192000)
    layers = p.get("layers")
    if not isinstance(layers, list) or not layers:
        return e + ["layers must be a non-empty list"]
    ids = set()
    for i, L in enumerate(layers):
        w = "layers[%d]" % i
        if not isinstance(L, dict):
            e.append(w + " must be an object")
            continue
        lid = L.get("id", str(i))
        if lid in ids:
            e.append("%s.id %r repeats" % (w, lid))
        ids.add(lid)
        src = L.get("source")
        if not isinstance(src, dict) or src.get("type") not in SOURCES:
            e.append("%s.source.type must be one of %s" % (w, ", ".join(sorted(SOURCES))))
        else:
            e += SOURCES[src["type"]][1](src, w + ".source")
        e += _num(L, "start_s", w, 0, MAX_SECONDS) + _num(L, "length_s", w, 0.001, MAX_SECONDS) + _num(L, "gain_db", w, -96, 24) + _num(L, "pan", w, -1, 1)
        if "length_s" not in L and (not isinstance(src, dict) or src.get("type") != "recipe"):
            e.append(w + ".length_s is required (recipes may omit it)")
        e += _env_errors(L.get("env", {}), w + ".env")
        pe = L.get("pitch", {})
        e += _num(pe, "end_ratio", w + ".pitch", 0.01, 100) + _num(pe, "time_s", w + ".pitch", 0.001, MAX_SECONDS) + _num(pe, "jump_ratio", w + ".pitch", 0.01, 100) + _num(pe, "jump_at_s", w + ".pitch", 0, MAX_SECONDS)
        if pe.get("curve", "exp") not in CURVES:
            e.append(w + ".pitch.curve must be linear or exp")
        flt = L.get("filter")
        if flt is not None:
            if flt.get("type") not in FILTERS:
                e.append(w + ".filter.type must be lp, hp or bp")
            e += _num(flt, "cutoff_hz", w + ".filter", 10, 20000, True) + _num(flt, "q", w + ".filter", 0.3, 30)
            e += _num(flt.get("env", {}), "to_hz", w + ".filter.env", 10, 20000) + _num(flt.get("env", {}), "time_s", w + ".filter.env", 0.001, MAX_SECONDS)
        e += _fx_errors(L.get("fx", []), w + ".fx")
    for name, lfo in (p.get("lfos") or {}).items():
        w = "lfos.%s" % name
        if lfo.get("wave", "sine") not in WAVES:
            e.append(w + ".wave must be one of " + ", ".join(WAVES))
        e += _num(lfo, "rate_hz", w, 0.01, 200, True) + _num(lfo, "delay_s", w, 0, MAX_SECONDS)
    for i, m in enumerate(p.get("mods") or []):
        w = "mods[%d]" % i
        if m.get("from") not in (p.get("lfos") or {}):
            e.append("%s.from must name an lfo" % w)
        lay, _, dest = str(m.get("to", "")).rpartition(".")
        if lay not in ids or dest not in MOD_DESTS:
            e.append("%s.to must be <layer id>.%s" % (w, "|".join(MOD_DESTS)))
        e += _num(m, "depth", w, -48, 48, True)
    e += _fx_errors(p.get("fx", []), "fx")
    ms = p.get("master", {})
    e += _num(ms, "gain_db", "master", -96, 24) + _num(ms, "peak_dbfs", "master", -60, -0.1) + _num(ms, "fade_ms", "master", 0, 1000)
    for ptr, rng in (p.get("ranges") or {}).items():
        try:
            _get(p, ptr)
        except (KeyError, IndexError, TypeError, ValueError):
            e.append("ranges: %s points at nothing" % ptr)
        if not (isinstance(rng, list) and len(rng) == 2 and all(isinstance(v, (int, float)) for v in rng) and rng[0] <= rng[1]):
            e.append("ranges: %s must be [low, high]" % ptr)
    return e


def _fx_errors(chain, w):
    e = []
    if not isinstance(chain, list):
        return [w + " must be a list"]
    for j, fx in enumerate(chain):
        ww = "%s[%d]" % (w, j)
        if not isinstance(fx, dict) or fx.get("type") not in EFFECTS:
            e.append("%s.type must be one of %s" % (ww, ", ".join(sorted(EFFECTS))))
        else:
            e += EFFECTS[fx["type"]][1](fx, ww)
    return e


# ---------- JSON Pointer (RFC 6901) ----------

def _parts(ptr):
    if not ptr.startswith("/"):
        raise ValueError(ptr)
    return [s.replace("~1", "/").replace("~0", "~") for s in ptr[1:].split("/")]


def _get(doc, ptr):
    for k in _parts(ptr):
        doc = doc[int(k)] if isinstance(doc, list) else doc[k]
    return doc


def _set(doc, ptr, val):
    ks = _parts(ptr)
    for k in ks[:-1]:
        doc = doc[int(k)] if isinstance(doc, list) else doc[k]
    last = ks[-1]
    if isinstance(doc, list):
        doc[int(last)] = val
    else:
        doc[last] = val


# ---------- render ----------

def _env(n, sr, env, curve_default="exp"):
    a, h = float(env.get("attack_s", 0.002)), float(env.get("hold_s", 0.0))
    d, s, r = float(env.get("decay_s", 0.1)), float(env.get("sustain", 0.0)), float(env.get("release_s", 0.05))
    curve = env.get("curve", curve_default)
    rel0 = max(0, n - int(r * sr))
    out = []
    for i in range(n):
        t = i / sr
        if t < a:
            g = t / a
        elif t < a + h:
            g = 1.0
        elif t < a + h + d:
            u = (t - a - h) / d
            g = s + (1 - s) * ((1 - u) if curve == "linear" else (math.exp(-5 * u) - math.exp(-5)) / (1 - math.exp(-5)))
        else:
            g = s
        if i >= rel0 and r > 0:
            u = (i - rel0) / max(1, n - rel0)
            g *= (1 - u) if curve == "linear" else (math.exp(-5 * u) - math.exp(-5)) / (1 - math.exp(-5))
        out.append(g)
    return out


def _sweep(start, end, u, curve):
    if curve == "linear":
        return start + (end - start) * u
    return start * (end / start) ** u


def _lfo_vals(lfo, n, sr, start):
    rate, wave, dly = float(lfo["rate_hz"]), lfo.get("wave", "sine"), float(lfo.get("delay_s", 0))
    out = []
    for i in range(n):
        t = (start + i) / sr
        out.append(0.0 if t < dly else _osc_wave(wave, rate * (t - dly), float(lfo.get("duty", 0.5))))
    return out


def _svf(x, cut, q, kind, sr):
    """Trapezoidal state-variable filter (Zavalishin, The Art of VA Filter Design), per-sample cutoff."""
    s1 = s2 = 0.0
    k = 1.0 / q
    out = []
    for i, v in enumerate(x):
        g = math.tan(math.pi * min(cut[i], sr * 0.45) / sr)
        a1 = 1 / (1 + g * (g + k))
        v3 = v - s2
        v1 = a1 * s1 + g * a1 * v3
        v2 = s2 + g * v1
        s1, s2 = 2 * v1 - s1, 2 * v2 - s2
        out.append(v2 if kind == "lp" else v1 if kind == "bp" else v - k * v1 - v2)
    return out


def _chain(chain, x, sr, rng):
    for fx in chain or []:
        x = EFFECTS[fx["type"]][0](fx, x, sr, rng)
    return x


def render(p, seed=None, sr=None):
    """Return (channels, sr). Mono unless a layer pans or a mod moves pan. Deterministic for a seed."""
    errs = validate(p)
    if errs:
        raise PatchError("; ".join(errs[:6]))
    p = upgrade(p)
    sr = int(sr or p.get("sr", 44100))
    seed = p.get("seed", 1) if seed is None else seed
    lfos = p.get("lfos") or {}
    mods = p.get("mods") or []
    stereo = any(float(L.get("pan", 0)) for L in p["layers"]) or any(m["to"].endswith(".pan") for m in mods)
    parts = []
    for i, L in enumerate(p["layers"]):
        lid = L.get("id", str(i))
        rng = random.Random("%s:%s:%s" % (p.get("name", "patch"), lid, seed))
        src = L["source"]
        if "length_s" in L:
            n = int(float(L["length_s"]) * sr)
        else:
            n = len(S.render(src["recipe"], sr=sr, seed=int(src.get("seed", seed)), **(src.get("params") or {})))
            src = dict(src, seed=src.get("seed", seed))
        start = int(float(L.get("start_s", 0)) * sr)
        mine = {d: [] for d in MOD_DESTS}
        for m in mods:
            lay, _, dest = m["to"].rpartition(".")
            if lay == lid:
                mine[dest].append((float(m["depth"]), _lfo_vals(lfos[m["from"]], n, sr, start)))
        pitch = None
        if "freq_hz" in src:
            f0, pe = float(src["freq_hz"]), L.get("pitch", {})
            end, pt, cv = float(pe.get("end_ratio", 1.0)), float(pe.get("time_s", n / sr)), pe.get("curve", "exp")
            jr, ja = float(pe.get("jump_ratio", 1.0)), float(pe.get("jump_at_s", 1e9))
            pitch = []
            for j in range(n):
                t = j / sr
                f = _sweep(f0, f0 * end, min(1.0, t / pt), cv) * (jr if t >= ja else 1.0)
                for dep, vals in mine["pitch"]:
                    f *= 2 ** (dep * vals[j] / 12)
                pitch.append(max(1.0, f))
        x = SOURCES[src["type"]][0](src, n, sr, rng, pitch)
        flt = L.get("filter")
        if flt:
            c0 = float(flt["cutoff_hz"])
            fe = flt.get("env") or {}
            c1, ct = float(fe.get("to_hz", c0)), float(fe.get("time_s", n / sr))
            cut = []
            for j in range(n):
                c = _sweep(c0, c1, min(1.0, j / sr / ct), "exp")
                for dep, vals in mine["cutoff"]:
                    c *= 2 ** (dep * vals[j])
                cut.append(min(20000.0, max(10.0, c)))
            x = _svf(x, cut, float(flt.get("q", 0.707)), flt["type"], sr)
        env = _env(n, sr, L.get("env", {}))
        g = 10 ** (float(L.get("gain_db", 0)) / 20)
        for j in range(n):
            amp = env[j] * g
            for dep, vals in mine["amp"]:
                amp *= 1 - abs(dep) * (0.5 - 0.5 * vals[j]) if dep >= 0 else 1 + dep * (0.5 + 0.5 * vals[j])
            x[j] *= amp
        x = _chain(L.get("fx"), x, sr, rng)
        pan = [float(L.get("pan", 0))] * len(x)
        for dep, vals in mine["pan"]:
            for j in range(min(n, len(x))):
                pan[j] = max(-1.0, min(1.0, pan[j] + dep * vals[j]))
        parts.append((start, x, pan))
    total = max(s + len(x) for s, x, _ in parts)
    chans = [[0.0] * total for _ in range(2 if stereo else 1)]
    for s, x, pan in parts:
        for j, v in enumerate(x):
            if stereo:
                a = (pan[j] + 1) * math.pi / 4  # constant-power pan law
                chans[0][s + j] += v * math.cos(a)
                chans[1][s + j] += v * math.sin(a)
            else:
                chans[0][s + j] += v
    mrng = random.Random("%s:master:%s" % (p.get("name", "patch"), seed))
    if p.get("fx"):
        chans = [_chain(p["fx"], c, sr, mrng) for c in chans]
        m = max(len(c) for c in chans)
        chans = [c + [0.0] * (m - len(c)) for c in chans]
    return _master(chans, sr, p.get("master", {})), sr


def _master(chans, sr, ms):
    n = len(chans[0])
    for c in chans:
        mean = sum(c) / n if n else 0.0
        for i in range(n):
            c[i] -= mean
    end = n
    top = max((abs(v) for c in chans for v in c), default=0.0)
    while end > 1 and all(abs(c[end - 1]) < top * 0.0005 for c in chans):
        end -= 1
    chans = [c[:end] for c in chans]
    n = end
    f = max(1, int(float(ms.get("fade_ms", 5)) * sr / 1000))
    for c in chans:
        for i in range(min(f, n)):
            c[n - 1 - i] *= i / f
        c[0] = 0.0
    top = max((abs(v) for c in chans for v in c), default=0.0) or 1.0
    peak = 10 ** (float(ms.get("peak_dbfs", -1.0)) / 20)
    g = 10 ** (float(ms.get("gain_db", 0)) / 20) * (peak / top if ms.get("normalize", True) else 1.0)
    g = min(g, peak / top)  # the peak ceiling always wins
    return [[v * g for v in c] for c in chans]


# ---------- randomize ----------

def randomize(p, seed=1, amount=0.3):
    """Move every value named in "ranges" toward a random point in its range by `amount` (0..1); never out of range."""
    if not 0 <= amount <= 1:
        raise PatchError("amount must be 0..1")
    errs = validate(p)
    if errs:
        raise PatchError("; ".join(errs[:6]))
    q = upgrade(p)
    rng = random.Random("%s:randomize:%s" % (q.get("name", "patch"), seed))
    for ptr in sorted(q.get("ranges") or {}):
        lo, hi = q["ranges"][ptr]
        v = float(_get(q, ptr))
        nv = min(hi, max(lo, v + amount * (rng.uniform(lo, hi) - v)))
        _set(q, ptr, int(round(nv)) if isinstance(_get(q, ptr), int) and not isinstance(_get(q, ptr), bool) else round(nv, 6))
    q["x-randomized"] = {"from": p.get("name", ""), "seed": seed, "amount": amount}
    q["name"] = "%s_v%d" % (p.get("name", "patch"), seed)
    return q


# ---------- ear safety ----------

def check(p):
    """Flags for sounds that tire or hurt the ear: loud long high layers, runaway feedback, long UI sounds."""
    p = upgrade(p)
    flags = []
    for i, L in enumerate(p["layers"]):
        lid = L.get("id", str(i))
        src = L["source"]
        length = float(L.get("length_s", 0))
        env = L.get("env", {})
        held = float(env.get("sustain", 0)) >= 0.3 or float(env.get("decay_s", 0.1)) >= 1.0
        f = float(src.get("freq_hz", 0)) * max(1.0, float(L.get("pitch", {}).get("end_ratio", 1.0)))
        bright = (src["type"] == "osc" and (f >= 3000 or (f >= 1500 and src.get("wave") in ("square", "saw", "pulse"))))
        bright = bright or (src["type"] == "noise" and src.get("colour", "white") == "white" and (L.get("filter") or {}).get("type") != "lp")
        flt = L.get("filter") or {}
        if flt.get("type") == "hp" and float(flt.get("cutoff_hz", 0)) >= 3000:
            bright = True
        if bright and length >= 1.0 and held and float(L.get("gain_db", 0)) > -12:
            flags.append({"flag": "LOUD_LONG_HIGH", "layer": lid, "why": "bright layer held %.1f s at %.0f dB; lower gain_db below -12, shorten it or low-pass it" % (length, float(L.get("gain_db", 0)))})
    for where, chain in [("fx", p.get("fx", []))] + [("layers.%s.fx" % L.get("id", i), L.get("fx", [])) for i, L in enumerate(p["layers"])]:
        for fx in chain:
            if fx.get("type") == "delay" and float(fx.get("feedback", 0)) >= 0.85:
                flags.append({"flag": "RUNAWAY_FEEDBACK", "layer": where, "why": "delay feedback %.2f rings for many seconds" % float(fx["feedback"])})
    name = str(p.get("name", "")).lower()
    span = max(float(L.get("start_s", 0)) + float(L.get("length_s", 0)) for L in p["layers"])
    if any(k in name for k in ("ui", "click", "hover", "confirm", "error", "blip")) and span > 0.8:
        flags.append({"flag": "LONG_UI", "layer": "*", "why": "UI sounds over 0.8 s get tiring on repeat (%.2f s)" % span})
    return flags
