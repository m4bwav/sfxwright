# Changelog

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

## 0.12.2, 2026-12-12

`synth rolling` second rework after Mark's listen (page sfx-contact-2): fast scrape passed; of the four rolling takes, slow big ball and fast small ball passed; slow small ball and fast big ball needed work; ball size still read only faintly. The slow marble was 77 % under 250 Hz, almost all the floor's 180 Hz wood mode, because `_body` normalises each mode and so drops the excitation's brightness. `_body` gains `tilt` (default 0, other recipes unchanged); rolling tilts toward the high modes and cuts the rumble for a light, slow ball. A heavy, fast ball gets a 250 to 1200 Hz roar band on top of the boom. Both changes fade to nothing at 1.2 m/s or 2 cm, so the two passing takes are unchanged. Seed 7 centroids: slow marble 398 to 832 Hz, fast big ball 133 to 271 Hz (250 to 1000 Hz share 9 % to 37 %), the two passing takes within 6 Hz. New test on seeds 1 to 3. Unheard until page sfx-contact-3.

## 0.12.1, 2026-12-12

`synth rolling` and `synth scrape` reworked after Mark's listen (page sfx-contact-1): rolling failed, ball size was only faint, fast scrape was off; slow scrape passed. Rolling now filters the contact force by a Hertz-style contact band (2400 Hz over radius, rising with speed), rings the floor lower under a bigger ball, and weights a low rumble by radius: seed 7 centroids went from 1501/1342 Hz (0.5 cm/8 cm, slow) to 936/234 Hz. Scrape low-passes its direct grain at a cutoff that rises with the square root of speed and with roughness and caps at 3500 Hz: fast seed 7 went from 6786 to 4594 Hz. Tests unchanged and passing (tuning seeds 1 to 3, seed 7 held out). The rolling README player is removed until the rework passes a listen (page sfx-contact-2). Squeal: only chalk passed; hinge, brake and glass are owed a rework.

## 0.12.0, 2026-12-12

`sfx.py fit SAMPLE [--render WAV] [--quick]`: fits an `sfxwright-patch` to a recorded one-shot, so a sample becomes a formula that `patch randomize` can vary. Measures attack, hold, decay, centroid, flatness and a 10 ms pitch track (jump or glide), tries about 25 one-layer shapes, scores each with `compare` after matching loudness, refines, and may add a second layer of the other kind. Scores and measurements go in `x-fit`. Refuses no-derivatives sources like `edit`. On the six starters rendered and fitted back: band_db 3.6 to 8.5, env_r 0.80 to 1.0. `sfx.py daw detect|export|open|bext`: finds Audacity, LMMS and Ardour; writes an Audacity `.lof` and label track and an LMMS `.mmp` (LMMS 1.2.2 renders it headless with the takes in place); opens them; writes a BWF bext chunk from the sidecar. No `.aup3` (undocumented SQLite) and no Ardour session (version-bound XML). New `scripts/sfx_daw.py`, `scripts/sfx_fit.py`, `references/daw.md`, `tests/test_fit_daw.py`. Because: Mark asked to use open-source editors when present and to turn sampled sounds into generative formulas. Nothing fitted has been heard.

## 0.11.0, 2026-12-11

