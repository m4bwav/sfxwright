<!-- harvestwright: m1ckc3s-procedural-sounds https://github.com/m1ckc3s/procedural-sounds tier A 2026-12-11 -->
# Synth patch formats: what to borrow for sfxwright-patch

Research for `sfx.py patch` (0.11.0), 2026-12-11. Evidence labels as in the 2026-11-06 survey: **[read]** fetched this pass, **[recall]** general knowledge, not rechecked.

## Formats looked at

| format | shape | what we took | what we left |
|---|---|---|---|
| procedural-sounds patches (m1ckc3s, MIT), https://github.com/m1ckc3s/procedural-sounds `lib/audio/patch.ts` [read 2026-12-11] | a patch is one layer or `{layers: [...]}`; layer = source (oscillator with fixed or start/end frequency and optional FM ratio/depth, or white/pink/brown noise) + envelope (decay required, curve option) + gain + delay + filter(s) with their own attack/peak/decay envelope + reverb/delay effects | layers of one source each, sweep as start/end, filter with envelope, noise colours, FM as ratio and depth | it has no version field and no ranges or units; we add both. Code not copied; read as data only |
| sfxr / jsfxr, https://github.com/chr15m/jsfxr [recall] | flat object of about 24 named params (`wave_type`, `p_env_attack`, `p_env_sustain`, `p_env_punch`, `p_base_freq`, `p_freq_ramp`, `p_arp_mod`, `p_arp_speed`, `p_duty`, `p_lpf_freq`, `p_hpf_freq`, ...), mostly normalised 0..1 | the pitch jump (arpeggio) and duty; mutate-by-amount for variations | normalised 0..1 values hide units; one voice only |
| ZzFX, https://github.com/KilledByAPixel/ZzFX [read 2026-12-11, names recall] | positional array of about 20 numbers (volume, randomness, frequency, attack, sustain, release, shape, shapeCurve, slide, deltaSlide, pitchJump, pitchJumpTime, repeatTime, noise, modulation, bitCrush, delay, sustainVolume, decay, tremolo, filter) | bitcrush, tremolo as a mod, hold stage, per-play randomness idea (our `ranges`) | positional arrays cannot grow safely and are unreadable without the table |
| Tone.js, https://tonejs.github.io/docs/ [recall] | nested option objects (`oscillator: {type}`, `envelope: {attack, decay, sustain, release, attackCurve}`, `filterEnvelope: {baseFrequency, octaves}`), `toJSON()` / `set()` | nested named objects, ADSR with a curve name, filter envelope | octave-based filter envelope; we use `to_hz`, simpler to read |
| Web Audio API, https://www.w3.org/TR/webaudio/ [recall] | node graph: sources, BiquadFilter, Gain, StereoPanner (equal-power), Delay, Convolver; AudioParam automation (`setValueAtTime`, `exponentialRampToValueAtTime`) | equal-power pan, linear/exp ramps as the two curves, a fixed chain per layer | a free graph is too much for an agent to write and check |
| Vital `.vital` preset (JSON) [recall] | `settings` flat map plus `modulations: [{source, destination, ...amount}]` | the mod matrix as a list of `{from, to, depth}` rows | hundreds of flat keys |
| Surge XT `.fxp` [recall] | binary chunk wrapping XML; patch streaming revision number with upgrade code on load | a revision integer with upgrade steps on load | binary wrapper |
| SFZ opcodes, https://sfzformat.com/ [recall] | flat `opcode=value` with units in names (`ampeg_attack`, `cutoff`, `fil_type=lpf_2p`, `lfo01_freq`, `pan` -100..100) and ignore-unknown-opcodes by convention | units in key names | sample-playback focus |
| Csound / Faust [recall] | orchestras and block diagrams | t60-based resonators and colour noise, already in `sfx_synth` | languages, not data |
| JSON Schema versioning, https://json-schema.org/ [recall] | `$id` per version; `const` on a version field; `x-` extension keys as in OpenAPI | `format` + `version` const, `$id` with the version, `x-*` kept and ignored | |

## Decisions

1. **Self-describing header**: `"format": "sfxwright-patch", "version": 1`. Readers refuse newer versions by name and upgrade older ones step by step (Surge's revision idea). Additive optional keys never bump.
2. **Named, nested keys with units in the name** (Tone.js nesting, SFZ unit names), not positional arrays (ZzFX) or 0..1 normalised values (sfxr).
3. **Layers with one source each** (procedural-sounds). Sources are a registry: `osc`, `noise`, `resonator`, and `recipe`, which wraps every existing `sfx_synth` recipe, so physical models join a patch without new code.
4. **Mod matrix as rows** (Vital): `{from, to, depth}`; destinations pitch, amp, cutoff, pan with documented depth units.
5. **Effects as an ordered list of typed objects**, per layer and on the master; a registry for new ones.
6. **`ranges` by JSON Pointer** for `randomize` (sfxr mutate, ZzFX randomness), so a patch says how far it may vary.
7. **Strict on unknown keys, except `x-*`** (OpenAPI practice): typos fail, extensions survive.
8. **Ear safety**: a static check of loud, long, bright layers and runaway feedback before anyone hears it.

Reverb is a small Schroeder room (Schroeder, "Natural sounding artificial reverberation", JAES 10(3), 1962) rather than `edit --op convolve`: pure-Python convolution with a second-long IR is too slow for a render step.
