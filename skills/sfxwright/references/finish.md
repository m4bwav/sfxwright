# Finishing and engines

Work in WAV or FLAC; encode last. A one-shot is levelled by gain, not compressed. Keep the untouched source and ship the finished copy.

A set that plays side by side (UI clicks, hovers, pickups) is levelled before `finish`: `sfx.py level` measures each file's loudest 50 ms window RMS (whole-file RMS calls a short tick quiet because of its silence), moves it `--strength` of the way to `--target` (0.75 keeps some designed softness; 1 flattens every sound), clamps to 24 dB either way and stops at the `--ceiling` peak. `--offset PATTERN=dB` sets a quieter or louder class by file name, such as hovers 6 dB under. Then `finish` with a ceiling at or above the level ceiling, or it re-peaks each file and undoes the levelling.

| `--dest` | Peak | Rate | Format |
|---|---|---|---|
| game-sfx, unity | -3 dBFS | 48 kHz | wav |
| game-foley | -12 | 48 kHz | wav |
| game-ambience | -14 | 48 kHz | ogg |
| roblox | -3 | 48 kHz | ogg |
| film | -1 | 48 kHz | wav |
| web | -3 | 44.1 kHz | ogg |
| library | -1 | 96 kHz | wav |

These are file-level peak references from one book's practice (Zdanowicz and Bambrick) with no measurement behind them, not delivery specs. Upsampling adds no quality. Use `--keep-ends` on loops.

Film delivery (Holman, *Sound for Film and Television*, 3rd ed., p. 161, 166): resample 44.1 kHz library files to 48 kHz before placing them on picture; unconverted they play about 8.8 percent sharp. Deliver dialogue, music and effects as separate stems (DM&E); when foreign versions are planned, keep creatures and intelligible crowd lines out of the effects stem, since they must follow the dialogue level, and put mutters in effects.

Foreign M&E (Yewdall, *Practical Art of Motion Picture Sound*, 4th ed., p. 502-504): the music-and-effects track must have no holes. Muting the dialogue also removes the footsteps, cloth and ambience recorded with it, so keep production effects split off the dialogue and lay extra foley back in for the M&E. Check it by playing the M&E alone against picture; a rejected M&E is fixed abroad at the producer's cost.

Loudness specs measure whole mixes: EBU R128 -23 LUFS, -1 dBTP; ATSC A/85 -24 LKFS; Sony ASWG-R001 -24 +/-2 LKFS home, -18 +/-2 portable, over at least 30 minutes. None sets a level for one effect. Short files defeat integrated loudness gating. Balance the project by ear.

## Engines

- **Unity:** ADPCM about 3.5:1 for noisy repeated sounds; Decompress On Load for small sounds, where Vorbis costs about 10x in memory; Audio Random Container for playlists. Mixer DSP: lower an Audio Source's Max Distance from the 500 default, since spatializing costs DSP while a listener is in range; send groups to one shared reverb or Duck Volume on a return rather than one per group; a duck needs a soft knee and a release of a few hundred ms, or the bed clicks and pumps. Import by use (Lanham, ch. 11): short and frequent, PCM with Decompress On Load; medium and frequent, or short and rare, ADPCM Compressed In Memory; medium-long and rare but quick to start, Vorbis under 100 quality Compressed In Memory; long beds and music, Vorbis Streaming. Vorbis on a short grunt costs decode CPU for nothing. Check the current manual.
- **Godot:** `AudioStreamRandomizer`: `random_pitch` between 1/value and value, `random_volume_offset_db`; `random_pitch_semitones` sets the same range in semitones.
- **Roblox:** mp3, ogg, wav, flac; under 20 MB and 7 minutes; up to 48 kHz; 2,000 free imports in 30 days with a verified ID, 100 without, so plan variation sets for it; moderation applies; you must hold the rights.
- **Unreal:** MetaSounds has procedural footstep templates.
- **FMOD:** multi instruments with shuffle, scatterer, modulators on pitch and volume.
- **WebAudio (browser games):** make one AudioContext on the first tap or key and start every sound on it. A new one for each sound falls silent: Chrome and Edge ran 50 at once on a desktop, and the 51st sound made no noise and no error (2026-12-23; Firefox played all 120). Overlapping voices add up with nothing to hold them: ten sines at gain 1, 100 random sets, peaked at 4.8 to 7.8 times full scale and clipped about a third of the samples. Divide each voice's gain by the number of voices; at 0.1 each the highest peak was 0.78. Keep the last target set on each AudioParam and call `setTargetAtTime` only when the new value differs by more than 1%. Per-frame calls with the same value pile up automation events and cost CPU for no change.
- **Wwise:** random containers with avoid-repeat, per-trigger randomizers.

Playback contract per sound: `add ... --pitch-range 0.9-1.1 --volume-range-db=-2-0 --no-repeat --dist 0-30 --max-voices 2 --interval 0.2-0.7 --attack 0.5 --release 2.5 --mute-paused`. Start points seen in one shipped game's data: pitch 0.9-1.1 for impacts, 0.95-1.05 for UI and voices, a cap of 1 or 2 voices on loops, a random replay interval for non-looping beds so they never repeat exactly, fades of a few seconds. Unheard here; judge by ear. `validate` warns NO_REPEAT_RULE, NO_DISTANCE, NO_VOICE_CAP and RANGE_ORDER.

`doc --kind impl` writes the sheet. `budget` estimates size and finds removable silence and fake stereo.
