# Code map

| path | holds |
|---|---|
| `skills/sfxwright/SKILL.md` | the workflow |
| `skills/sfxwright/references/` | plan, format, routes, edit, thresholds, finish, rights |
| `skills/sfxwright/scripts/sfx.py` | CLI and the sound list |
| `skills/sfxwright/scripts/sfx_audio.py` | WAV, FFT, measurements, flags |
| `skills/sfxwright/scripts/sfx_synth.py` | procedural recipes |
| `skills/sfxwright/scripts/sfx_fit.py` | `fit`: sample to sfxwright-patch (measure, try shapes, score with compare) |
| `skills/sfxwright/scripts/sfx_daw.py` | `daw`: find Audacity/LMMS/Ardour, write .lof, labels, .mmp, BWF bext |
| `skills/sfxwright/scripts/sfx_patch.py` | sfxwright-patch JSON: validate, upgrade, render, randomize, ear check; source/effect registry |
| `skills/sfxwright/scripts/sfx_voices.py` | `voices`: play-call log against a voice pool, priorities, per-sound limits |
| `skills/sfxwright/scripts/sfx_melody.py` | `melody`: played tunes, instruments, tuned effects, clashes |
| `skills/sfxwright/scripts/sfx_squeal.py` | `synth squeal`: hinge, brake and glass (chalk is in `sfx_synth.py`) |
| `skills/sfxwright/scripts/sfx_listener.py` | `scene`: camera or head track, cuts, world places |
| `skills/sfxwright/schema/`, `skills/sfxwright/patches/` | patch JSON Schema; starter patches |
| `scripts/calibrate.py` | planted-fault calibration on real audio |
| `scripts/budget.py` | size budget |
| `tests/` | offline unit tests |
| `evals/` | eval cases |
| `ai-docs/` | research, decisions, log, handoff |