`sfx.py patch render|validate|check|randomize|starters`: a versioned JSON synth patch format, `sfxwright-patch` version 1, and its renderer (`scripts/sfx_patch.py`, stdlib). A patch holds layers (oscillator sine, square, saw, triangle or pulse with duty and FM; white, pink or brown noise; a resonator; or any `synth` recipe), each with an ADSR envelope with linear or exp curves, a pitch sweep and jump, a filter (lp, hp, bp) with its own cutoff sweep, gain, pan and start time; named LFOs routed by a mod matrix to pitch, amp, cutoff or pan; effects chains (distortion, bitcrush, delay, Schroeder reverb) per layer and on the master; a master peak ceiling. `ranges` maps JSON Pointers to [low, high] so `randomize --seed --amount` makes variations inside them. `check` flags LOUD_LONG_HIGH, RUNAWAY_FEEDBACK and LONG_UI. Extensible: `x-*` keys are kept and ignored, source and effect types join through a registry, newer versions are refused by name and older ones upgraded step by step. Schema in `schema/`, format in `references/patch.md`, six starters in `patches/` (UI click, hover, confirm, error, coin, whoosh) that render non-silent at or under -1 dBFS with no flags. Tests in `tests/test_patch.py`. Also: `tests/test_squeal.py` no longer needs numpy (CI has none, so main was red), and `record-sheet --out` and `patch` write with write_bytes, since `Path.write_text(newline=)` needs Python 3.10. Because: Mark asked for sfxwright's own patch format built from the best of the formats for this job; research and the borrowed ideas in `ai-docs/research/2026-12-11-synth-patch-formats.md` (procedural-sounds patches, MIT, read as data only, no code copied; sfxr, ZzFX, Tone.js, Web Audio, Vital, Surge, SFZ, JSON Schema). Not heard in a blind listen yet.

## 0.10.0, 2026-12-11

`synth squeal --param kind=hinge --param speed=0.3 --param pressure=0.5`: friction squeal, the stick-slip contact the recipes lacked (door hinge, brake, chalk on a board, a wet finger on a glass rim). A contact point carries three modes per kind and is dragged at a speed that swells and falls over one stroke. Each step it sticks if the force needed stays under static friction times the normal force; otherwise it slips at a kinetic friction that falls as the slip speed rises, which feeds one mode. `synth --ask` routes squeal, screech, brakes and chalkboard words and reads the kind, slow or fast, heavy or light from them; "squeaky hinge" still goes to `creak`. Before, `creak` was the only friction sound, a pulse train with no physics, and "brakes squealing" found no recipe. A smooth friction curve was tried first and gave noise (spectral flatness 0.2 to 0.7); solving stick exactly gives tones (0.09 to 0.36). Held-out seed 7 at 32 kHz: peaks hinge 1458 Hz, brake 2234 Hz, chalk 3702 Hz, glass 2857 Hz, each within 15 % of one of its modes (stick pulls the pitch up from the free mode); flatness 0.09 to 0.33. `check` flags CLICK on the brake take: the slip is a sawtooth, a flag means listen. Tests in `tests/test_squeal.py`, tuned on seeds 1 to 3. Because: Sound Design Toolkit harvest (friction model, ideas only). Written fresh from McIntyre, Schumacher and Woodhouse, "On the oscillations of musical instruments", JASA 74(5), 1983, and Avanzini, Serafin and Rocchesso, "Interactive simulation of rigid body interaction with friction-induced sound generation", IEEE TSAP 13(5), 2005. No SDT code read or copied. Not heard yet.

## 0.9.0, 2026-12-11

`sfx.py level FILES --out DIR [--target -18] [--strength 0.75] [--ceiling -1] [--offset 'hover_*=-6']`: levels a set of one-shots to one loudness by gain alone. Loudness is the loudest 50 ms window RMS (10 ms hop), now also printed by `check` as `win_db`; whole-file RMS calls a 60 ms tick in a second of silence over 10 dB quieter than a tone it sounds as loud as. Each file moves `strength` of the way to the target (plus its offset), never past the peak ceiling, never more than 24 dB either way, and the report says what limited each gain and the set's loudness spread before and after. Before, the only levelling was `finish`, which peak-normalises each file, so a set of UI sounds stayed apart by its crest factors. Measured on five synth recipes (click, beep, switch, retro coin, whoosh): loudest-window range 13.15 dB after `finish --dest game-sfx`, 3.29 dB after `level`. Held-out set (impact, glass modal, shatter, pluck, swing): 7.7 dB, 1.67 dB. `set` still flags LEVEL_SPREAD on both because it reads whole-file RMS; that threshold is left alone until a calibration note. Tests in `tests/test_level.py`. Because: harvest of procedural-sounds by Mick Cesanek (MIT), whose loudness leveling uses the loudest short window as the UI loudness proxy, partial normalisation strength 0.75 picked from its library survey, per-category offsets and a peak ceiling. Written fresh; no code copied. Not heard in a blind listen yet.

