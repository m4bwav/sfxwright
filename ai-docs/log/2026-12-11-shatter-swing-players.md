# 2026-12-11 shatter and swing players

- Tests 109 OK, budget green, on `synth-shatter-swing`.
- Rendered `synth shatter --seed 7` (0.780 s) and `synth swing --seed 7 --param thickness=0.006` (0.349 s); `check` flagged nothing.
- The owner listened to both player MP4s on an askwright page and passed both.
- Uploaded both MP4s through the wiki editor without saving; matched addresses by duration in the signed-in browser (1.48 s shatter, 1.05 s swing). ffprobe on the asset URLs gets 404 outside the browser.
- README "Hear it" now has six sounds.
- Wiki not touched: it waits for 0.7.0 on `main` and the owner's yes to the diff.
