# Changelog

What was learned on the way: [LEARNINGS.md](LEARNINGS.md); test runs: [TESTS.md](TESTS.md); the rules themselves: [SKILL.md](SKILL.md); sources: [RESEARCH.md](RESEARCH.md).

## 0.39.0, 2027-01-01

- `synth footstep surface=gravel` (shoes): single stones crack in it, and a step lasts about 0.6 s with three contacts instead of 0.4 s of even noise. Old gravel files cannot be made again with this version; leaves and paws are the same sample for sample. Because: recordings of gravel have 4 to 23 cracks a second and the recipe had none (R-20270101-4). Nobody has listened to it yet.
- references/routes.md: two ComfyUI packs load MOSS-SoundEffect v2, which we had denied; a small model for browsers. references/rights.md: Mirelo's rules on its marks and on credit (R-20270101-5).
- Entries 0.13.0 to 0.28.0 moved to `ai-docs/changelog-0.13-to-0.28.md`. Because: the folder was 1 KB from its size limit.

## 0.38.0, 2027-01-01

- `synth squeal`: hinge, brake and glass are rebuilt. A hinge slides, drops to half its rate and breaks up into ticks; a brake cries briefly over a wheel that slows down; a glass swells, beats as the finger goes round and rings on. The old files of these three cannot be made again with this version; chalk, which passed, is the same sample for sample. Because: the three failed a listen on 2026-12-11, and next to recordings they were steady organ tones (R-20270101-2). Nobody has listened to the new ones yet.
- `synth squeal`: `seconds` has its own default per kind (hinge 1.8, brake 1.6, glass 3.5, chalk 1.2) and must lie in 0.2 to 60. Because: a brake stops and a glass rings on, which 1.2 s has no room for.
- references/routes.md: MOSS-SoundEffect v2 drew 4 to 4 with SA3 Medium in a blind test, so the default stays (R-20270101-3).

## 0.37.0, 2027-01-01

- New `melody`: a tune of 3, 4, 6, 8 or 12 notes (or your own, 3 to 16) that a player performs on one of seven synthesized instruments, and a sound effect built from its notes that peaks where music enters and rings on into it. It writes a `.melody.json` that musicwright's `mw.py carry` reads. Because: user request, after a game whose ocarina tunes set off effects that turn into songs (R-20270101-1). Nobody has listened to it yet.
- `melody --check`: finds tunes that hold one another. Because: a game compares the last notes played, so the shorter tune goes off first; seeds 7 of `--notes 3` and `--notes 4` did this in the first try.
- Seeded tunes skip twelve well-known ones at any pitch, and `--play` warns about them. Because: five notes leave few short tunes, and a seed would land on one by chance.

## 0.36.1, 2026-12-25

- `scene`: a `camera.json` whose matrices are written column by column, or that lacks frames in between, is refused with a line that says so; both were taken silently and gave a wrong track. An empty one says "no frames". Because: an independent check of 0.36.0 (40 sources over 200 frames with yaw, pitch and roll: worst bearing error 0.017 degrees at the five decimals such files are written with).

## 0.36.0, 2026-12-25

- `scene`: the `listener` can be the `camera.json` that polywright writes for a shot (`pw.py camplan`, `crowd`, `duel`), so picture and sound share one camera. Because: such a file was refused for its `size` and `sensor_mm`, and its matrices would have been refused next; a track had to be converted by hand.

## 0.35.0, 2026-12-25

