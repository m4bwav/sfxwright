"""Fit an sfxwright-patch to a recorded sample: measure it, try a few layer shapes, keep the closest by `compare`.
# harvestwright: earshot-fit-modal https://github.com/Leonxlnx/earshot tier A 2026-12-18

The result is a small generative formula (one or two layers, an envelope, a filter, a pitch sweep) plus ranges, so
`patch randomize` makes new variations of a sound you recorded. It is a sketch of the sample, not a copy: read the
scores, then listen. Stdlib only; work happens at 16 kHz on at most the first few seconds to stay quick.
"""
import math

import sfx_audio as A
import sfx_patch as PT

FIT_SR = 16000


def _autocorr_pitch(x, sr, lo=60.0, hi=4000.0):
    """(hz, clarity) of the strongest period in x, clarity 0..1."""
    n = len(x)
    if n < int(sr / lo) * 2:
        return None, 0.0
    e0 = sum(v * v for v in x) or 1e-12
    rs = []
    for lag in range(int(sr / hi), int(sr / lo)):
        rs.append((lag, sum(x[i] * x[i + lag] for i in range(0, n - lag, 2)) * 2 / e0 * n / (n - lag)))
    best = max(r for _, r in rs)
    # the shortest local peak within 25% of the best: multiples of the period score as high and would halve the pitch
    for k in range(1, len(rs) - 1):
        lag, r = rs[k]
        if r >= 0.75 * best and r >= rs[k - 1][1] and r >= rs[k + 1][1]:
            return sr / lag, max(0.0, min(1.0, r))
    return None, 0.0