## 0.8.0, 2026-12-11

`synth rolling --param material=wood --param speed=0.5 --param radius=2 --param bumps=0.3` and `synth scrape --param material=metal --param speed=0.5 --param roughness=0.5 --param pressure=0.5`: two contact sounds the recipes lacked. Both read a surface (smoothed noise, one point per 0.1 mm) at the contact speed and ring the `modal` material table with it. `rolling` passes the surface through a running max as wide as the ball's contact (the ball rides the peaks and cannot reach into narrow dips), taps the modes on each change of slope, and wobbles at the rotation rate; a faster roll is brighter, a bigger ball darker. `scrape` drives the modes with the surface slope times speed over one stroke whose speed swells and falls. `synth --ask` now routes roll, marble, scrape, scratch, drag, grind and slide words to them and reads the material, slow or fast, marble or bowling ball, heavy or light from the words. Before, all nine test prompts ("ball rolling on a wood floor", "scraping metal" and the like) found no recipe and exited 2. Measured at 32 kHz, held-out seed 7: scrape centroid 2585.6 Hz at 0.2 m/s and 5148.3 Hz at 2.0 m/s; rolling 1434.9 Hz with a 0.5 cm ball and 1350.7 Hz with an 8 cm ball; `check` flags neither. Tests in `tests/test_contact.py`, tuned on seeds 1 to 3. Because: harvest of the Sound Design Toolkit 0.75 (Baldan, Delle Monache, Rocchesso; ElsevierSoftwareX/SOFTX-D-16-00016, GPL), whose catalogue showed rolling and scraping as the solid-contact models we lacked. Ideas only, from the papers: Rath and Rocchesso, "Continuous sonic feedback from a rolling ball", IEEE MultiMedia 12(2), 2005; van den Doel, Kry and Pai, "FoleyAutomatic", SIGGRAPH 2001. No SDT code read or copied. Not heard in a blind listen yet.

## 0.7.0, 2026-12-11

`synth shatter --param material=glass --param size=1.0 --param pieces=12 --param burst=1.0 --out break.wav`: a new recipe for something brittle breaking. The object is struck once (a `modal` hit), a 50 ms noise burst high-passed at 2.5 kHz marks the rupture, then each piece bounces on its own pulse train whose gaps and level shrink by 0.45 to 0.78 per bounce. The trains start within 0.22 s of each other and run out of step. Piece energies follow a truncated power law (exponent 1.45 over 20 dB); a smaller piece rings higher and shorter. `material` takes the `modal` tables, `size` 0.3 to 3 scales pitch and spread, `pieces=1` is a single object bouncing to rest, `burst=0` leaves the rupture out. `synth --ask` now routes shatter, break and smash to it and reads the material from the words (window, bottle, crate, brick); tear and rip still stop with exit 2. Before, "glass breaking" stopped with exit 2 and the agent had to go to `gen`. Measured at 32 kHz on held-out seed 7: 0.696 s, centroid 5377 Hz, no flags; spectral flatness 0.0004 to 0.005 for one piece against 0.31 to 0.35 for twelve on the tuning seeds. Tests in `tests/test_shatter.py`, tuned on seeds 1 to 3. Because: Warren and Verbrugge, "Auditory perception of breaking and bouncing events", J. Exp. Psychol. HPP 10(5), 1984: listeners hear breaking when several damped pulse trains overlap and bouncing when there is one, and the starting burst is not needed. Piece sizes from Houle and Sethna, "Acoustic emission from crumpling paper", Phys. Rev. E 54, 1996 (exponents 1.3 to 1.6). Ideas and published numbers only; no code or recordings used. Not heard in a blind listen yet.

