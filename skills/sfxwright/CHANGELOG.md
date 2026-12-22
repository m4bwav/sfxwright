# Changelog

What was learned on the way: [LEARNINGS.md](LEARNINGS.md); test runs: [TESTS.md](TESTS.md); the rules themselves: [SKILL.md](SKILL.md); sources: [RESEARCH.md](RESEARCH.md).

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

## 0.31.1, 2026-12-22

- `gen`: `--timeout` counts from the moment the render starts, and no longer runs out behind other jobs in ComfyUI's queue. An unanswered request is asked again (upload, queue, poll and download, not only the poll), and nothing is queued twice.
- `gen`: a refused workflow names the node and the missing file. A server that was restarted is reported within a minute. A render that made no file is an error; it used to be `ok` with an empty list.
- The round trip is in the new `scripts/comfy_queue.py`, which other plugins ship too. Because: six plugins had their own loop, each with other gaps (LEARNINGS, 2026-12-22).

## 0.31.0, 2026-12-21

- `scene`: `events` scatters categories of one-shots, each at its own `rate_per_min` (Poisson arrivals, seeded per category, a fresh file, bearing, distance and level per hit). Because: the Ambience section asked for sparse events and every hit had to be placed by hand. The idea of one arrival rate per category is from a developer's write-up of a sound tool for dogs (https://news.ycombinator.com/item?id=50870160). Statistics are tested; nobody has judged a rendered bed by ear.
- `scene` with `doppler`: a clip now plays to its end. It used to stop at its own length counted from the start time, though it arrives dist/343 s late, so a 0.1 s clip at 40 m was silent.

## 0.30.0, 2026-12-20

From Reiss and McPherson, *Audio Effects: Theory, Implementation and Application* (CRC Press, 2015), chapters 6 and 10.

- `edit --op compress` is now a log-domain feed-forward compressor: the peak level goes to dB, a gain computer gives the reduction, and the reduction is smoothed (attack while it grows, release while it shrinks). New `--knee` (soft knee width, dB) and `--makeup` (dB). Because: the old design followed the linear level before the threshold test, so its release depended on how hard it had cut. Measured on a burst then near-silence (8 kHz, 100 ms release): 351 samples to recover after a shallow cut and 1051 after a deep one; now both within 10% of 800. Tests in `tests/test_sfx.py`. Default settings change the sound of older `compress` steps a little (faster recovery from deep cuts).
- `scene`: `"doppler": true` (per source or plan) reads each source dist/343 s in the past with cubic Hermite interpolation, so a moving source shifts pitch and a far one arrives late. Tested at 20 m/s on a 500 Hz tone: within 1% of c/(c-v) and c/(c+v); a still source at 34.3 m starts 0.1 s late. Off by default.
- Not built from the book: image-source early reflections for `scene` (a larger change; left for a later round), dynamic EQ and de-esser (musicwright text).

## 0.29.0, 2026-12-20

Chip-era series, Amiga Paula, the last chip (procwright 0.92.0 has the generator, `sfx --chip PAULA`).

- references/chip-era.md: Paula's four 8-bit sample channels (period, volume 0..64, hard stereo, word lengths, LED filter), authenticity rules, per-category mapping and sources. SKILL.md routes Amiga requests too.

## 0.28.0, 2026-12-20

Chip-era series, Sound Blaster (procwright 0.91.0 has the generator, `sfx --chip SB`).

- references/chip-era.md: the Sound Blaster 1.x/2.0 DSP (one 8-bit mono PCM stream, time constant, 64 KB DMA) beside its OPL2, authenticity rules, per-category mapping and sources. SKILL.md routes Sound Blaster requests too.

## 0.27.0, 2026-12-20

Chip-era series, AdLib OPL2 (procwright 0.90.0 has the generator, `sfx --chip OPL2`).

