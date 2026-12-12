# 2026-12-11 synth rolling and scrape (0.8.0)

- Harvest of the Sound Design Toolkit 0.75 (GPL, ideas only). Of its models, rolling and scraping were the solid contacts our recipes lacked; breaking, bubbles, wind, fire, motors and impacts were already covered.
- Built `synth rolling` and `synth scrape` in `sfx_synth.py`, `--ask` rules for roll and drag words, tests in `tests/test_contact.py`.
- Held-out seed 7 at 32 kHz: scrape centroid 2585.6 Hz at 0.2 m/s, 5148.3 Hz at 2.0 m/s; rolling 1434.9 Hz (0.5 cm ball) vs 1350.7 Hz (8 cm).
- Not built: friction squeal (stick-slip) and crumpling. Still owed: a blind listen, README and wiki players.