`synth swing --param speed=30 --param thickness=0.008 --param length=0.9 --param wake=0.2 --out swing.wav`: a new recipe for a thin object swung through the air (sword, bat, stick, club). Eight points along the object each whistle at the aeolian tone f = St u / d for their own speed, as narrow noise bands at f, 2f and 3f, with the level following speed cubed in amplitude; a brown-noise wake high-passed at f adds the rush. The swing speeds up to `speed` (m/s at the tip) at mid arc and slows again, so the pitch and level rise and fall together and a thinner or faster object whistles higher. `synth --ask` now routes swing and slash to it and reads the object (sword, knife, club, bat, staff) and fast or slow from the words; before, "sword swing" gave a `whoosh`, which sounds the same for every object. Measured at 32 kHz on held-out seed 7 (30 m/s, 8 mm): loudest whistle 687.5 Hz against 742 Hz from the formula, 0.374 s, no flags. Tests in `tests/test_swing.py`, tuned on seeds 1 to 3: the whistle sits between 0.5 and 1.05 times 0.198 u / d for four speed and thickness pairs. Because: Selfridge, Moffat and Reiss, "Sound Synthesis of Objects Swinging through Air Using Physical Models", Applied Sciences 7(11), 1177, 2017 (CC BY 3.0), whose listening test found the model as plausible as recordings for most objects, the sword least. Strouhal number from Roshko's 1954 fit, 0.198 (1 - 19.7 / Re). Written fresh from the paper's equations; no code copied. Not heard in a blind listen yet.

Thunder was researched and not built: see RESEARCH.md.

## 0.6.2, 2026-12-07

Reference only, from Body, "Foley 101: A Crash Course" (SoundGirls, 2019): `plan.md` Foley and cloth gains foley worked in passes by kind (footsteps, then props, then cloth; list a record route in that order so `record-sheet` prints by pass) and the foley stage microphone split (close plus room for interiors, close alone for exteriors). Because: the post is an introduction, and these two were its only points the references lacked; shoes per character, pitching steps down for weight, sync and the cloth track were already there. One studio's practice, no measurements.

## 0.6.1, 2026-12-05

- The size budget counts only what an agent reads. The installed-folder KB row is now "readable markdown in skills/, KB" (.md and .txt under skills/, evals and fixtures excluded; green 125, yellow 200, 96 KB today). Raw installed size, tracked repository size and the largest file under skills/ are info rows: printed, never yellow, red only past an accident ceiling (installed 5 MB, repository 20 MB, any file under skills/ 1 MB). No skill content changed.

## 0.6.0, 2026-12-04

`synth impact --param size=1.0 --param crack=0.5 --out hit.wav`: a new recipe for a body impact or melee hit. A sine thump gliding down toward 42 Hz that starts lower as size grows, a triangle knock swept 380 to 120 Hz over 60 ms, a 50 ms noise burst high-passed at 1.7 kHz scaled by `crack`, and a low boom from 62 to 30 Hz above size 0.8. A bigger size gives a longer tail, more low end and a louder peak. `synth --ask` now routes punch, kick, smack, melee, impact and thud to it and reads heavy, big, hard, light and small as size; plain "hit" still goes to `modal`. Before, "heavy punch impact" found no recipe and "hit" gave a modal wood tick. Measured at 32 kHz on held-out seed 7: modal wood took 0.04 s to fall 40 dB with a low share (energy under a 200 Hz one-pole) of 0.62; impact size 2.0 takes 0.335 s with a low share of 0.90. Tests in `tests/test_impact.py`, tuned on seeds 1 to 3. Because: harvest of Leonxlnx/merge-conflict (no licence, so only the idea from notes; no code read or copied), whose fighting game layers a falling thump, a knock, a crack and a sub boom. Not heard in a blind listen yet.

## 0.5.0, 2026-12-04

