---
name: sfxwright
description: "Plan, make, edit, check and document sound effects for games, film, video and apps, keeping each file's source and licence on disk. A brief, shot list or game event list becomes a sound list; sounds come from procedural recipes with no model, any reachable ComfyUI, hosted APIs or CC0 libraries; variation sets, ambience loops, layers, footstep sequences, seeded 8-bit sounds and waveform videos with a moving playhead are built by script; measured checks catch clipping, clicks, DC, cut ends, padding and bad seams; `ship` answers 'can we ship this?'. Use whenever a project needs a sound effect or foley: 'I need a door creak', 'sound list for my game', 'footsteps on gravel', 'add sound to this cut', 'a tune the player plays casts a spell', 'can I use this Freesound file commercially', 'which AI model for SFX'. Also first for any request to recreate a sound from a named film or a famous trademarked sound. Whole music cues and songs are musicwright; voices are voicewright. Also 'refresh sfxwright'."
license: MIT
metadata:
  version: 0.39.0
---

# sfxwright

Outcome: every sound is a row in a `sounds.json` list with its event, layers, variations, length, route and status, and every file records its source, model, prompt, seed, licence and edits. Numbers catch faults; a person's ear decides. Say which sounds nobody has heard.

`SFX` means `python scripts/sfx.py` from this folder (run it, do not read it; `sfx_audio.py` and `sfx_synth.py` are its modules). Read one reference when its step needs it.

## Step 0: freshness

Read `evergreen.json`. If `contradiction` is set or today is on or after `next_due`, say so in one line, do the task, then run `evergreen-refresh`. Read the source page again before you rely on a claim there that is older than its `recheck_days`. The `ai-sfx` everscout beat feeds refreshes when present.

## Step 1: rights first

- A sound from a named film or show, or a famous sound mark (lightsaber, THX Deep Note, NBC chimes, Intel bong, MGM lion, Netflix ta-dum): decline the copy in one sentence and offer an original built from acoustic traits. Do not put the title or name in a prompt or file: [references/rights.md](references/rights.md).
- `commercial` in the list decides which sources are allowed. If the user has not said, set `--commercial yes`, the stricter reading, and say so in one line; do not stop to ask.
- A file with no known licence does not go into a commercial project. Find its source or replace it. Never guess a licence.
- Never train a model on, or feed into training, Sonniss, BOOM or A Sound Effect files.

## Step 2: plan

`SFX init sounds.json --project NAME --use game --commercial yes`, then `SFX add` per sound. A film cut, game design or plain description all end here: [references/plan.md](references/plan.md). For anything with axes (surface, force, size), run `SFX plan --axis surface=6 --axis force=3 --variations 4 --budget 100` before committing to files. For a busy game, `SFX voices sounds.json --log calls.csv --pool 32` shows which sounds a full voice pool drops. Format: [references/format.md](references/format.md).

## Step 3: pick the route

By job, licence and hardware: [references/routes.md](references/routes.md). Run `SFX doctor` once. Say the pick and why in one line. Installing a node, engine or large model, and any paid API call, needs the user's yes first; use what is present meanwhile. Nothing reachable is not an error: `SFX synth` needs no model, and `SFX gen --workflow-out` hands over a workflow.

## Step 4: make

```
SFX synth list                          # every recipe, its parameters and materials
SFX synth --ask "rain on a tin roof"   # plain words to recipe and params; exit 2 means none fits, use gen
SFX synth footstep --param surface=gravel --takes 6 --out takes/ --name step   # also leaves; --param foot=paw for an animal
SFX synth retro --seed 7 --out a.wav --mp4 a.mp4   # MP4 preview: waveform + synced playhead
SFX synth retro --twice; SFX synth retro --range 12   # determinism; spread over seeds, samey flag
SFX synth riser --param seconds=2 --param curve=3   # also downlifter, subdrop; --param shepard=1 for an endless rise
SFX melody --notes 6 --instrument ocarina --seed 7 --out songs/   # a tune the player performs and the tuned effect it sets off
SFX patch render patches/coin.json --out coin.wav   # JSON synth patch; also validate, check, randomize --seed N --amount 0.3, starters --out DIR
SFX gen "heavy wooden crate dropped on concrete, dead room" --seconds 2 --takes 4 --out takes/ --name crate
SFX gen --from picked.flac --takes 6   # variations of a take; gen "WORDS" --from sketch.wav: its timing and pitch curve, your words
SFX library found.wav --licence cc0 --library Freesound --title "..." --url ...
SFX library made.wav --type generated --model "NAME" --licence apache-2.0 --prompt "..." --seed 7   # made with a model outside this tool
SFX find sketch.wav library/ --segments   # search a library by sound (a take, a sketch or a vocal imitation); takes inside long files too
SFX register sounds.json crate takes/crate_01.flac
```

A sound built from layers, envelopes, sweeps, LFOs and effects goes in an `sfxwright-patch` JSON: [references/patch.md](references/patch.md). Start from `patch starters`; `patch check` flags loud, long, high layers. To turn a recorded sound into a patch you can vary, `SFX fit sample.wav --render fit.wav`; to hear or arrange takes in Audacity or LMMS, `SFX daw export|open`; provenance into the WAV, `SFX daw bext`: [references/daw.md](references/daw.md).

A tune of 3, 4, 6, 8 or 12 notes that the player performs (an ocarina song, a spell, a door code), its effect in the same notes, and the check for tunes that set each other off: [references/melody.md](references/melody.md). musicwright's `mw.py carry` turns it into the song.

