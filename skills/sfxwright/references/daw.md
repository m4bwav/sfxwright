# Editors and fitting samples

## Open-source editors (`SFX daw`)

```
SFX daw detect                                         # paths to Audacity, LMMS, Ardour, or null
SFX daw export takes/*.wav --out session [--to audacity|lmms|all] [--gap 0.5]
SFX daw open takes/*.wav --to audacity|lmms|ardour --out session
SFX daw bext takes/*.wav [--description TEXT]          # provenance into the WAV itself
```

All of it is optional. With no editor installed, `export` still writes the files.

| app | what `export` writes | status |
|---|---|---|
| Audacity | `takes.lof` (each take on its own track at its offset) and `labels.txt` (a label track: start, end, name) | Audacity 4.0.2 opens; `.lof` import in 4.x not yet confirmed. `.aup3` is an undocumented SQLite store and is never written. |
| LMMS | `takes.mmp`: one AudioFileProcessor track per take, a note at its start | LMMS 1.2.2 loads it and `lmms --render takes.mmp --output out.wav` puts the takes at their offsets (second take measured at 0.787 s for 0.791 s). |
| Ardour | nothing; `open` starts Ardour, then Session > Import | Its session XML changes between versions, so it is not generated. Not on winget; set `SFX_ARDOUR`. |

`detect` looks on PATH, in Program Files and in /Applications. Point it at another install with `SFX_AUDACITY`, `SFX_LMMS` or `SFX_ARDOUR`.

`bext` writes a Broadcast Wave description (256 characters), originator and date before the data chunk, and replaces an old one. Without `--description` it uses the sidecar: type, recipe, seed, licence, library, author. Editors that read BWF show it in their file browser.

Audacity cannot be scripted headless (its pipe needs the GUI open), so it is for listening and hand edits. LMMS can render headless, so it can be a step in a script.

## Fitting a sample (`SFX fit`)

```
SFX fit recorded.wav --out recorded.patch.json --render recorded.fit.wav [--quick]
SFX patch randomize recorded.patch.json --seed 3 --amount 0.3 --out v3.json
```

`fit` turns a recorded or downloaded one-shot into an `sfxwright-patch` ([patch.md](patch.md)): a small formula that can be varied, retimed and regenerated. It is a sketch of the sound, not a copy.

1. Measure at 16 kHz on the first 3 s: attack (start to peak), hold (time above 90 % of peak), decay (peak to 1 %), spectral centroid and flatness. Pitch is read at the file's own rate every 10 ms (autocorrelation, 25 ms window, shortest strong period wins so a multiple of the period does not halve the pitch). A track that sits on one pitch and then another is a jump (`jump_at_s`, `jump_ratio`, the sfxr arpeggio); otherwise the last over the first is a glide.
2. Try about 25 one-layer shapes: three noise colours, unfiltered, low-passed at 0.7, 1.5 and 3 times the centroid, or band-passed; four waves at the pitch, with and without a low-pass; a resonator at the pitch and at the centroid.
3. Score each against the sample with `compare` after matching loudness: `band_db + 10 * (1 - env_r)`, lower is closer. Refine the best by scaling attack, decay and cutoff, and try a linear envelope.
4. Add the best layer of the other kind (noise under a tone, or a tone under noise) at -12 or -6 dB if it lowers the score.
5. Write `ranges` around the fitted values so `randomize` stays near the sample.

The scores land in `x-fit` with every measurement. On the six patch starters rendered and fitted back: band_db 3.6 (hover) to 8.5 (error), env_r 0.80 to 1.0, 2 to 4 s each. Tones get an oscillator, noise sweeps get noise. It does not yet fit LFOs, filter sweeps, FM or effects, so a whoosh's moving band comes out as a still one. Nothing fitted has been heard; listen beside the sample before use.

Rights: a fitted patch is derived from the sample. A sample under a no-derivatives or no-AI licence stays that way (see [rights.md](rights.md)); fit your own recordings or CC0.