`synth gunshot --param enclosure=0.6 --param distance=0 --out shot.wav`: a new recipe. A noise crack through a band-pass swept from 2.4 to 0.7 kHz (0.6 ms rise), a sine body falling from 320 to 58 Hz, the action click 8 ms in, and a reflected tail whose length (0.45 s plus 1.55 s times enclosure), density and darkness follow `enclosure`; open air (below 0.5) gets a late far-wall slap at 90 ms instead. `distance` takes the crack away first, so a far shot peaks late on its body and tail. `synth --ask` now routes gun, rifle, pistol, shot and gunfire to it and reads room, corridor, alley, street, outdoors and distant from the words; before, "rifle shot in an alley" found no recipe and "gun blast" gave a 2.9 s explosion. Measured at 32 kHz, held-out seed 7: time to fall 40 dB 0.295 s open, 0.99 s at 0.5, 1.83 s in a room; near shot peaks at 2.47 ms, distance 0.7 at 12.81 ms. Tests in `tests/test_gunshot.py`. Because: idea from Leonxlnx/claude-of-duty (MIT), whose browser shooter layers a resonant noise crack, a body sweep and a mechanical transient over a reflection tail that tracks how enclosed the shooter is; written fresh in our style. Not heard in a blind listen yet.

## 0.4.0, 2026-12-04

`synth fire --param broadband=0.3 --param sizes=powerlaw`, now the default: each crackle is 30 % raw noise beside its band-passed part, so it hits every band at once, and crackle sizes follow a truncated power law (energy exponent 1.6 over 20 dB, amplitude E^0.4) instead of uniform(0.2, 1)^2. `--param cluster=0.45` turns on Hawkes clustering (each crackle sets off Poisson(0.45) children about 70 ms later); it is off by default. `broadband=0 sizes=uniform` renders the 0.3.0 sound byte for byte. Bad values stop with a message. Before: band-passed crackles only, so the low and high bands moved apart and the fire could read as water. Tests in `tests/test_fire.py`, tuned on seeds 1 to 3 only. The harvest's detector (log RMS envelopes 800 to 2500 Hz against 6 to 12 kHz, 10 ms) read 0.48, 0.46, 0.42 before and 0.55, 0.52, 0.60 after; held-out seed 7 read 0.47 before and 0.61 after. Clustering did not show in that detector (Fano under 1), so it stays off. Because: harvest of procedural-fire (Leon Lin, MIT, https://github.com/Leonxlnx/procedural-fire), whose fire notes call for broadband, co-modulated crackles. Written fresh from notes; no code copied. Nothing heard yet.

## 0.3.0, 2026-12-04

