# 2026-12-12 fit and daw (0.12.0)

Asked: use open-source editors (Ardour, Audacity, LMMS) when present, and turn sampled sounds into generative formulas.

Built: `sfx.py fit` (sample to sfxwright-patch) and `sfx.py daw detect|export|open|bext`. Details: skills/sfxwright/references/daw.md.

Installed on the Windows PC by winget: Audacity 4.0.2 (C:/Program Files/Audacity 4/bin/Audacity4.exe) and LMMS 1.2.2. Ardour is not on winget; its Windows build is a paid download, so it was not installed.

Found:
- LMMS 1.2.2 loads the generated .mmp and renders it headless (`lmms --render x.mmp --output y.wav`); second take at 0.787 s for 0.791 s.
- Audacity 4.0.2 starts with the .lof but stops on its first-run wizard; .lof import in 4.x is unconfirmed.
- Dead ends in the fitter: scoring at 16 kHz made bright waves alias and lose to noise (render at full rate); a score that discounted level rewarded quiet candidates (match loudness first); a 50 ms pitch window across an arpeggio reads the common period (1050 and 1400 Hz give 350 Hz), so pitch is tracked in 25 ms frames.
- Fitter results on starters rendered and fitted back: band_db 3.6 to 8.5, env_r 0.80 to 1.0. Not heard.

Owed: a listen of fitted takes beside their samples; confirm Audacity 4 .lof import after the wizard; fit filter sweeps and LFOs (whoosh comes out as a still band).
