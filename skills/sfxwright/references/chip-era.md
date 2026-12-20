# Chip-era synthesis: making a sound the real chip could play

Series (owner, 2026-12-19): one chip at a time, generic sounds only (no game names, characters or ripped samples). procwright owns the seeded generation and the limit checks (`pcg.py sfx --chip NES --preset P`, with `--range N` for breaks and spread, `--mp4` for a clip); this page is the synthesis detail for designing or judging the sound. musicwright-game's references/chiptune.md is the music side.

## NES (Ricoh 2A03, NTSC)

| Voice | What it sounds like | Design levers |
|---|---|---|
| pulse 1/2 | 12.5 % thin and nasal, 25 % bright, 50 % hollow square, 75 % = 25 % inverted (same timbre) | 4-bit volume per frame (punch = 15 then fall), period sweep for slides, duty swap per frame for a "wah" |
| triangle | soft, round, an octave below a pulse at the same period; the 4-bit steps add a faint buzz | no volume: a fade is impossible, only on/off; a fast downward period sweep makes the classic kick |
| noise | 16 fixed periods from hiss (period 4) to rumble (4068 cycles); mode 1 (93-step) rings metallic and pitched | step the period index down over frames for an explosion; mode 1 for hits, clanks, robot voices |
| DPCM | 1-bit delta samples | out of scope in this series (samples) |

Synthesis rules that make it sound authentic:
- Change pitch, volume and duty only once per 60 Hz frame. Smooth slides sound like a modern synth; stepped slides sound like the era.
- Pitch comes from an 11-bit period: high notes detune (about 5 cents at A4, 15-20 cents above C7). Do not retune; the error is part of the sound.
- The mixer is nonlinear (pulse = 95.88 / (8128 / (p1+p2) + 100)): two loud pulses are less than twice as loud as one, and a loud triangle/noise ducks the other. Model it rather than summing.
- Output passes 90 Hz and 440 Hz high-passes: no deep sub; the "bass" is the triangle's upper harmonics.
- At most two pulse sounds at once, and music usually owns them: a sound effect that steals pulse 2 for a few frames is the period-correct choice.

Per category (what procwright's presets do): jump = pulse, rising slide 0.8-1.5 oct, 25-50 % duty; coin = two-step pulse arpeggio (+4/+5/+7); laser = falling pulse slide, 12.5 % duty; explosion = noise, period stepping coarser, punchy decay; power-up = 6-step rising arpeggio; hit = 93-step noise burst; menu blip = 3-5 frame pulse or triangle tick; jingle = lead on pulse 1, a third below on pulse 2 at 25 % and quieter, root bass on triangle, noise tick per beat.

Sources: NESdev Wiki APU pages (https://www.nesdev.org/wiki/APU , .../APU_Mixer , .../APU_Noise); Blargg, NES APU Sound Hardware Reference (2004), https://www.nesdev.org/apu_ref.txt.

Next chips in the series: Game Boy, SNES SPC700, Genesis YM2612 + SN76489, C64 SID, Apple II speaker, PC speaker, AdLib OPL2, Sound Blaster, Amiga Paula.
