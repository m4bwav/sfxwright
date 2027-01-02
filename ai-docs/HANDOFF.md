# sfxwright handoff

State of 2027-01-01: version 0.39.0. The next research refresh is `next_due` in [evergreen.json](../skills/sfxwright/evergreen.json). The chip series (NES to Amiga Paula, 0.20.0 to 0.29.0) is complete. The [wiki](https://github.com/m4bwav/sfxwright/wiki) describes 0.32.0; all 176 commands on it were replayed on 2026-12-22.

What changed and why: [CHANGELOG.md](../skills/sfxwright/CHANGELOG.md). History: [log/](log/README.md). How to continue: [the continue prompt](plans/2026-11-06-sfxwright-continue-prompt.md).

"Lab" below is the workspace beside the clones that holds takes, listening pages and host notes. It stays out of this repository.

Scripts that measure recipes against recordings are in the lab under `measure/` (see its README).

## Waiting on the owner

- Listening page `sfx-listen-2027-01` in the lab, twelve questions: hinge, brake, glass, rolling, leaves and gravel, paws, gunshots, sweeps, patch starters, fly-by, and blind pairs for glass and swing (`key.json` beside the page says which clip is which). The owner may answer on `phone.html` beside it instead, a copy for the phone: then the answers arrive as text in the chat, starting with `sfx-listen-2027-01`. `askwright dashboard --remote` needs one command run as administrator first (`tailscale serve --bg --https=47631 http://127.0.0.1:47631`). On a pass: a player in the README or the wiki, each with its command. On a fail: back to Owed.
- Six played melodies in the lab (`played-melodies`, a page of its own): do the instruments and effects suit, and does the effect run into the music? ([log](log/2027-01-01-120000-melody.md)) After that, a wiki page with players.

## Owed, in order

1. Act on the answers of `sfx-listen-2027-01`. The hinge, brake and glass of `squeal` have no players in the README or the wiki; keep it so until they pass.
2. Wiki: bring it from 0.32.0 to the current version (`scene` from a camera track, leaves, gravel, paws, `gen --from`, `melody`, squeal). Replay its commands first: gravel, hinge, brake and glass sound different now, so their players may be out of date.
3. Calibrate on real material and write the readings into [thresholds.md](../skills/sfxwright/references/thresholds.md): `compare` with a pair near 4 dB (until then FAR is a hint), `avsync` on video-to-audio takes, the 12 dB onset rise in `avsync`, `timing` and `layer`.
4. Crumpling (paper, cans, foil) is not built. Work from the papers (Houle and Sethna 1996 for the sizes of the events), with tests and numbers from before and after. Compare with recordings, as for squeal and gravel (R-20270101-2, -4).
5. `fit` knows no filter sweeps, LFOs or FM. The Audacity 4 `.lof` import is unconfirmed.
6. Per-event strips in the playhead video for `sequence` and `layer`; `--range` for `patch render`.
7. A one-call command for layered variations, and a line that says which steps a single sound can skip (L-007).
8. Early reflections for `scene` from an image-source model (left out of 0.30.0).
9. Still unheard and on no page: fitted patches (0.12.0), `scene` with an approach, `events` and a camera track, `gen --from`.

CLICK stays weak, and the attack-skip lead is closed (thresholds.md). No other detector is planned unless a listening test shows that missed clicks matter.

Worth: the owner ruled keep on 2026-11-07 over a CUT verdict (T-20261107-1). Do not rerun or trim because of that result.

## Wiki upkeep

From the wiki clone: `python _verify/wiki-verify.py . <scratch> --out _verify/wiki-verify.out.txt`, with `SFX_REPO` pointing at the checkout to test. `--rewrite` writes new output into the pages; read the diff afterwards. Put `$ echo $?` on a line of its own: after a semicolon it prints 0. A player's address answers 404 outside a rendered page, so test the `<video>` tag of the page itself.

## Open points

Stability's licence needs a registration for commercial use and ends at USD 1M revenue, affiliates included. Sonniss, BOOM and A Sound Effect forbid AI training. `EmptyLatentAudio` makes at least 1 s. An older ComfyUI offers only ElevenLabs v2, which ends on 2027-03-01.
