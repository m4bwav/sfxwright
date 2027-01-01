# Learnings

Lessons from use. The rules they led to: [SKILL.md](SKILL.md); sources: [RESEARCH.md](RESEARCH.md); changes: [CHANGELOG.md](CHANGELOG.md); test runs: [TESTS.md](TESTS.md).

### L-001 · 2026-11-06 · Length is a maximum (`length-is-a-maximum`)
- Trigger: a 3 s request to SA3 Medium returned 1.6 s of sound and then silence.
- Hypothesis: the model fills a fixed window and pads what it does not need.
- Rule: tidy every generated take and judge `sound_s`, not the file's length.
- Evidence: listening test of 2026-11-06, take readings.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-06

### L-002 · 2026-11-06 · A noise floor must be steady (`steady-floor`)
- Trigger: NOISE_FLOOR fired on every fading sound.
- Hypothesis: a decay passes through the floor level for a moment, a real floor stays there.
- Rule: call it a floor only after 200 ms of frames near it, 20 dB under the peak.
- Evidence: calibration run of 2026-11-06, references/thresholds.md.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-06

### L-003 · 2026-11-06 · One sample cannot prove a cut (`read-a-window-at-the-ends`)
- Trigger: a planted cut tail landed on a zero crossing and passed.
- Hypothesis: a wave crosses zero hundreds of times a second, so a single sample is often near it by accident.
- Rule: read a short window at each end, never a single sample.
- Evidence: planted fault in the calibration set, 2026-11-06.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-06

### L-004 · 2026-11-06 · Spread a calibration sample over the sounds (`spread-the-sample`)
- Trigger: `--limit 12` took four sounds only and reported noise detection as 0 of 6. In the same run a pure-Python O(n^2) mean looked like general slowness for 30 minutes.
- Hypothesis: the files are sorted by name, so the first twelve are takes of the same few sounds.
- Rule: sample across sounds (`--glob "*_01.flac"`), and profile a slow job before waiting for it.
- Evidence: calibration run of 2026-11-06.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-06

### L-005 · 2026-11-07 · Compare a listening result with chance (`compare-with-chance`)
- Trigger: different seeds won 3 of 5 blind picks and looked like a finding, but 3 of the 5 clips were different seeds.
- Hypothesis: the more often an option is on offer, the more often it wins by luck.
- Rule: write the share of options next to the share of wins.
- Evidence: layering test of 2026-11-07.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-07

### L-006 · 2026-11-07 · Replay the documentation against a real host too (`replay-against-a-real-host`)
- Trigger: the wiki replay reached a busy ComfyUI and `gen` crashed on one missed poll, a path the offline tests never took.
- Hypothesis: a stand-in server answers at once and always; a busy one does not.
- Rule: run documented commands once against a live server; waiting must survive a missed answer (now in `comfy_queue.py`, L-016).
- Evidence: wiki replay of 2026-11-07; test added the same day.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-07

### L-007 · 2026-11-07 · What a model already does without this skill (`value-is-in-records`)
- Trigger: the A/B baseline declined the lightsaber copy, found the clipped take, repaired a seam, wrote a creak with a record and refused an unknown licence without the skill. It dropped `commercial` from a plan 3 times of 3.
- Hypothesis: a current model knows the craft, and forgets the bookkeeping.
- Rule: the value lies in records and long projects, not in one-shot tasks. Savings not made yet: a one-call command for layered variations (35 turns with the skill against 13), and a line that says which steps a single sound can skip.
- Evidence: T-20261107-1.
- Scope: skill
- Status: active · helpful 0 · harmful 0 · last_confirmed 2026-11-07

### L-008 · 2026-11-07 · Prove a grader on the skill's real output (`prove-the-grader`)
- Trigger: `film-sync` failed 3 of 3 because the checker took a row's `layers` list for the list of sounds; the proof list had no layers.
- Hypothesis: the proof data was simpler than what the skill writes.
- Rule: run a checker on one kept output folder before you believe a 0 %.
- Evidence: evals/check_sfx.py: the shallowest list wins since 2026-11-07.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-07

### L-009 · 2026-11-14 · An FM bell failed the checks, and a plucked string needs a zero-mean start (`zero-mean-preload`)
- Trigger: an FM bell (carrier 440 Hz, ratio 1.4, falling index 6) read CLICK 75 and END_SILENCE where `modal material=metal` read ok; it was dropped. A delay line filled with noise kept its DC for ever, so the tail sat at -54 dB and flagged NOISE_FLOOR.
- Hypothesis: a delay line has no loss at 0 Hz; and the click detector takes dense inharmonic partials for a break in the wave.
- Rule: subtract the mean of the noise that starts a delay line (floor -63 to -68 dB at 82 to 660 Hz). CLICK was tuned on hits, not on dense inharmonic tones, so FM metal may still win by ear.
- Evidence: readings of 2026-11-14; test of the preload mean.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-14

### L-010 · 2026-11-19 · ffmpeg's afir cuts the reverb tail (`pad-before-afir`)
- Trigger: `edit --op convolve` gave a file exactly as long as its dry input: `afir` stops when its first input ends.
- Hypothesis: the filter treats the impulse response as a setting, not as a source with a length of its own.
- Rule: put `apad=pad_dur=<IR seconds>` before `afir`. The result is longer, so compare energy, not whole-file RMS (that reads about 4 dB low).
- Evidence: fixed 2026-11-19 with a test.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-19