Retro sounds that must obey a real chip (NES, Game Boy, SNES, Genesis, C64 SID, Apple II speaker, PC speaker, AdLib OPL2, Sound Blaster, Amiga Paula): synthesis detail in [references/chip-era.md](references/chip-era.md); seeded, limit-checked takes come from procwright `sfx --chip NES`, `--chip GB`, `--chip SNES`, `--chip GEN`, `--chip SID`, `--chip APPLE2`, `--chip PCSPK`, `--chip OPL2`, `--chip SB` or `--chip PAULA`.

Style kits (which UI or launch roles to plan, which a calm style leaves out, relative levels): [references/kits.md](references/kits.md).

Prompts name source, material, space and time, not a story. A requested length is a maximum, so expect padding. Fish seeds before changing words. Never ask a model for a walk cycle: make single steps, then `SFX sequence`.

## Step 5: edit

`SFX edit` (tidy, trim, fade, gain, peak, pitch, stretch, reverse, convolve, dc, compress, softclip, highpass, lowpass, bell), `layer`, `vary`, `sequence`, `loop`, `place`, `record-sheet` (plan for sounds with a record route), `tone` (steady quiet stretch, optional fill; compare with `check --tone-match`), `pop` (add or `--verify` head and tail 2 pops on a stem), `scene` (move mono sources through a room by a JSON plan: pan, distance, reverb send, `events` scattered at a rate per category, or world places heard from a moving camera track; [references/plan.md](references/plan.md#scene-plans)). Recipes and what each edit costs: [references/edit.md](references/edit.md). Pitch is varispeed by default; a stretch smears an impact. Edits carry provenance forward, and a no-derivatives source refuses them. Never copy or rename a sound by hand: the sidecar stays behind. Write to the final name with `edit`, `finish` or `synth --out`.

## Step 6: check every batch

```
SFX check takes/*.flac --seconds 2     # readings and flags per file
SFX check takes/*.wav --mono           # phase loss when summed; on for 3D sounds (stereo also flags HAAS_ECHO)
SFX check bed.wav --noise              # a noise buffer repeating
SFX check ui/*.wav --key "A minor"     # a steady pitch off the music's key (OFF_KEY); or notes --key A,C,E
SFX set takes/step_*.wav --force       # near-duplicates, outliers, level spread; --force: louder must be brighter
SFX timing walk.wav                    # too even, or one sample repeating
SFX compare ref.wav copy.wav           # a re-encoded or re-synthesized copy against its reference: band_db, env_r
SFX compare ref.wav take1.wav --model-floor take2.wav   # judge only the gap above two seeds' own distance; fit --floor does it itself
SFX mixtest --hits hits/ --bed bed.wav --seed 1 --out mt/ && SFX onsets mt/mix.wav --truth mt/truth.json   # onset recall per SNR band
SFX avsync --video cut.mp4 [--audio mix.wav] --fps 24   # sound against picture: lag_ms, match rate, LATE/EARLY/LOW_MATCH
SFX sheet takes/*.wav --out sheet.png  # look at the waveforms
```

A set of one-shots that must sit at one loudness (UI sounds, pickups): `SFX level takes/*.wav --out levelled/ --target -18 --strength 0.75 --offset 'hover_*=-6'`. It reads loudness as the loudest 50 ms window, so a short tick is not called quiet for its silence, pulls each file 75 % of the way, and never passes the peak ceiling. Any variation set always gets `set`. A flag means listen; it is not a verdict, and a clean result does not mean a sound is good. Waive what the brief wants (`--waive CLICK` for crackle). What each number means and what it was calibrated on: [references/thresholds.md](references/thresholds.md).

## Step 7: listen

Numbers cannot say whether a sound suits its picture or a set reads as one object. Put picks on an askwright page when present, level-matched (`SFX review --match`) and blind, with picture for film. Real against made: `SFX review --blind --pairs real.wav,made.wav ... --out kit/ --seed N` writes balanced A/B trials, a sealed `key.json` and a `clean.json` safe to open; `SFX review --score kit/ --answers ABBA...` prints hits and a binomial p. Otherwise give a labelled file list and plain questions. Record what was heard in the take's `heard` field and mark the pick `picked: true`.

## Step 8: finish and document

`SFX finish in out --dest game-sfx`: gain only, then encode last. An unknown destination is an error: ask. Use `mw.py master` when musicwright is present and a whole mix needs a loudness target. Engines and destinations: [references/finish.md](references/finish.md).

`SFX doc sounds.json --kind cue|impl|credits`, then `SFX ship sounds.json`. Report BLOCKED, CHECK or CLEAR with the reasons, attribution owed and store disclosure. It is a record, not legal advice.

Demo sounds on a GitHub README or wiki: MP4 over a waveform, uploaded as an attachment, per wikiwright's [audio-players.md](https://github.com/m4bwav/wikiwright/blob/master/skills/wikiwright/references/audio-players.md).

## Output

The route, the list path, flags per batch, what was heard and by whom, and the `ship` answer when anything is going out.

## Rules

- Never call a generated sound recorded or AI-free. `ship` lists what needs disclosure.
- Music with notes, key and tempo goes to musicwright, except a short played tune and its effect (`melody`); dialogue and its room tone go to voicewright or cinewright.
- Samples published with the plugin must have clear rights.

## While working: capture learnings

If the user corrects you, an error repeats, or a workaround turns up, add it to [LEARNINGS.md](LEARNINGS.md). If it proves a rule wrong, fix the rule, log it in [CHANGELOG.md](CHANGELOG.md) and set `contradiction` in `evergreen.json`.

## Maintenance

Evergreen unit, tier `fast`; state in `evergreen.json`. See [MAINTENANCE.md](MAINTENANCE.md), [RESEARCH.md](RESEARCH.md), [TESTS.md](TESTS.md), `evals/`.
