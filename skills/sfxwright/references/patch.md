<!-- harvestwright: m1ckc3s-procedural-sounds https://github.com/m1ckc3s/procedural-sounds tier A 2026-12-11 -->
# sfxwright-patch: the JSON synth patch format

A patch is a JSON file that `sfx.py patch` renders to a WAV. Schema: [../schema/sfxwright-patch.schema.json](../schema/sfxwright-patch.schema.json). Starters: [../patches/](../patches/) (`ui_click`, `ui_hover`, `ui_confirm`, `ui_error`, `coin`, `whoosh`).

```
SFX patch starters --out patches/                 # copy the starters
SFX patch validate my.json                        # errors list; ok false if any
SFX patch check my.json                           # ear-safety flags
SFX patch render my.json --out my.wav [--seed N] [--sr 48000]
SFX patch randomize my.json --seed 3 --amount 0.3 --out my_v3.json
```

## Top level

| key | meaning |
|---|---|
| `format` | always `"sfxwright-patch"`; anything else is refused |
| `version` | whole number, now 1 |
| `name`, `description` | text; `name` also salts the noise seeds |
| `sr`, `seed` | sample rate (default 44100) and default seed (1) |
| `layers` | list, at least one; each renders alone then sums at `start_s` |
| `lfos` | object of named LFOs: `wave`, `rate_hz`, `delay_s`, `duty` |
| `mods` | mod matrix rows `{"from": lfo, "to": "<layer id>.<dest>", "depth": n}` |
| `fx` | master effects chain, applied to each channel in order |
| `master` | `gain_db`, `peak_dbfs` (ceiling, default -1), `fade_ms` (end fade, default 5), `normalize` (default true: peak to the ceiling) |
| `ranges` | JSON Pointer (RFC 6901) to a number, mapped to `[low, high]`; used by `randomize` |

Units sit in the key names: `_s` seconds, `_hz` hertz, `_db` decibels, `_dbfs` decibels full scale, `_cents`. Ratios and 0..1 levels carry no suffix.

## Layer

- `id` (letters, digits, `_`, `-`), `start_s`, `length_s` (required except for a recipe source), `gain_db` (-96..24), `pan` (-1..1, constant-power).
- `source.type`:
  - `osc`: `wave` sine, square, saw, triangle, pulse; `freq_hz`; `duty` (pulse); `detune_cents`; `fm` `{ratio, depth}` (sine modulator, depth as a fraction of the carrier).
  - `noise`: `colour` white, pink, brown.
  - `resonator`: a noise burst (`burst_ms`) rings a two-pole resonator at `freq_hz` for `t60_s`.
  - `recipe`: any `sfx.py synth list` recipe with `params` and an optional `seed`; its length is its own.
- `env`: `attack_s`, `hold_s`, `decay_s`, `sustain` (0..1), `release_s` (taken from the end of the layer), `curve` linear or exp (default exp).
- `pitch`: `end_ratio` reached at `time_s` with `curve`, then `jump_ratio` from `jump_at_s` (the sfxr arpeggio). Applies to sources with `freq_hz`.
- `filter`: `type` lp, hp, bp; `cutoff_hz`; `q`; `env` `{to_hz, time_s}` sweeps the cutoff exponentially. A trapezoidal state-variable filter, so sweeps stay stable.
- `fx`: per-layer chain.

## Mod destinations

| dest | depth unit |
|---|---|
| `pitch` | semitones at LFO peak |
| `amp` | 0..1: how far the LFO dips the level (tremolo) |
| `cutoff` | octaves |
| `pan` | pan units, clamped to -1..1 |

## Effects

| type | keys |
|---|---|
| `distortion` | `drive` (0.1..50), `mix` |
| `bitcrush` | `bits` (1..24), `rate_hz` (sample hold) |
| `delay` | `time_s`, `feedback` (0..0.95), `mix`; adds its tail |
| `reverb` | `seconds` (decay to -60 dB), `mix`, `damp`; four combs and two all-passes |

## Extending it

- Any key starting `x-` is kept by `randomize` and ignored by the renderer, at any level. Put tool or editor data there (`x-editor`, `x-notes`). Other unknown keys are errors, so typos surface.
- New source or effect types: `sfx_patch.register_source(name, render, check)` and `register_effect(name, render, check)`. Add the type to the schema's `allOf` list in the same change; a test checks the two agree.
- A breaking change bumps `version`. The reader refuses newer versions by name and upgrades older ones through `UPGRADERS[n]` (n to n+1) one step at a time. Additive optional keys do not bump the version.
- The schema `$id` carries the version (`...v1.schema.json`), so a v2 schema sits beside v1.

## Ear safety (`patch check`)

| flag | when |
|---|---|
| `LOUD_LONG_HIGH` | a bright layer (osc at 3 kHz or more, or a square/saw/pulse at 1.5 kHz or more, white noise not low-passed, or a high-pass at 3 kHz or more) held at least 1 s with sustain 0.3 or a decay of 1 s, above -12 dB |
| `RUNAWAY_FEEDBACK` | a delay with feedback 0.85 or more |
| `LONG_UI` | a patch named ui, click, hover, confirm, error or blip longer than 0.8 s |

A flag means listen, not reject.

## Where the ideas came from

See [../../../ai-docs/research/2026-12-11-synth-patch-formats.md](../../../ai-docs/research/2026-12-11-synth-patch-formats.md).