- references/chip-era.md: the YM3812's 9 two-operator FM channels, connection bit, feedback, four waveforms, rhythm mode, authenticity rules, per-category mapping and sources. SKILL.md routes AdLib requests too.

## 0.26.0, 2026-12-20

Chip-era series, PC speaker (procwright 0.89.0 has the generator, `sfx --chip PCSPK`).

- references/chip-era.md: the 8253/8254 timer channel 2 square through port 61h, no volume, PWM sample playback as the only fade, the 60 Hz arpeggio trick, authenticity rules, per-category mapping and sources. SKILL.md routes PC speaker requests too.

## 0.25.0, 2026-12-20

Chip-era series, Apple II speaker (procwright 0.88.0 has the generator, `sfx --chip APPLE2`).

- references/chip-era.md: the 1-bit $C030 speaker, cycle-counted edges, pulse width as the only volume, software noise, the two-voice duet trick, authenticity rules, per-category mapping and sources. SKILL.md routes Apple II requests too.

## 0.24.0, 2026-12-20

Chip-era series, C64 SID (procwright 0.86.0 has the generator, `sfx --chip SID`).

- references/chip-era.md: SID voices and waveforms, pulse-width modulation, ADSR gating, ring mod and hard sync, the resonant filter, noise LFSR, authenticity rules, per-category mapping and sources. SKILL.md routes C64 requests too.

## 0.23.0, 2026-12-19

Chip-era series, Genesis (procwright 0.85.0 has the generator, `sfx --chip GEN`).

- references/chip-era.md: YM2612 FM (algorithms, feedback, MUL ratios, operator envelopes, F-number/block) and SN76489 PSG (squares, Sega noise LFSR), authenticity rules, per-category mapping and Plutiedev/SMS Power sources. SKILL.md routes Genesis requests too.

## 0.22.0, 2026-12-19

Chip-era series, SNES (procwright 0.84.0 has the generator, `sfx --chip SNES`).

- references/chip-era.md: S-DSP voices (BRR samples, 14-bit pitch, ADSR, shared noise, echo + FIR, audio-RAM budget), authenticity rules, per-category mapping and fullsnes/SNESdev sources. SKILL.md routes SNES requests too.

## 0.21.0, 2026-12-19

Chip-era series, Game Boy (procwright 0.81.0 has the generator, `sfx --chip GB`).

- references/chip-era.md: Game Boy DMG APU voices (pulse with hardware sweep, wave RAM with 4 output levels, noise clock r/s and 7-bit width), authenticity rules, per-category mapping and Pan Docs/gbdev sources. SKILL.md routes Game Boy requests too.

## 0.20.0, 2026-12-19

Chip-era series, NES first (owner series; procwright 0.80.0 has the generator).

- references/chip-era.md: the 2A03's voices, the frame-rate and period-table rules that make a sound authentic, the nonlinear mixer, a recipe per category (jump, coin, laser, explosion, power-up, hit, menu blip, jingle) and sources. SKILL.md routes chip-limited retro requests there and to procwright `sfx --chip NES`.

## 0.19.0, 2026-12-19

Cross-pollination with procwright (reason: owner request for synced audio previews and shared seeded checks).

