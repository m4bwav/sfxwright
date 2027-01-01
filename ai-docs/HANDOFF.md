# sfxwright handoff

State of 2027-01-01: version 0.37.0. The next research refresh is `next_due` in [evergreen.json](../skills/sfxwright/evergreen.json). The chip series (NES to Amiga Paula, 0.20.0 to 0.29.0) is complete. The [wiki](https://github.com/m4bwav/sfxwright/wiki) describes 0.32.0; all 176 commands on it were replayed that day.

What changed and why: [CHANGELOG.md](../skills/sfxwright/CHANGELOG.md). History: [log/](log/README.md). How to continue: [the continue prompt](plans/2026-11-06-sfxwright-continue-prompt.md).

"Lab" below is the workspace beside the clones that holds takes, listening pages and host notes. It stays out of this repository.

## Waiting on the owner

- Six played melodies in the lab (`played-melodies`): do the instruments and effects suit, and does the effect run into the music? ([log](log/2027-01-01-120000-melody.md)) After that, a wiki page with players.
- Listening page `sfx-contact-3` in the lab: four rolling takes, 1 and 4 reworked in 0.12.2. On a pass, put the rolling player back into the README (seed 7). The wiki gallery already plays the reworked sound: its audio was compared with a fresh render on 2026-12-22 and is the same. On a fail, try a separate ball mode plus an amplitude wobble from the rotation.
- MOSS-SoundEffect v2 against Stable Audio 3 Medium on the twelve prompts of the November bake-off. The files are downloaded; running a third party's server needs a yes.

## Owed, in order

1. Rework `synth squeal` for hinge, brake and glass. Only chalk passed on 2026-12-11, and brake also flags CLICK. Then a listening page. They have no players in the README or the wiki; keep it so until they pass.
2. Listening pages for what has only been measured: riser, downlifter and subdrop (0.13.0), fitted patches (0.12.0), patch starters (0.11.0), retro select, hurt and teleport (0.19.0), `scene` with a fly-by, an approach, `events` and `doppler` (0.2.2, 0.30.0, 0.31.0), `scene` from a camera track, `footstep` on leaves and with `foot=paw` (0.35.0; for the paws no recording to compare with either, and takes of paws on wood or stone lie up to 7 dB apart), gunshot. Several of them have players that were chosen on check numbers.
3. A blind listen of `shatter` and `swing`, seed 7 of each beside a model take. Both passed a first listen.
4. Calibrate on real material and write the readings into [thresholds.md](../skills/sfxwright/references/thresholds.md): `compare` with a pair near 4 dB (until then FAR is a hint), `avsync` on video-to-audio takes, the 12 dB onset rise in `avsync`, `timing` and `layer`.
5. `fit` knows no filter sweeps, LFOs or FM. The Audacity 4 `.lof` import is unconfirmed.
6. Per-event strips in the playhead video for `sequence` and `layer`; `--range` for `patch render`.
7. Crumpling (paper, cans, foil) is not built. Work from the papers (Houle and Sethna 1996 for the sizes of the events), with tests and numbers from before and after.
8. A one-call command for layered variations, and a line that says which steps a single sound can skip (L-007).
9. Early reflections for `scene` from an image-source model (left out of 0.30.0).
10. `footstep surface=gravel` has no single cracks; two recordings have 11 and 29 a second (R-20261225-1). Rework it with the cracks of `leaves`, then a listening page beside the old one.

CLICK stays weak, and the attack-skip lead is closed (thresholds.md). No other detector is planned unless a listening test shows that missed clicks matter.

Worth: the owner ruled keep on 2026-11-07 over a CUT verdict (T-20261107-1). Do not rerun or trim because of that result.

## Wiki upkeep

From the wiki clone: `python _verify/wiki-verify.py . <scratch> --out _verify/wiki-verify.out.txt`, with `SFX_REPO` pointing at the checkout to test. `--rewrite` writes new output into the pages; read the diff afterwards. Put `$ echo $?` on a line of its own: after a semicolon it prints 0. A player's address answers 404 outside a rendered page, so test the `<video>` tag of the page itself.

## Open points

Stability's licence needs a registration for commercial use and ends at USD 1M revenue, affiliates included. Sonniss, BOOM and A Sound Effect forbid AI training. `EmptyLatentAudio` makes at least 1 s. An older ComfyUI offers only ElevenLabs v2, which ends on 2027-03-01.
