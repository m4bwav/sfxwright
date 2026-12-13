# 2026-12-13 earshot deep harvest (0.13.0)

Built from four harvest notes (technique-harvest, sources/repo/earshot-*.md), clean room, earshot MIT credited:
`synth riser|downlifter|subdrop` with `--ask` routes; `compare --model-floor` and `fit --floor`; `review --blind` and
`review --score`; `mixtest` and `onsets --truth`; references/kits.md.

Found:
- The default 2 s riser read flat in level over its first half when level rode the same x^3 curve as the filter; level now rides x^(curve/2).
- The onset detector's fixed 12 dB rise misses hits under about +12 dB SNR (a +9 dB hit lifts the level about 9.5 dB). The `onsets` command defaults to 10 dB; avsync, timing and layer still use 12. Calibration in references/thresholds.md.
- A granular bed at default density fires onsets about 7 times a second by itself; use a smooth bed for truth mixes.
- No audio fixtures exist in the repo, so the render-floor held-out used a `synth modal` wood knock (seed 7) instead of a CC0 recording.
- 0.1.x changelog entries moved to ai-docs/changelog-0.1.md to keep readable skill markdown under its green budget.

Owed: a listen of riser, downlifter and subdrop; a real blind kit answered by a person; avsync, timing and layer checked at rise 10 dB.