### L-011 · 2026-11-08 · A factor that reads like an amount (`limp-is-a-factor`)
- Trigger: `sequence --limp 0.1`, meant as 10 percent, put every second step 0.15 s after the one before; `--limp 0` put two steps in the same place. The help text said "this much longer".
- Hypothesis: 1.03 and 0.03 are both natural ways to say 3 percent longer.
- Rule: refuse values that only make sense under the other reading, and say the right one in the error. Since 0.32.0 `--limp` accepts 0.5 to 2.
- Evidence: events [0.0, 1.413, 1.56, 3.152, 3.295], measured again on 2026-12-22; `test_limp_is_a_factor`.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-12-22

### L-012 · 2026-11-20 · Test a stereo reverb with a tone (`tone-not-noise`)
- Trigger: a separate noise tail per channel pulled a centred 440 Hz tone 6.5 dB to one side; noise as a test signal averaged the fault away.
- Hypothesis: noise has energy everywhere, so what one frequency loses another gains.
- Rule: one mono tail plus an all-pass side signal above 1 kHz. A steady tone above 1 kHz still sits up to 1.7 dB off centre, which no fixed stereo reverb avoids.
- Evidence: at 16 kHz: 220 and 440 Hz within 0.4 dB in three rooms, 1 kHz 1.7, 2 kHz 1.1, 4 kHz 1.0 dB.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-20

### L-013 · 2026-11-20 · Sync readings need many sharp events (`few-events-no-lag`)
- Trigger: two real 8.7 s clips read a lag of 249 ms from one pair and 150 ms from two. Camera moves and cuts make motion without sound; beds and music make onsets without motion.
- Hypothesis: motion energy and sound onsets only describe the same event when something is struck in view.
- Rule: FEW_EVENTS replaces LATE and EARLY under three matched pairs. Read the counts before the flags. Onsets read about 10 ms early on clean clicks, so -11 ms is in sync.
- Evidence: first real run of `avsync`, 2026-11-20.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-20

### L-014 · 2026-12-12 · A resonant body hides the exciter (`body-normalises-modes`)
- Trigger: a slow and a fast rolling marble sounded alike: `_body` scales each mode to the same peak, so the floor's lowest mode won whatever drove it.
- Hypothesis: normalizing the modes was meant to keep levels even and also removed the exciter's colour.
- Rule: to make size or speed audible through a body, pass `tilt` or weight the mix; filtering the excitation is not enough.
- Evidence: listening page of 2026-12-12.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-12-12

### L-015 · 2026-11-08 · Procedural creaks do not pass for stairs (`no-synth-creak-on-stairs`)
- Trigger: two listeners rejected a stair bed made from `synth creak` and `synth footstep`; one called it nothing like creaking.
- Hypothesis: a creak is stick-slip friction in a large wooden structure; the recipe models one small contact.
- Rule: for wood creaks use SA3 Medium or a library sound; `synth creak` is a placeholder.
- Evidence: film stair scene, 2026-11-07; SA3 Medium takes replaced it.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-08

### L-016 · 2026-12-22 · One queue file for all of ComfyUI (`one-queue-file`)
- Trigger: `gen` had learned to survive a missed poll (L-006) but still counted time behind other jobs and gave up at the first missed upload or download. Five sibling plugins had the same loop with other gaps.
- Hypothesis: each plugin fixed only the gap that had bitten it.
- Rule: queue, wait, upload and download only through `scripts/comfy_queue.py`; its copies and its test are kept equal.
- Evidence: 0.31.1; tests/test_comfy_queue.py.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-12-22

### L-017 · 2026-12-22 · A default can make a record false (`generated-means-ai`)
- Trigger: `library --type generated` wrote `ai_generated: false` unless `--ai yes` was given as well, so `ship` left the sound out of the AI disclosure.
- Hypothesis: the option existed before `--type` did, and its default was never looked at again.
- Rule: derive a fact from the field that already says it, and refuse the contradiction.
- Evidence: `test_generated_counts_as_ai_and_a_missing_model_is_named` (0.32.0).
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-12-22

### L-018 · 2026-12-22 · Read a table's caption before you rescale it (`normalized-once`)
- Trigger: the scores of a paper's table were normalized a second time, and "how many" came out as worse than noise. The caption said that the values were normalized already.
- Hypothesis: two tables in the paper carry the same rows, one raw and one normalized.
- Rule: take published values as the caption describes them; when a derived number surprises, check the derivation first.
- Evidence: GASA, table 3, read for 0.32.0 and corrected before it was written down.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-12-22

### L-019 · 2027-01-01 · Look at a real recording before you tune a recipe (`recording-first`)
- Trigger: `squeal` was built from papers on friction and checked for a steady tone; three of its four kinds failed the listen. One sheet of spectrograms of real hinges and brakes showed why: they slide, halve and tick, and ours held one pitch.
- Hypothesis: a physical model is judged by its own physics (is it tonal?) and not by the sound it should be.
- Rule: before building or reworking a recipe, fetch three or more open recordings, look at their spectrograms beside ours, and measure the same few figures on both. Keep two or three recordings back; once you have looked at their result, fetch fresh ones for the final figures. archive.org has CC0 film libraries (search `Red Library`, `GOLD TAPE`, `SSE Library`) and public-domain field recordings (radio aporee).
- Evidence: R-20270101-2 and -4. A listening test is still open, so this shows nearness to recordings, not success.
- Scope: skill
- Status: active · helpful 1 · harmful 0 · last_confirmed 2027-01-01
