---
date: 2026-12-11
op: build
title: sfxwright-patch JSON format and `sfx.py patch` (0.11.0)
---

Built a versioned JSON synth patch format and renderer. Decisions: a `format` + integer `version` header, readers refuse newer and upgrade older through `UPGRADERS` (Surge's revision idea); named nested keys with units in the names (Tone.js, SFZ), not positional arrays (ZzFX) or normalised 0..1 values (sfxr); one source per layer (procedural-sounds), with a `recipe` source wrapping every existing synth recipe; a Vital-style mod matrix of `{from, to, depth}` rows; typed effect lists; `ranges` by JSON Pointer for `randomize`; unknown keys fail except `x-*`. Reverb is a Schroeder comb/all-pass room because pure-Python convolution of a long IR is too slow. JSON files cannot carry the harvestwright header line, so the schema has it in `$comment` and the starter patches have none. Research: [../research/2026-12-11-synth-patch-formats.md](../research/2026-12-11-synth-patch-formats.md). Unheard.
