"""Played melodies: a short tune of 3, 4, 6, 8 or 12 notes that the player performs on an instrument, and the sound
effect it sets off. The effect is built from the tune's own notes and keeps ringing in them, so music can start under it.

`build` returns the audio and a plain dict, written by sfx.py as NAME.melody.json. That file is the whole contract with a
music tool: notes, beats, tempo, mode, and the second at which the music should enter. Standard library only.
"""
import math
import random
import re

import sfx_synth as S

FORMAT, VERSION = "played-melody", 1
COUNTS = (3, 4, 6, 8, 12)
NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
LETTER = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
MODES = {"dorian": (0, 2, 3, 5, 7, 9, 10), "major": (0, 2, 4, 5, 7, 9, 11), "mixolydian": (0, 2, 4, 5, 7, 9, 10),
         "minor": (0, 2, 3, 5, 7, 8, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10), "lydian": (0, 2, 4, 6, 7, 9, 11)}
# mood: (mode, five playable notes in semitones over the tonic). Five notes fit five buttons, and each set leans on one mode.
MOODS = {"mystic": ("dorian", (0, 3, 7, 9, 12)), "bright": ("major", (0, 4, 7, 9, 12)), "open": ("mixolydian", (0, 2, 5, 7, 12)),
         "sad": ("minor", (0, 3, 5, 7, 12)), "dark": ("phrygian", (0, 1, 5, 7, 12)), "wonder": ("lydian", (0, 4, 6, 9, 12))}
# One bar of rhythm per cell, in beats, by meter and notes per cell.
RHYTHMS = {(4, 3): ((1, 1, 2), (1.5, 0.5, 2), (0.5, 0.5, 3)), (4, 4): ((1, 1, 1, 1), (1, 0.5, 0.5, 2), (1.5, 0.5, 1, 1)),
           (3, 3): ((1, 1, 1), (0.5, 0.5, 2), (1.5, 0.5, 1)), (3, 4): ((1, 0.5, 0.5, 1), (0.5, 0.5, 1, 1), (1, 1, 0.5, 0.5))}
# Interval patterns (semitones) of twelve famous player-performed tunes from one game series. Five notes leave few
# tunes, so a seed can land on one by chance; `generate` skips them and `build` reports a tune given by hand.
KNOWN = ((3, -5, 2, 3, -5), (-3, -2, 5, -3, -2), (4, 2, -6, 4, 2), (-7, 3, 4, -7, 3), (3, 9, -12, 3, 9), (-4, 9, -5, -4, 9),
         (12, -3, -2, 2, -2), (-3, 3, -3, 7, -4, 4, -4), (3, 4, 0, 2), (-2, 0, -7, 9, -2, -4), (3, -3, 7, -4, -3), (-5, 5, -5, 2, 3))
# instrument: partials (ratio, level, decay s or 0 for held), attack s, release s, vibrato cents, scoop cents, breath, General MIDI program
INSTRUMENTS = {
    "ocarina": (((1, 1.0, 0), (2, 0.06, 0), (3, 0.09, 0), (4, 0.01, 0)), 0.035, 0.08, 14, -35, 0.05, 79),
    "flute": (((1, 1.0, 0), (2, 0.42, 0), (3, 0.18, 0), (4, 0.07, 0)), 0.05, 0.09, 18, -12, 0.08, 73),
    "panpipe": (((1, 1.0, 0), (2, 0.05, 0), (3, 0.28, 0), (5, 0.08, 0)), 0.025, 0.1, 6, -20, 0.22, 75),
    "horn": (((1, 1.0, 0), (2, 0.8, 0), (3, 0.55, 0), (4, 0.35, 0), (5, 0.2, 0), (6, 0.1, 0)), 0.07, 0.12, 5, -15, 0.0, 60),
    "harp": (((1, 1.0, 1.1), (2, 0.5, 0.7), (3, 0.3, 0.45), (4, 0.16, 0.3), (5, 0.1, 0.2)), 0.007, 0.6, 0, 0, 0.0, 46),
    "musicbox": (((1, 1.0, 0.9), (2, 0.12, 0.5), (6.27, 0.2, 0.09)), 0.002, 0.7, 0, 0, 0.0, 10),
    "crystal": (((1, 1.0, 1.3), (2, 0.4, 0.8), (3, 0.16, 0.4), (4, 0.08, 0.25)), 0.008, 0.9, 0, 0, 0.0, 9),
}
DEFAULT_EFFECT = {"ocarina": "sparkle", "flute": "dawn", "panpipe": "storm", "horn": "dawn", "harp": "warp", "musicbox": "rewind", "crystal": "sparkle"}


