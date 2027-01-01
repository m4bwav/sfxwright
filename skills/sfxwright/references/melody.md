# Played melodies

A tune of 3, 4, 6, 8 or 12 notes that the player performs on an in-game instrument, and the sound effect it sets off. The effect is made of the tune's own notes and rings on past the bar where music enters, so a song can start under it.

```
SFX melody --notes 6 --instrument ocarina --seed 7 --samples --out songs/ --name rain_call
SFX melody --play "A4:1 E4:1 G4:2" --instrument harp --mood mystic --out songs/    # your own tune, 3 to 16 notes
SFX melody --check songs/*.melody.json                                             # which tunes set each other off; exit 3
```

It writes `_trigger.wav` (the tune), `_bloom.wav` (the effect), `_preview.wav` (both), with `--samples` one `_note_*.wav` per playable note for the player's own input, and `NAME.melody.json`.

| Choice | Values |
|---|---|
| `--notes` | 3: one cell. 4: one four-note cell. 6: a cell twice. 8: a cell, then again with a new ending. 12: cell, cell, backwards, cell. Always whole bars |
| `--instrument` | ocarina, flute, panpipe, horn (held, with breath and late vibrato); harp, musicbox, crystal (struck, they ring) |
| `--effect` | sparkle: the notes climb in glass and land on the bar line. dawn: they swell in from low to high. storm: wind whistles them over a low thump. warp: the tune races upward. rewind: its end plays backwards. The default follows the instrument |
| `--mood` | five playable notes and the mode behind them: mystic (Dorian), bright (major), open (Mixolydian), sad (minor), dark (Phrygian), wonder (Lydian). `--tonic` moves them |
| `--bloom-bars`, `--tail-bars` | bars until the music enters; how far the effect rings on into it |

## Rules

- **Tunes of different lengths collide.** A game listens for the last N notes, so a 3-note tune inside a 6-note one goes off first. Run `--check` over every tune of the game.
- **Few notes means few tunes.** Five notes leave so few short tunes that a seed can land on a famous one. Seeded tunes skip twelve well-known ones at any pitch. A tune given with `--play` gets a warning; it does not know other tunes, so ask whether yours is borrowed.
- **The effect hides the player's timing.** Players are never on the beat. Start the effect when the last note is recognised; from there everything runs on the clock. Or replay the tune in time first, with `_trigger.wav`.
- Play the input from the `_note_` files, never from `_trigger.wav`, so a wrong note sounds wrong at once.
- `check --key` has no name for the modes; give the notes, for D Dorian `--key D,E,F,G,A,B,C`. NOISE_FLOOR on a panpipe is its breath, and CLICK on `warp` was read by hand once and was no click.

## The file

`NAME.melody.json`: `format` "played-melody", `version` 1, `tonic`, `mode`, `bpm`, `meter`, `notes` (`pitch`, `midi`, `beat`, `beats`), `palette`, `instrument`, `gm_program`, `trigger_bars`, `bloom_bars`, `timing_s` (`bloom_at`, `music_at` from the first note; `bleed`, how long the effect still sounds under the music), `files`. musicwright reads it: `mw.py carry NAME.melody.json --out song/` writes the piece that grows out of the tune.

Nobody has judged these sounds by ear yet.