- `scene`: a `listener`, the track of a moving and turning camera or head, one row per film frame as CSV or JSON. Sources with `pos` or `path`, and `events` with `pos`, stay in the world and are heard from it. The track holds a place, a right axis and a forward axis, so no axis convention can mirror the sound. Because: keys had to be worked out by hand for each source, and eight of them still missed the bearing by 2 to 19 degrees RMS on three paths. A script that writes a key per frame gets the same angles, but not the cut (after audio.py of squirrel-view by Zambrini, MIT, https://github.com/Zambrini/squirrel-view-opus-5-6; written fresh).
- `scene`: camera cuts are found in the track, or given as `cuts`. The sound changes sides within 10 ms, and with `doppler` two readings cross over. Because: a jump of 12 m drawn as motion swept the sound across for 30 ms and bent a 500 Hz tone by 263 Hz; now 7 ms and 24 Hz.
- `scene` refuses to write over a file it did not make, an input, or its own output that was changed since. A plan with a key given twice, NaN, null or a word where a number belongs gets one line that says so. Because: `--out` with the name of a source destroyed it, and null ended in a traceback. An input is every file the plan names, also an event file that this seed did not draw, and the sidecars beside them.
- `scene`: what 0.34.0 rendered and this version refuses, on purpose: `doppler` or `loop` other than true, false, 1, 0 or null (`"no"` counted as yes); true or false as a number of decibels or seconds; a word as `send_db` in a room without reverb; more than 240 dB of gain; `active` that ends before it starts; a duration over 3 hours or under one sample; `--sr` outside 1000 to 384000 and `--width` outside 0 to 4. `pos`, `path` and `listener` were ignored before and have a meaning now. All else was replayed against 0.34.0: 1,040 plans with 0 or null in each field; the 784 that rendered then give the same samples and report now. New: `"send_db": null` is the default level instead of a traceback.
- `synth footstep`: `surface=leaves`, many cracks of a millisecond over a rustle (same source, for the cracks; count, length and band were set on public-domain field recordings, R-20261225-1). The fast flutter of the source's rustle was left out: the recordings fitted better without it. Single cracks are held to 18 dB over the RMS, because one loud crack set the level of a take and the takes of a set lay 3 to 7 dB apart. `check` flags CLICK on many takes, which is the cracks. Nobody has listened to it yet.
- `synth footstep`: `foot=paw`, one light contact with nail ticks, `claws` 0 to 1. Nobody has listened to it, and no recording was found to check it against. No moss surface: a paw on snow through a low-pass comes close to it.
- `synth footstep` refuses an unknown `state` and a `weight` outside 0 to 2. Because: `state=hop` gave a walk without a word. The six older surfaces sound the same as before, sample for sample.
- `synth --ask` knows leaves, leaf litter, paws, dogs and cats as walkers. Because: "footsteps in dry leaves" gave gravel.

## 0.34.0, 2026-12-24

- `gen --from FILE`: Stable Audio 3 starts from a sound instead of from noise. A sketch (noise strokes drawn as a patch, a recipe, a mouth sound) gives the timing and pitch curve while the words give the sound, and a picked take becomes a set of variations that each have their own attack. `--change` 0 to 1 sets how far from the source. Because: prompts cannot order timing, the order of two sounds or a swell, and `vary` keeps one attack. ComfyUI's `denoise` was no way to do it: with 8 steps it ignores the source from 0.89 up without a warning (after Jordi Pons, https://artintech.substack.com/p/14-unconventional-uses-of-stable; R-20261223-1). Nobody has listened to it yet.

## 0.33.3, 2026-12-23

- `synth --ask`: when a thing with its own sound follows a robot's sound word ("robot whistling old kettle", "robot beeping two microwaves"), the request is refused, or gets that thing's recipe, instead of `droid`. The refusal names the thing and offers `droid`. A robot's own beep or chirp no longer falls back to a plain `beep` or `cricket`. Because: the thing is what sounds, and the same words in another order were already refused.
- `synth droid`, `kind=readout`: the join of the loop no longer has a longer gap than the steps inside. Because: a closing fade was laid over steps that already end at zero, so the loop point stood out from the rest. The same seed gives a slightly different start and end.
- references/finish.md, Web Audio: one AudioContext for every sound, and each voice's gain divided by the number of voices that overlap. Because: a new context per sound falls silent after 50 in Chrome and Edge with no error, and ten voices at gain 1 clip a third of the samples (measured on the pattern in Radu Mariescu-Istodor's lesson on procedural game sounds, https://www.youtube.com/watch?v=yfscQFZcGIc).

## 0.33.2, 2026-12-23

- `sfx.py` gives ffmpeg no standard input. Because: ffmpeg reads key presses from the input it inherits. In a shell loop such as `while read f; do ... "$f"; done` it took file names out of the list (of five names two were left), and a `q` in there ended a file early with exit code 0; `sfx.py check` read 824 of 2,400 seconds.

## 0.33.1, 2026-12-23

- `sfx.py --help` lists every command once, one per line. `patch`, `fit` and `daw` were missing from the list, `voices` stood in it twice, and sixteen commands shared a line with another one, so a program that reads the list missed them.
- Each command's own `--help` starts with the same sentence.

## 0.33.0, 2026-12-22

- `synth droid`: wordless robot babble (`kind=chatter`) and looping computer tones (`kind=readout`), with `rate`, `lo`, `hi`, `glide` and `voice`. `synth --ask` finds it for a robot's babble, beeps or mood and for computer readouts; robot speech and robot actions are still refused. Because: no recipe made a robot sound. Nobody has listened to it yet.
- `voices`: replays a game's play calls against a voice pool and lists what each sound loses, with the smallest pool that drops nothing and the smallest that drops nothing protected. Because: `priority` and `max_instances` were stored but never tried, and a full pool drops a warning as readily as a pebble when both have the same priority (Kastbauer, Lost Chocolate Lab).
- references/plan.md: a starting order of priorities by category, and Unity's reversed scale.
- references/routes.md: what MOSS-SoundEffect v2 costs in time, about 12 minutes a sound against about a second for SA3 Medium (R-20261222-5).
- `--help` explains `tone`, `pop` and `voices` too. Because: it is what an agent reads first; a test now asks for a line for every command.

## 0.32.1, 2026-12-22

- `synth drum`, `kind=bell`: the hum an octave below the pitch now decays slowest and carries the end of the note (Gordon Reid, "Synthesizing Bells", Sound on Sound). Because: the text of the recipe said so, but the hum decayed faster than the body and held about 5% of the late energy. The same seed gives a different bell than before; other drums are unchanged.
- `synth --ask`: a size or place word no longer sends a machine's hum to `roomtone`. "quiet motor hum" and "loud drill humming" give `motor`, "loud truck humming past" gives `engine`. Because: "hum" fits any machine, so on its own it now yields to a named source.
- `find --segments`: takes under 30 ms, such as UI clicks, are listed; one long rumble, creak or crackle is one take, not three to six; digital silence at the head, at the tail or between takes is no longer read as the noise floor. Because: ten-millisecond clicks were dropped without a word. A second sound that starts inside a rumble or a crackle is mostly merged with it.

## 0.32.0, 2026-12-22

- `library`: `--type generated` now counts as AI-made. It used to record `ai_generated: false` unless `--ai yes` was given too, so `ship` left the sound out of the disclosure. If you recorded generated files without `--ai yes`, record them again and run `register`. New `--model`, `--prompt` and `--seed`.
- `ship`: an AI-made sound with no model on record gives CHECK. Because: Steam's form asks you to describe the AI you used.
- New licence names: `apache-2.0`, `mit`, `ltx-2-community`, `hunyuan-community`, `mirelo-paid`, `mirelo-free`. Because: `library` refused a take from an openly licensed model, and with `unknown` in its place `ship` blocked it (R-20261222-1).
- `sequence --limp` takes a factor from 0.5 to 2 and refuses anything else. Because: `--limp 0.1`, meant as 10 percent, put every second step right after the one before (L-011).
- references/routes.md: MOSS-SoundEffect v2 as the local model without a revenue limit; Mirelo SFX 2.1; Lightricks' Foley LoRA for LTX-2.3; the ElevenLabs partner node offers v3; ZzFX from 1.4.1 (R-20261222-1, -2).
- references/routes.md: what Stable Audio 3 hears in a prompt and what it ignores, with the command that supplies each ignored part (R-20261222-3).
- references/rights.md: LTX, Mirelo, MOSS and TinyAudio terms; two models whose MIT tag is not their licence; itch.io's delisting rule; the EU duty to mark generated audio (R-20261222-2, -4).
- references/plan.md: times per stem are the editor's decision; one room per place (R-20261222-3).
- `doctor` lists Pika's sound node when ComfyUI has it.
- The skill's description names ambience loops, seeded 8-bit sounds and waveform videos. Because: a test prompt asks for the last two and shared almost no word with the description.
- Eval runs no longer load the owner's own CLAUDE.md. The runner passes an empty `--setting-sources` instead of `project`. Because: instructions in the folders above a run reached both arms.

## 0.31.1, 2026-12-22

- `gen`: `--timeout` counts from the moment the render starts, and no longer runs out behind other jobs in ComfyUI's queue. An unanswered request is asked again (upload, queue, poll and download, not only the poll), and nothing is queued twice.
- `gen`: a refused workflow names the node and the missing file. A server that was restarted is reported within a minute. A render that made no file is an error; it used to be `ok` with an empty list.
- The round trip is in the new `scripts/comfy_queue.py`, which other plugins ship too. Because: six plugins had their own loop, each with other gaps (LEARNINGS, 2026-12-22).

## 0.31.0, 2026-12-21

- `scene`: `events` scatters categories of one-shots, each at its own `rate_per_min` (Poisson arrivals, seeded per category, a fresh file, bearing, distance and level per hit). Because: the Ambience section asked for sparse events and every hit had to be placed by hand. The idea of one arrival rate per category is from a developer's write-up of a sound tool for dogs (https://news.ycombinator.com/item?id=50870160). Statistics are tested; nobody has judged a rendered bed by ear.
- `scene` with `doppler`: a clip now plays to its end. It used to stop at its own length counted from the start time, though it arrives dist/343 s late, so a 0.1 s clip at 40 m was silent.
- `synth drum --param kind=timpani`: a kettle drum with a near-harmonic series of 1 : 1.5 : 1.99 : 2.44 over the principal, where the principal dies first, plus a short ring-modulated strike. Velocity sets only the level. `--ask` sends timpani and kettle drum phrases to it. Written fresh from notes on Reid's Synth Secrets timpani parts. Because: a kettle drum was the one percussion kind from the series still missing.
- `references/plan.md`: for players who cannot see the screen, give each object they must find a sound placed on it, and make informational sounds one consistent class with its own band or a wider stereo spread. Source: Designing Sound's 2016 interview with Per Anders Östblad on games for blind players.

## 0.30.0, 2026-12-20

From Reiss and McPherson, *Audio Effects: Theory, Implementation and Application* (CRC Press, 2015), chapters 6 and 10.

- `edit --op compress` is now a log-domain feed-forward compressor: the peak level goes to dB, a gain computer gives the reduction, and the reduction is smoothed (attack while it grows, release while it shrinks). New `--knee` (soft knee width, dB) and `--makeup` (dB). Because: the old design followed the linear level before the threshold test, so its release depended on how hard it had cut. Measured on a burst then near-silence (8 kHz, 100 ms release): 351 samples to recover after a shallow cut and 1051 after a deep one; now both within 10% of 800. Tests in `tests/test_sfx.py`. Default settings change the sound of older `compress` steps a little (faster recovery from deep cuts).
- `scene`: `"doppler": true` (per source or plan) reads each source dist/343 s in the past with cubic Hermite interpolation, so a moving source shifts pitch and a far one arrives late. Tested at 20 m/s on a 500 Hz tone: within 1% of c/(c-v) and c/(c+v); a still source at 34.3 m starts 0.1 s late. Off by default.
- Not built from the book: image-source early reflections for `scene` (a larger change; left for a later round), dynamic EQ and de-esser (musicwright text).

## 0.29.0, 2026-12-20

Chip-era series, Amiga Paula, the last chip (procwright 0.92.0 has the generator, `sfx --chip PAULA`).

- references/chip-era.md: Paula's four 8-bit sample channels (period, volume 0..64, hard stereo, word lengths, LED filter), authenticity rules, per-category mapping and sources. SKILL.md routes Amiga requests too.

Entries before 0.29.0 are in the repository: `ai-docs/changelog-0.13-to-0.28.md`, `ai-docs/changelog-0.2-to-0.12.md` and `ai-docs/changelog-0.1.md`.