def parse_pitch(text):
    m = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d)", text.strip())
    if not m:
        raise ValueError("cannot read pitch %r; write it like D4, F#4 or Bb4" % text)
    return 12 * (int(m.group(3)) + 1) + LETTER[m.group(1).upper()] + {"#": 1, "b": -1, "": 0}[m.group(2)]


def pitch_name(p):
    return NAMES[p % 12] + str(p // 12 - 1)


def parse_play(text):
    """'A4:1 D4:2 F4' -> [(midi, beats)]; a note without :beats keeps the length before it (1 at the start)."""
    out, beats = [], 1.0
    for tok in text.split():
        p, _, b = tok.partition(":")
        if b:
            try:
                beats = float(b)
            except ValueError:
                raise ValueError("cannot read the length in %r; write it like A4:1.5" % tok)
        if not 0 < beats <= 16:
            raise ValueError("a note lasts more than 0 and at most 16 beats, got %r" % tok)
        out.append((parse_pitch(p), beats))
    if not 3 <= len(out) <= 16:
        raise ValueError("a played melody has 3 to 16 notes, got %d" % len(out))
    return out


def _runs(pitches):
    return tuple(b - a for a, b in zip(pitches, pitches[1:]))


def contains(whole, part):
    return any(tuple(whole[i:i + len(part)]) == tuple(part) for i in range(len(whole) - len(part) + 1))


def known_tune(pitches):
    """True when the melody holds one of the KNOWN tunes at any pitch."""
    return any(contains(_runs(pitches), k) for k in KNOWN)


def generate(seed, count, mood="mystic", tonic=62, meter=4):
    """A seeded melody of whole bars, made of one cell so it can be remembered.

    3: the cell. 4: a four-note cell. 6: the cell twice. 8: a four-note cell, then again with a new ending.
    12: cell, cell, the cell backwards, cell."""
    if count not in COUNTS:
        raise ValueError("--notes takes 3, 4, 6, 8 or 12; for another length write the tune with --play")
    if mood not in MOODS:
        raise ValueError("unknown mood %s; have %s" % (mood, ", ".join(sorted(MOODS))))
    rng = random.Random("melody:%s:%s:%s:%s" % (seed, count, mood, meter))
    palette = [tonic + i for i in MOODS[mood][1]]
    size = 4 if count in (4, 8) else 3
    while True:
        cell = rng.sample(palette, 3)
        if size == 4:
            cell.append(rng.choice([p for p in palette if p != cell[2]]))
        rhythm = rng.choice(RHYTHMS[(meter, size)])
        bars = [cell]
        if count == 6:
            bars = [cell, cell]
        elif count == 8:
            turn = [rng.choice([p for p in palette if p != cell[1]])]
            turn.append(rng.choice([p for p in palette if p not in (turn[0], cell[3])]))
            bars = [cell, cell[:2] + turn]
        elif count == 12:
            bars = [cell, cell, cell[::-1], cell]
        flat = [p for b in bars for p in b]
        if max(abs(i) for i in _runs(cell)) >= 3 and not known_tune(flat) and not known_tune(cell * 2):
            return [(p, float(b)) for bar in bars for p, b in zip(bar, rhythm)]


def clashes(melodies):
    """melodies: [(name, [midi])]. A game listens for the last N notes, so a tune inside another one goes off first."""
    out = []
    for i, (an, a) in enumerate(melodies):
        for bn, b in melodies[i + 1:]:
            (sn, s), (ln, l) = ((an, a), (bn, b)) if len(a) <= len(b) else ((bn, b), (an, a))
            if list(s) == list(l):
                out.append({"short": sn, "long": ln, "why": "the same notes"})
            elif contains(l, s):
                out.append({"short": sn, "long": ln, "why": "%s is inside %s, so it goes off before %s is finished" % (sn, ln, ln)})
    return out


def hz_of(p):
    return 440.0 * 2 ** ((p - 69) / 12.0)


def tone(sr, rng, hz, seconds, instrument="ocarina", level=1.0):
    """One note. Held instruments scoop into the pitch, then a late vibrato; struck ones ring past the note."""
    partials, att, rel, vib, scoop, breath, _ = INSTRUMENTS[instrument]
    n = int((seconds + rel * 3) * sr)
    out, ph = [0.0] * n, 0.0
    parts = [(r, a, d) for r, a, d in partials if hz * r < sr * 0.45]
    norm = level / sum(a for _, a, _ in parts)
    air = S._bp(S._noise(n, rng), hz * 2, 1.5, sr) if breath else None
    for i in range(n):
        t = i / sr
        cents = scoop * math.exp(-t / 0.03)
        if vib and t > 0.22:
            cents += vib * min(1.0, (t - 0.22) / 0.3) * math.sin(2 * math.pi * 5.2 * t)
        ph += 2 * math.pi * hz * 2 ** (cents / 1200.0) / sr
        env = min(1.0, t / att) * (1.0 if partials[0][2] else 1 - 0.18 * min(1.0, t / seconds))  # a breath eases off
        if t > seconds:
            env *= math.exp(-(t - seconds) / (rel / 2.0))
        v = 0.0
        for r, a, d in parts:
            v += a * (math.exp(-t / d) if d else 1.0) * math.sin(ph * r)
        if air:
            v += air[i] * breath * (1 + 3 * math.exp(-t / 0.025))
        out[i] = v * env * norm
    fade = min(n, int(0.02 * sr))
    for i in range(fade):
        out[n - 1 - i] *= i / fade
    return out


def _add(buf, start, x, gain=1.0):
    for i, v in enumerate(x):
        j = start + i
        if 0 <= j < len(buf):
            buf[j] += gain * v


def _scaled(x, peak):
    top = max((abs(v) for v in x), default=0.0)
    return [v * peak / top for v in x] if top else x


def _cut_quiet(x, keep, under=0.004):
    """Drop the end that nobody hears (48 dB down), but keep at least `keep` samples."""
    top, end = max(abs(v) for v in x), len(x)
    while end > keep and abs(x[end - 1]) < top * under:
        end -= 1
    return x[:end]


def _effect(kind, sr, rng, pitches, secs, tail, dry):
    """The effect itself, `secs` long and aimed at its end, where the music enters."""
    n = int((secs + tail) * sr)
    out = [0.0] * n
    chord = sorted(set(pitches))
    if kind == "sparkle":  # the tune's notes climb in glass, faster and faster, and the last lands on the bar line
        steps = [p + 12 * k for k in (0, 1, 2) for p in chord]
        for i, p in enumerate(steps):
            _add(out, int(secs * (i / (len(steps) - 1)) ** 0.6 * sr), tone(sr, rng, hz_of(p + 12), 0.1, "crystal"), 0.35 + 0.65 * i / len(steps))
    elif kind == "dawn":  # notes enter from low to high and swell together
        for i, p in enumerate([chord[0] - 12] + chord):
            at = secs * 0.7 * i / (len(chord) + 1)
            x = tone(sr, rng, hz_of(p), secs - at + tail * 0.3, "flute")
            m = max(1, int((secs - at) * sr))
            _add(out, int(at * sr), [v * min(1.0, j / m) ** 1.5 for j, v in enumerate(x)], 0.5)
    elif kind == "storm":  # wind that whistles the notes, over a thump on the lowest one
        gust = S._noise(n, rng)
        for p in chord:
            band = S._bp(gust, hz_of(p), 45.0, sr)
            _add(out, 0, [v * math.sin(math.pi * min(1.0, j / (secs * 1.25 * sr))) ** 1.5 for j, v in enumerate(band)], 3.0)
        low = hz_of(chord[0] - 24)
        out = _scaled(out, 0.6)
        _add(out, 0, [math.sin(2 * math.pi * low * j / sr) * math.exp(-j / (0.25 * sr)) * min(1.0, j / (0.004 * sr)) for j in range(int(1.2 * sr))], 0.45)
    elif kind == "warp":  # the tune itself, quick, going round and up an octave each time
        step, t, k = secs / 14.0, 0.0, 0
        while t < secs - 0.02:
            _add(out, int(t * sr), tone(sr, rng, hz_of(pitches[k % len(pitches)] + 12 * min(2, k // max(3, len(pitches) // 2))), step, "harp"), 0.4 + 0.6 * t / secs)
            t, k = t + step * (1.35 - 0.7 * t / secs), k + 1
        _add(out, int(secs * sr), tone(sr, rng, hz_of(chord[0] + 24), 0.2, "crystal"), 0.9)
    elif kind == "rewind":  # the end of the tune, backwards, swelling up to the bar line
        m = min(len(dry), int(secs * sr))
        back = dry[len(dry) - m:][::-1]
        _add(out, int(secs * sr) - m, [v * (j / m) ** 1.5 for j, v in enumerate(back)], 1.0)
        for p in chord:
            _add(out, int(secs * sr), tone(sr, rng, hz_of(p + 12), 0.1, "musicbox"), 0.4)
    else:
        raise ValueError("unknown effect %s; have %s" % (kind, ", ".join(EFFECTS)))
    return _scaled(out, 0.7)


EFFECTS = ("sparkle", "dawn", "storm", "warp", "rewind")


def build(notes, sr=44100, seed=1, instrument="ocarina", effect=None, mood="mystic", tonic=62, bpm=96.0, meter=4, bloom_bars=1, tail_bars=1.0):
    """Audio (trigger, bloom, one sample per playable note) and the melody dict. `notes` is [(midi, beats)]."""
    if instrument not in INSTRUMENTS:
        raise ValueError("unknown instrument %s; have %s" % (instrument, ", ".join(sorted(INSTRUMENTS))))
    if mood not in MOODS:
        raise ValueError("unknown mood %s; have %s" % (mood, ", ".join(sorted(MOODS))))
    if not 30 <= bpm <= 300:
        raise ValueError("--bpm takes 30 to 300")
    if bloom_bars not in (1, 2, 3, 4) or not 0 <= tail_bars <= 4:
        raise ValueError("--bloom-bars takes 1 to 4 and --tail-bars 0 to 4")
    effect = effect or DEFAULT_EFFECT[instrument]
    rng = random.Random("bloom:%s:%s:%s" % (seed, instrument, effect))
    beat_s, pitches = 60.0 / bpm, [p for p, _ in notes]
    bars = int(math.ceil(sum(b for _, b in notes) / meter - 1e-9))
    trig_s, bloom_s, tail_s = bars * meter * beat_s, bloom_bars * meter * beat_s, tail_bars * meter * beat_s
    cut = int(trig_s * sr)
    trig, at, rows = [0.0] * (cut + int(1.5 * sr)), 0.0, []  # the last note may ring over the bar line
    for p, b in notes:
        _add(trig, int(at * beat_s * sr), tone(sr, rng, hz_of(p), b * beat_s * 0.9, instrument))
        rows.append({"pitch": pitch_name(p), "midi": p, "beat": at, "beats": b})
        at += b
    trig = _scaled(trig, 0.7)
    fx = _effect(effect, sr, rng, pitches, bloom_s, tail_s, trig[:cut])
    # The bleed: strings tuned to the tune's notes are set ringing by the tune and the effect, and ring on into the music.
    last = trig[max(0, cut - int(meter * beat_s * sr)):cut]
    drive = last + fx
    ring = [0.0] * len(drive)
    for p in sorted(set(pitches)):
        for octave in (0, 12):
            hz = hz_of(p + octave)
            _add(ring, 0, _scaled(S._resonator(drive, hz, max(0.6, 1.2 * tail_s), sr), 1.0), 0.7 if octave else 1.0)
    ring = _scaled(ring[len(last):], 0.4)
    out_n = max(1, int(tail_s * sr))
    edge, body = int(0.03 * sr), len(fx) - out_n
    bloom = [(a + b * min(1.0, i / edge)) * (1.0 if i < body else (1 - (i - body) / out_n) ** 1.5) for i, (a, b) in enumerate(zip(fx, ring))]
    trig = S._finish(_cut_quiet(trig, cut), sr, peak=0.7, fade_ms=20.0)
    bloom = S._finish(_cut_quiet(bloom, int(bloom_s * sr)), sr, peak=0.7, fade_ms=40.0, attack_ms=3.0)
    mode, steps = MOODS[mood]
    palette = sorted(set(pitches) | {tonic + i for i in steps})
    scale = {(tonic + i) % 12 for i in MODES[mode]}
    spec = {"format": FORMAT, "version": VERSION, "seed": seed, "instrument": instrument, "gm_program": INSTRUMENTS[instrument][6], "effect": effect,
            "mood": mood, "tonic": pitch_name(tonic), "mode": mode, "bpm": bpm, "meter": [meter, 4], "notes": rows, "count": len(rows),
            "palette": [pitch_name(p) for p in palette], "trigger_bars": bars, "bloom_bars": bloom_bars,
            "timing_s": {"bloom_at": round(trig_s, 4), "music_at": round(trig_s + bloom_s, 4), "bleed": round(max(0.0, len(bloom) / sr - bloom_s), 4)},
            "off_mode": sorted({pitch_name(p) for p in pitches if p % 12 not in scale}), "known_tune": known_tune(pitches)}
    samples = {pitch_name(p): S._finish(_cut_quiet(tone(sr, rng, hz_of(p), 0.7, instrument), int(0.7 * sr)), sr, peak=0.7, fade_ms=20.0) for p in palette}
    return {"trigger": trig, "bloom": bloom, "samples": samples, "spec": spec}