`synth sea --hs 2 --tp 7.3 --wind 10 --foam 0.1 --seconds 30 --out sea.wav`: a new recipe driven by a sea state. A brown-noise wash, low-passed at 260 Hz plus up to 900 Hz with the wind, is gated by a swell envelope at the peak period `tp` with a slowly warped phase and a slower group gain. Whitecap hiss is white noise high-passed at 900 Hz and low-passed at 1800 Hz plus up to 2600 Hz with the wind, its level rising with the square root of `foam`. A faint pink band near 320 to 1020 Hz carries the wind. `synth` gains `--hs --tp --wind --foam --seconds` flags, and `synth --ask` routes sea, ocean, surf, waves, shore and beach to it. Before: no sea or surf recipe. Tests in `tests/test_sea.py`, tuned on Tp 7.3, U10 10, foam 0.1 only (envelope period 7.2 s). Held-out Tp 12, U10 20, foam 0.3: envelope period 11.75 s, 20-200 Hz 18.3 dB over 4-11 kHz, foam 0 to 0.3 raises 1-4 kHz by 16.2 dB. The first held-out run missed the spectrum gap (14.1 dB) with three hiss poles; four poles fixed it. Because: harvest of open-water (Leon Lin, MIT, https://github.com/Leonxlnx/open-water), whose WebAudio sea is a swell-gated wash with a whitecap hiss. Written fresh from notes; no code or recordings copied. Nothing heard yet.

Bad sea states (seconds or tp not above 0, negative hs or wind, foam outside 0..1) now stop with a message instead of rendering silently (found by the independent check).

## 0.2.6, 2026-12-03

`synth --ask "<words>"`: a small word table in `sfx_synth.py` (`ASK_RULES`) maps plain words to one of our recipes and its params, and prints `{ok, recipe, params, matched}`. With `--out` it renders as `synth` would. When no rule fits, or the words ask for something no recipe can do (break, shatter, smash), it prints `ok: false` with a `nearest` hint and exits 2, so the agent moves to `gen`. Before: the agent picked recipe and params by hand, and "glass breaking" quietly became a struck glass tone. Tests in `tests/test_synth_ask.py`. Held-out, run last: "rain on a tin roof" gives rain surface=hard. Because: harvest of earshot (Leon Lin, MIT, https://github.com/Leonxlnx/earshot), whose front door routes plain words to a sound family. Idea only: the table is written fresh from our own recipes; no earshot code, catalogue or vocabulary copied.

## 0.2.5, 2026-12-02

rights.md gains a row for VSCO 2 Community Edition and VCSL (Versilian Studios): both CC0 1.0, read from their LICENSE files on GitHub, instrument samples not effects. RESEARCH.md turns the 2026-11-28 unverified lead into a verified entry and adds a note on mixer snapshots (one saved mix per game state, from Oxygen Not Included's FMOD banks). No code change. Because: harvest leftovers (lo-sfx-cc0; oni-adaptive-audio owed note).

## 0.2.4, 2026-11-28

`compare REF TEST [--floor 50] [--seconds 30]`: how far a re-encoded or re-synthesized sound is from its reference, blind to phase. Both files go to mono at the lower rate and the shorter length. It prints `band_db` (mean absolute third-octave level difference over 10 ms frames, cells more than 50 dB under the reference's loudest cell left out), `env_r` (correlation of the 5 ms RMS level in dB), `lts_db` (long-term spectrum difference at a twelfth of an octave, 40 dB floor) and `level_db` (test minus reference). Flags are hints to listen: FAR over 4 dB, ENV_DRIFT under 0.95. Before: no command; `check --tone-match` read three bands over a whole file and `set` used waveform correlation. Tests in `Compare` on our own recipes: a file against itself reads 0 dB and r 1; another seed of the gravel step reads 3.65 dB and r 0.989 with no waveform correlation, the reversed file over twice that; half gain reads -6.02 dB level; a one-pole dulled copy raises `lts_db`. Held-out, run once after the command was finished, an error chord at 24 kHz: Opus 16 kbit/s 2.23 dB, a parametric sketch render 3.63 dB, Opus 6 kbit/s 6.79 dB, the order and size the harvest's own numpy metric gave (2.24, 3.59, 6.71). routes.md gains a row for web games that may ship no audio files, rights.md a line that a packed or re-synthesized sound keeps its source's licence, RESEARCH.md the sketch codec numbers and an unverified lead on two CC0 sample sets. Because: harvest: the measuring half of the sketch tool in kevintngo/lumenwake (MIT), which reports these four readings for each sound it packs. Written fresh from notes, no code copied. Uncalibrated against ears; nothing heard.

## 0.2.3, 2026-11-21

`add` takes a per-play playback contract: `--pitch-range`, `--volume-range-db`, `--no-repeat` (stored under `randomize`), `--dist`, `--max-voices`, `--interval`, `--attack`, `--release`, `--mute-paused` (stored under `playback`). `doc --kind impl` prints Distance, Max voices, Interval s, Attack s, Release s and Mute paused columns and the real pitch and volume ranges. `validate` returns `warnings` (never errors): NO_REPEAT_RULE (more than one variation, no no-repeat), NO_DISTANCE (3D, no distance), NO_VOICE_CAP (loop or ambience, no cap), RANGE_ORDER (low above high or unreadable). Optional keys, so no schema bump. Before: the same 3D four-take sound validated with no warnings. Tests in `PlaybackContract`. Because: harvest: RimWorld local harvest 2026-11-21 (technique observed in RimWorld's shipped defs, read as plain data; no files, text or tables copied; written fresh). Defaults unheard.

## 0.2.2, 2026-11-20

`scene --plan scene.json --out scene.wav [--report r.json] [--sr 48000] [--width 0.7]`: renders a stereo scene from a plan of mono sources with keys `[t, az, el, dist]`, `gain_db`, `send_db`, `active` and `loop`, in a room `dry`, `moderate`, `reverberant` (RT60 0.22, 0.5, 1.0 s) or `outdoor`. Keys interpolate in 10 ms steps ramped per sample; equal-power pan from -sin(az)cos(el); 1/d gain past 1 m; a one-pole air low-pass from 20 kHz at 1 m to 6 kHz at 50 m; a send that does not fall with distance into an 8-line feedback delay network (stdlib Python cannot convolve a second-long IR at speed). The return is one mono tail M plus a side S (M through three all-passes, high-passed twice at 1 kHz), L = M + S, R = M - S, so both channels carry the same energy per band. The report lists L/R dB and level per 0.5 s for the mix and per source. Tests in `Scene` on our own tones at 16 kHz: a 440 Hz fly-by from az +90 to -90 and 1 to 4 m reads +32.0, +17.0, +8.7, +2.8, -2.4, -8.3, -16.5, -31.0 dB outdoors and still falls steadily in the moderate room (+13.5 to -4.6); a centred 440 Hz tone sits within 0.4 dB of centre in all three rooms; 4 m reads 12.04 dB under 1 m; a noise tail's L and R are within 1 dB and correlate under 0.95. Because: idea from AMBIT (arXiv:2610.34415), which plans spatial scenes as structured data before rendering; its room classes give the RT60 bands. The model was not used (Linux and CUDA, FOA output); written fresh from our notes, no code from the paper's MIT repository. The harvest prototype's separate noise tails per channel pulled a centred tone 6.5 dB sideways, hence the matched return. Nothing heard yet.

## 0.2.1, 2026-11-20

`avsync --video cut.mp4 [--audio mix.wav] [--fps 25] [--tol 1] [--max-lag 0.5]`: scores a soundtrack against its picture. Video events are rises in the mean change of 64x36 gray frames (ffmpeg), above median + 3 MAD and 10% of the largest rise, 4 frames apart; audio onsets come from the existing onset reader. It reports `lag_ms` (median nearest audio-minus-video offset, positive = late), matches within `--tol` frames at 0 and after the lag, and flags LATE, EARLY, LOW_MATCH (under half the motion events have a sound), FEW_EVENTS (under 3 pairs, lag not trusted) and NO_EVENTS. Tests in `AvSync` build a flash-and-click clip with ffmpeg: 120 ms late reads 109 ms, 5/5 matched after the lag and 0/5 at 0; the in-sync mix reads -11 ms. Because: idea from LiveFoley (arXiv:2611.05988), which measures sync against the picture per event and puts noticeable action lag near 0.34 s; paper CC BY-NC-ND and no code released, so written fresh from notes. Uncalibrated on generated foley.

## 0.2.0, 2026-11-19

Books round 6. `check` reads the delay between stereo channels and flags HAAS_ECHO above 30 ms; `check --noise` flags NOISE_PERIOD when a noise buffer repeats; `set --force` flags FORCE_GAIN_ONLY when the louder takes are not brighter. `edit --op softclip`. `edit --op convolve` pads the input by the impulse length: afir stopped at the input's end and cut the tail (the level test now compares energy, since the wet file is longer). `synth granular` and `colour=white|pink|brown` on `wind` and `rain`. plan.md: force and distance (louder is brighter, dry-to-reverb ratio, reverb on a shared return); edit.md: one modulation fuses layers; finish.md: Unity import by use. Tests in `BooksRound6`, each check proved on a bad and a good case. Because: Boulanger ed., *The Csound Book* (ch. 6, 7, 11, 16, 18, 23, 25, 29-30); Wilson, *Make: Analog Synthesizers* (ch. 3, 7); Lanham, *Game Audio Development with Unity 5.X* (ch. 11). Thresholds uncalibrated; nothing heard.

Older entries (0.1.x): [ai-docs/changelog-0.1.md](../../ai-docs/changelog-0.1.md).