def analyse(au, max_s=3.0):
    mono = A.to_rate(au.mono(), au.sr, FIT_SR)[: int(max_s * FIT_SR)]
    sr = FIT_SR
    env, hop = A.envelope(mono, sr, 2.0)
    peak = max(env) if env else 0.0
    if peak <= 0:
        raise ValueError("the sample is silent")
    ip = env.index(peak)
    start = next(i for i, v in enumerate(env) if v > peak * 0.05)
    tail = len(env) - 1
    while tail > ip and env[tail] < peak * 0.01:
        tail -= 1
    stats = A.spectrum_stats(mono, sr, size=512)
    # pitch at the file's own rate (the 16 kHz copy aliases bright waves), every 10 ms from the start to the tail
    full, fsr = au.mono(), au.sr
    k = fsr / float(sr)
    win, step = int(0.025 * fsr), int(0.01 * fsr)
    track = []
    for pos in range(int(start * hop * k), max(int(start * hop * k) + 1, int(tail * hop * k) - win), step):
        f, c = _autocorr_pitch(full[pos:pos + win], fsr, lo=80.0)
        track.append((pos / float(fsr), f if (f and c > 0.6) else None, c))
    voiced = [(t, f) for t, f, _ in track if f]
    f0 = voiced[0][1] if len(voiced) >= max(2, len(track) // 2) else None
    end_ratio, jump = 1.0, None
    if f0:
        logs = [math.log(f / f0) for _, f in voiced]
        # a two-step fit (sfxr arpeggio) against a glide: split where the two medians explain the track best;
        # a frame or two that straddle the step read as odd pitches and are left out by the medians
        best = None
        for i in range(2, len(logs) - 1):
            a, b = sorted(logs[:i])[i // 2], sorted(logs[i:])[(len(logs) - i) // 2]
            dev = [abs(v - a) for v in logs[:i]] + [abs(v - b) for v in logs[i:]]
            ok = sum(min(d, 0.1) for d in dev) / len(dev)
            if best is None or ok < best[0]:
                best = (ok, i, a, b)
        if best and best[0] < 0.015 and abs(best[3] - best[2]) > 0.04:
            _, i, a, b = best
            f0 = f0 * math.exp(a)
            jump = (round(voiced[i][0] - voiced[0][0], 4), round(math.exp(b - a), 4))
        else:
            end_ratio = math.exp(logs[-1])
    hold = 0
    while ip + hold < len(env) and env[ip + hold] > peak * 0.9:
        hold += 1
    c0 = max((c for _, _, c in track), default=0.0)
    return {
        "mono": mono, "sr": sr,
        "attack_s": max(0.001, (ip - start) * hop / sr),
        "decay_s": max(0.01, (tail - ip) * hop / sr),
        "length_s": max(0.05, (tail - start) * hop / sr + 0.02),
        "lead_s": start * hop / sr,
        "centroid_hz": stats["centroid_hz"] or 1000.0,
        "flatness": stats["flatness"] or 0.0,
        "pitch_hz": f0,
        "clarity": round(c0, 3),
        "end_ratio": end_ratio,
        "jump": jump,
        "hold_s": hold * hop / sr,
    }


def _layer(m, source, filt=None, attack=None, decay=None):
    lay = {"id": "fit", "source": source, "length_s": round(m["length_s"], 4),
           "env": {"attack_s": round(attack or m["attack_s"], 4), "decay_s": round(decay or m["decay_s"], 4), "sustain": 0, "release_s": 0.005, "curve": "exp"},
           "gain_db": 0}
    if filt:
        lay["filter"] = filt
    if m["hold_s"] > 0.01:
        lay["env"]["hold_s"] = round(m["hold_s"], 4)
        lay["env"]["decay_s"] = round(max(0.01, lay["env"]["decay_s"] - m["hold_s"]), 4)
    if source.get("freq_hz") and m.get("jump"):
        lay["pitch"] = {"jump_at_s": m["jump"][0], "jump_ratio": m["jump"][1]}
    elif source.get("freq_hz") and abs(m["end_ratio"] - 1) > 0.03:
        lay["pitch"] = {"end_ratio": round(m["end_ratio"], 4), "time_s": round(m["length_s"], 4), "curve": "exp"}
    return lay


def candidates(m):
    c = min(6000.0, max(80.0, m["centroid_hz"]))
    out = []
    for colour in ("white", "pink", "brown"):
        out.append(_layer(m, {"type": "noise", "colour": colour}))
        for mul in (0.7, 1.5, 3.0):
            out.append(_layer(m, {"type": "noise", "colour": colour}, {"type": "lp", "cutoff_hz": round(c * mul, 1), "q": 0.7}))
        out.append(_layer(m, {"type": "noise", "colour": colour}, {"type": "bp", "cutoff_hz": round(c, 1), "q": 1.5}))
    f = m["pitch_hz"]
    if f:
        for wave in ("sine", "triangle", "square", "saw"):
            out.append(_layer(m, {"type": "osc", "wave": wave, "freq_hz": round(f, 2)}))
            out.append(_layer(m, {"type": "osc", "wave": wave, "freq_hz": round(f, 2)}, {"type": "lp", "cutoff_hz": round(c * 1.5, 1), "q": 0.7}))
    for rf in ([f] if f else []) + [c]:
        out.append(_layer(m, {"type": "resonator", "freq_hz": round(rf, 2), "t60_s": round(m["decay_s"], 3), "burst_ms": 5}))
    return out


def _patch(name, layers):
    return {"format": "sfxwright-patch", "version": 1, "name": name, "sr": 44100, "seed": 1, "layers": layers,
            "master": {"peak_dbfs": -1, "normalize": True}}


def score(m, p):
    # render at full rate: a bright wave rendered at 16 kHz aliases and would lose to noise unfairly
    chans, sr = PT.render(p)
    ref = A.Audio(m["sr"], [m["mono"][int(m["lead_s"] * m["sr"]):]])
    # match loudness first: a gain difference would otherwise swamp the shape comparison
    rms = lambda x: math.sqrt(sum(v * v for v in x) / max(1, len(x))) or 1e-12
    g = rms(ref.channels[0]) / rms(A.to_rate(chans[0], sr, m["sr"])[: len(ref.channels[0])])
    test = A.Audio(sr, [[v * g for v in c] for c in chans])
    try:
        r = A.compare(ref, test, max_s=m["length_s"] + 0.05)
    except A.AudioError:
        # a variant that renders too short or silent to measure is simply never the best
        return {"band_db": 99.0, "env_r": 0.0, "lts_db": 99.0, "level_db": 0.0, "score": 1e9}
    r["score"] = round(r["band_db"] + 10 * (1 - r["env_r"]), 3)
    return r


def fit(au, name="fit", refine=True, second_layer=True):
    m = analyse(au)
    tried = []
    for lay in candidates(m):
        p = _patch(name, [lay])
        tried.append((score(m, p)["score"], lay))
    tried.sort(key=lambda t: t[0])
    best_s, best = tried[0]
    if refine:
        for key, path in (("attack", ("env", "attack_s")), ("decay", ("env", "decay_s")), ("cutoff", ("filter", "cutoff_hz"))):
            if path[0] not in best:
                continue
            for mul in (0.5, 0.75, 1.33, 2.0):
                lay = _copy(best)
                lay[path[0]][path[1]] = round(lay[path[0]][path[1]] * mul, 4)
                s = score(m, _patch(name, [lay]))["score"]
                if s < best_s:
                    best_s, best = s, lay
    lay = _copy(best)
    lay["env"]["curve"] = "linear"
    s = score(m, _patch(name, [lay]))["score"]
    if s < best_s:
        best_s, best = s, lay
    layers = [best]
    if second_layer:
        # a tonal body under a noisy transient, or a noise edge on a tonal hit, when that kind is the runner-up
        other = next((lay for s, lay in tried if lay["source"]["type"] != best["source"]["type"]), None)
        if other:
            o = _copy(other)
            o["id"] = "fit2"
            for g in (-12, -6):
                o["gain_db"] = g
                s = score(m, _patch(name, [best, o]))["score"]
                if s < best_s:
                    best_s, layers = s, [best, _copy(o)]
    if second_layer:
        # harvestwright: earshot-fit-modal https://github.com/Leonxlnx/earshot tier A 2026-12-18
        # A struck bell, bar or plate rings at several inharmonic modes; one tone cannot sketch it. Try one decaying
        # sine per sustained peak (up to four), each at its own level, and keep the set if it scores better.
        modes = A.tonal_peaks(m["mono"], m["sr"], hi=7000.0)[:4]
        if len(modes) >= 2:
            ml = []
            for i, md in enumerate(modes):
                lay = _layer(m, {"type": "osc", "wave": "sine", "freq_hz": md["hz"]})
                lay["id"] = "mode%d" % (i + 1)
                lay["gain_db"] = md["level_db"]
                lay.pop("pitch", None)
                ml.append(lay)
            s = score(m, _patch(name, ml))["score"]
            if s < best_s:
                best_s, layers = s, ml
    p = _patch(name, layers)
    p["description"] = "Fitted by sfx.py fit to a sample; a sketch of it, listen before use."
    p["ranges"] = _ranges(layers)
    final = score(m, p)
    p["x-fit"] = {"band_db": final["band_db"], "env_r": final["env_r"], "lts_db": final["lts_db"], "score": final["score"],
                  "measured": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items() if k not in ("mono", "sr")},
                  "candidates": len(tried)}
    return p


def save(p, path):
    import json
    from pathlib import Path
    Path(path).write_bytes((json.dumps(p, indent=2) + "\n").encode("utf-8"))


def _copy(d):
    import json
    return json.loads(json.dumps(d))


def _ranges(layers):
    r = {}
    for i, lay in enumerate(layers):
        base = "/layers/%d" % i
        for k, lo, hi in (("attack_s", 0.7, 1.4), ("decay_s", 0.75, 1.3)):
            v = lay["env"][k]
            r["%s/env/%s" % (base, k)] = [round(v * lo, 4), round(v * hi, 4)]
        if "freq_hz" in lay["source"]:
            v = lay["source"]["freq_hz"]
            r["%s/source/freq_hz" % base] = [round(v * 0.94, 2), round(v * 1.06, 2)]
        if "filter" in lay:
            v = lay["filter"]["cutoff_hz"]
            r["%s/filter/cutoff_hz" % base] = [round(v * 0.8, 1), round(v * 1.25, 1)]
    return r
