# sfxwright handoff

State 2026-12-19: 0.19.0 (procwright cross-pollination, chip series queued).

State 2026-12-12 late (rolling second rework, 0.12.2). Earlier: 2026-11-07, end of session 9. Public repo, v0.1.10, wiki at 0.1.8 (0.1.9 and 0.1.10 change references only).
Wiki at 0.1.28 since 2026-11-18 (synth ir, edit --op compress, new recipes, sequence --walkers, check --mono; 160 transcript commands replay clean). wiki-verify.py now takes SFX_REPO to point at a worktree.

## Waiting on Mark
- Optional: books still missing, `books/sfx-wanted-books.md`.

## Owed, in order
0. 2026-12-19 (0.19.0): `--mp4` playhead previews, `--rng splitmix`, `--twice`, `--range`; retro select/hurt/teleport. All gallery and README videos re-rendered with the playhead and re-uploaded; new retro kinds unheard. Follow-ups: per-event strips in the video for `sequence` and `layer` outputs (avclip takes an event list), `--range` for `patch render`.
0. LONG-RUNNING SERIES (owner 2026-12-19): chip-era sound catalog, 8- and 16-bit synthesis from the Nintendo era on, plus Apple and PC. One chip per session, NES first: NES 2A03 (2 pulse at 4 duties, triangle, 15-step/93-step noise, DPCM), Game Boy (2 pulse, 4-bit wave RAM, noise LFSR), SNES SPC700 (8 BRR sample voices, echo FIR), Genesis YM2612 (6-channel 4-op FM) + SN76489 (3 square + noise), C64 SID (3 voices, ADSR, ring mod and sync, filter), Apple II 1-bit speaker, PC speaker (1-bit square, PWM tricks), AdLib/OPL2 (9-channel 2-op FM), Sound Blaster (8-bit PCM DAC + OPL), Amiga Paula (4 x 8-bit PCM, hard stereo). Per chip: a reference note with primary sources (datasheets, hardware manuals, period developer docs), a `synth chip --chip NAME --param kind=...` recipe that obeys the chip limits, per-category recipes (jump, coin, laser, explosion, power-up, hit, menu blip, jingle), MP4 examples via `--mp4`, and `--twice`/`--range` tests. Split of work: sfxwright owns the synthesis detail, procwright the seeded constraint layer (`pcg.py sfx --chip`), musicwright the chiptune music side. Generic only: no game names, characters or ripped samples.
0. Earshot deep (0.13.0, 2026-12-13): riser, downlifter, subdrop unheard; blind kit not yet answered by a person; avsync/timing/layer still at onset rise 12 dB. See log 2026-12-13-earshot-deep.md.
0. `fit` and `daw` (0.12.0, 2026-12-12): fitted patches unheard; Audacity 4 .lof import unconfirmed (first-run wizard open); fitter lacks filter sweeps, LFOs, FM. See log 2026-12-12-fit-and-daw.md.
0. Listen page waiting on Mark: http://127.0.0.1:47631/s/3440ed820eac/ (set D:/m4bwa/Claude/Projects/Ai/sfxwright-lab/contact/ask/sfx-contact-3, clips in contact/clips3; if down, `ask.py serve <set> --detach`). Rolling second rework (0.12.2, PR #75, released): takes 1 (slow marble) and 4 (fast big ball) reworked, 2 and 3 unchanged. Pass: rolling README player back (seed 7), replace the wiki gallery rolling audio. Fail: try a separate ball mode plus rotation AM. Fast scrape passed on sfx-contact-2 (acted on; log 2026-12-12-220000-rolling-rework-2.md).
0. Squeal rework: on sfx-contact-1 only chalk passed; hinge, brake and glass failed. Rework those three (brake also flags CLICK), then a listen page. Remove their README and wiki players until they pass if any exist.
0. Wiki Sound Gallery still has a rolling row from 2026-12-11 that predates both reworks; fast scrape now passes, so its gallery audio can be refreshed to 0.12.1; replace its audio once rolling passes, or drop the row if it fails again.
0. Sound gallery (2026-12-11): rolling, scrape, squeal, gunshot and five patch starters now have README or wiki players, chosen on check numbers only; Mark has not listened to them. `impact` and `ui_error` were left out for check flags. See log 2026-12-11-sound-gallery.md.
0. `sfx.py patch` (0.11.0): JSON synth patch format, six starters, unheard; a listen page for the starters is owed. See references/patch.md.
0. `squeal` (0.10.0, PR #69, released) is built, unheard; `check` flags CLICK on the brake take. Installed plugin is at 0.10.0.
0. Crumpling (paper, cans, foil) not built (SDT harvest, adopt-partly; notes at `technique-harvest/ai-docs/sources/repo/elseviersoftwarex-softx-d-16-00016.md`). Clean-room from the papers (Houle and Sethna 1996 for event sizes), tests, before/after numbers, one PR, merged when checks pass.
0. `shatter` and `swing` (0.7.0) passed a first listen (2026-12-11) and have README and wiki players and recipe rows. Still owed: a blind listen of seed 7 of each beside a model take. The wiki still describes 0.1.28 (8 check differences); updating it to 0.7.0 is its own job.
0. `compare` (0.2.4) is uncalibrated against ears: listen to a pair near 4 dB before trusting FAR. The wiki has no `compare` entry yet.
0. `scene` (0.2.2) is unheard: render a fly-by and an approach with real takes and listen before calling it good.
0. `avsync` (0.2.1) is uncalibrated: run it on the first real V2A takes and record readings in thresholds.md.
1. Evergreen refresh due 2026-11-20.
2. voicewright's worth KEEP may have a contaminated baseline (run folder named the skill; fixed in evergreen 0.18.5). Its session should grep its without-arm transcripts for `voicewright` before rerunning anything.

CLICK stays weak; the attack skip lead is closed (thresholds.md). No other detector is planned unless a listen shows missed clicks matter.

Worth: Mark ruled keep as is on 2026-11-07, over the CUT verdict. Do not rerun or trim for this result.

Dropped: Small SFX base vs distilled listen (Medium beat Small SFX 12 to 0). Other takes for pilot mix A (the fish listen did not show that seeds matter).

## Wiki upkeep
From the wiki clone: `python _verify/wiki-verify.py . <scratch> --out _verify/wiki-verify.out.txt`; `--rewrite` writes new output into the pages, then read the diff. It expects the repo as sibling `sfxwright`.

## Open points
Stability licence needs registration and under USD 1M with affiliates; Sonniss, BOOM and A Sound Effect ban AI training; `EmptyLatentAudio` minimum 1 s; both hosts offer only ElevenLabs v2, removed 2027-03-01.