- `synth --mp4` and `patch render --mp4`: H.264+AAC video of the waveform with a playhead, the played part lit, via `scripts/avclip.py` 0.1.1 vendored from procwright (same file musicwright vendors).
- `synth --rng splitmix`: procwright's SplitMix64 + blake2b seed, portable to game code. Default `python` keeps every earlier take byte-identical.
- `synth --twice` (render twice, compare hashes) and `synth --range N` (spread of length, centroid, flatness over seeds 1..N, distinct count, closest pair by print distance, samey flag under 2.0; heuristic, see thresholds.md).
- `retro` kinds `select`, `hurt`, `teleport` (offered back to procwright's `sfx` presets).
- Wiki Sound gallery and README players re-rendered with the playhead view; the hinge squeal row is gone (failed its listen).

## 0.18.0, 2026-12-18

Modal fit (reason: harvest earshot-fit-modal).

- `fit` tries a modal set: one decaying sine per sustained spectral peak (up to four, each at its measured level) and keeps it when it scores closer, so struck bells, bars and plates no longer collapse to one tone plus noise. Held-out synthetic struck sounds: plate 8.99 to 7.15 band dB, bell 8.59 to 8.12, a two-mode bar and a noise hit unchanged. After earshot fit codegen (MIT), written fresh.

Tests: test_fit_daw (modal plate).

## 0.17.0, 2026-12-15

Crossfade law for loops (reason: harvest pse-learn-editing, fixes from the independent rerun).

- `loop --law auto|power|gain`: auto measures the head-tail correlation and blends from equal power (uncorrelated beds) to equal gain (a hum, one take against itself), so a correlated seam no longer swells 3 dB. `edit.md` adds the crossfade-law notes.
- Fixes from the independent rerun before merge. The correlation was pooled across channels, so a stereo file with one correlated side and one not still bulged on one side and dipped on the other; r and the mix are now set per channel and reported as lists for multichannel files. `--crossfade 0` returned ok and wrote an empty WAV; it now exits with an error and writes nothing.

Tests: test_sfx (law per channel, zero crossfade refused).

## 0.16.0, 2026-12-15

Search a library by sound (reason: harvest pe-find, fix from the independent rerun).

- `find QUERY LIBRARY...`: rank a library by how close each file sounds to a query (attack and body band shape plus the envelope), level free. `--segments` ranks the takes inside long recordings.
- Fix from the independent rerun before merge. `--segments` ran each take on to the next onset, so slow whooshes merged into the take before, crackle bursts split one per crackle and the trailing gap noise stayed in. Each take now spans where the level stands clear of the reel's own noise floor, bridging dips under 60 ms, and ends when its sound has died. On a 3-reel, 21-take synthetic set the true take is the top hit within its own reel 18 of 21 (was 13) and across all reels 6 of 21 (was 2); the right family across all reels 18 of 21 (was 15).

Tests: test_find (takes end at the noise floor).

## 0.15.0, 2026-12-15

Kitchen and room foley (reason: harvest tsugi-foley, fixes from the independent rerun).

- `synth cloth`, `synth roomtone`, `synth chop`: cloth movement (speed movements a second, weight silk to heavy coat), an indoor air bed with fan bands and a beating motor hum, and knife cuts with a wood knock trailing each crunch. Written fresh from notes on Tsugi's procedural foley breakdown. `--ask` routes cloth, room tone and chopping words.
- Fixes from the independent rerun before merge. "electric motor hum" and "hum of a fridge motor" went to roomtone; a word that is already a trigger no longer earns a second point as a pick, and motor sits before roomtone so the named machine wins a tie. A slow cloth (speed 0.2, default 2 s) ended mid-movement at about 0.83 of peak; the take now lasts at least its first full movement, and a later movement cut by the end is shaped to fit.

Tests: test_kitchen_foley (motor hum phrases, slow cloth ends at rest).

## 0.14.0, 2026-12-15

Drum kit and struck metal (reason: harvest synth-secrets, fixes from the independent rerun).

- `synth drum`: kick, tom, snare, hat, openhat, cymbal, cowbell, clave and bell, written fresh from notes on the Synth Secrets percussion parts. `--ask` sends kit words to it; a bare "kick" stays a melee impact.
- Fixes from the independent rerun before merge. The hat high-pass now follows the sample rate, so hat and openhat sit above white noise at 22.05, 44.1 and 48 kHz (before: darker at 44.1 and 48). The cymbal's darkening now waits for its 0.2 s rise, and the render is 0.2 s plus 1.45 x decay, so decay 0.2-0.4 still blooms. The clave contact pulse is capped at half a period, so a soft clave at 5-8 kHz rings at its pitch instead of a low thump.

Tests: test_drum (hats at three rates, short cymbal bloom, soft high clave).

## 0.13.1, 2026-12-13

Edge fixes from an independent verifier during the earshot harvest (reason: independent verifier, harvest earshot deep).

- `synth riser|downlifter|subdrop --param seconds=0` or below wrote a 1-frame WAV. It now exits 2 with "seconds must be above 0" and writes nothing.
- `synth --ask "bass drop sub"` exited 2. "bass drop sub", "808 drop sub" and "drop the sub" now route to subdrop; "drop the subject" does not.
- `review --score` on a folder with no key.json, and `onsets --truth` on a missing file, gave a traceback. Both now give a clean error.
- `review --score --answers` dropped letters other than A and B in silence. It now refuses and names the bad letter; spaces and commas are still allowed.
- `review --blind`: the peakier clip of a pair always sat at exactly -1.5 dBTP, a tell for anyone who opens the files. The shared ceiling now moves per trial between -1.5 and -4.5 dBTP, and a short peak limiter lines up the two peaks on transient sounds, with the loudness match redone after it. Dense sounds (noise, beds) keep their crest, because a limiter only turns them down; their gap over 1 dB is reported as PEAK_GAP in clean.json and `peak_gap` in the result, and does not mark the kit unclean.

Tests: test_motion_recipes, test_review_blind, test_onsets_truth.

## 0.13.0, 2026-12-13

Four additions and a reference from a second earshot harvest (Leon Lin, MIT; read as data only, every line written fresh from our notes, no code or preset numbers copied).

- `synth riser`, `synth downlifter`, `synth subdrop`: motion-design moves. Riser: a noise band opening 200 Hz to 8 kHz, a saw gliding up an octave, tremolo speeding 1 to 8 Hz, all on an accelerating x^curve, level -20 to 0 dB on x^(curve/2); `shepard=1` swaps the saw for an endless octave-stacked rise. Downlifter mirrors it on (1-x)^curve with a decay. Sub drop: a sine gliding 90 to 30 Hz with a soft second harmonic and a closing low-pass. `--ask` routes riser, build-up, uplifter, downlifter, sub drop and 808. Before, "riser into logo reveal" and "sub drop" exited 2 and "whoosh build-up before the logo" gave a plain whoosh. Held-out seed 7: last-quarter centroid 5.5 times the first; the level curve was split from the filter curve after the default 2 s render read flat over its first half on every seed.
- `compare REF TEST --model-floor TEST2` and `fit --floor`: the same metrics between two seeds of the model, reported as the floor, with FAR and ENV_DRIFT read on the excess above it. Whoosh seed 3 against seed 1: band_db 3.08, floor 3.29, excess -0.21. Held-out wood knock: band_db 8.02, floor 4.40, excess 3.62, so FAR on the raw number but not on the excess.
- `review --blind --pairs REAL,MADE ... --out DIR --seed N` and `review --score DIR --answers ...`: same cut rule for both clips, matched on the loudest 400 ms, one true-peak cap under -1 dBTP for the pair, the real clip first on exactly half the trials, a sealed key.json beside a clean.json safe to open, and a one-sided binomial p (10 of 12 reads 0.0193).
- `mixtest` and `onsets FILE --truth`: one-shots over a bed at known times and SNR, then recall per SNR band, precision and timing error. On tuning seeds 1 to 5 the fixed 12 dB rise missed 16 % of hits 9 dB over the bed; the `onsets` command now takes `--rise-db`, default 10 (calibration note in references/thresholds.md). The library default for avsync, timing and layer is unchanged.
- `references/kits.md`: style kits for UI and launch sounds, our own design calls.

Tests: test_motion_recipes, test_compare_floor, test_review_blind, test_onsets_truth. Nothing here has been heard.

Entries before 0.13.0 are in the repository: `ai-docs/changelog-0.2-to-0.12.md` and `ai-docs/changelog-0.1.md`.
