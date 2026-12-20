# Chip-era synthesis: making a sound the real chip could play

Series (owner, 2026-12-19): one chip at a time, generic sounds only (no game names, characters or ripped samples). procwright owns the seeded generation and the limit checks (`pcg.py sfx --chip NES|GB --preset P`, with `--range N` for breaks and spread, `--mp4` for a clip); this page is the synthesis detail for designing or judging the sound. musicwright-game's references/chiptune.md is the music side.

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

## Game Boy (DMG APU)

| Voice | What it sounds like | Design levers |
|---|---|---|
| pulse 1/2 | same four duties as the NES, a little cleaner (linear mix, no nonlinear ducking) | 4-bit volume per frame; pulse 1 has a hardware frequency sweep (the "pew" of a laser or a rising jump without driver work) |
| wave | whatever 32 x 4-bit samples you put in wave RAM: sine for a soft flute, saw for a buzzy brass, a 25 % square for a hollow bass, two summed sines for an organ | **no volume**, only output level 100/50/25 %/mute, so fades go in 4 steps; one table per sound (rewriting wave RAM mid-note clicks on DMG) |
| noise | LFSR clocked at 262144 / (r 2^s) Hz, so pitch goes in octave steps (s) with 8 finer divisors (r); 7-bit width = short buzzy, tonal loop | step s up over frames for an explosion that sinks; 7-bit for hits, zaps and robot buzz |

Synthesis rules that make it sound authentic:
- Frame-rate changes only (the hardware frame is 59.73 Hz; 60 is close enough for design).
- Saw and sine timbres are real here: use the wave channel instead of faking them with a thin pulse.
- The wave channel's coarse level steps make fades sound stepped; lean into short, punchy envelopes.
- Output is a linear sum through a ~28 Hz capacitor high-pass: the mix is louder and boomier than the NES, but the tiny speaker of the handheld cut the bass, so test on headphones and on a phone speaker.
- Stereo exists (each channel left, right or both via NR51); hard-pan a sound effect away from the music lead for clarity on headphones.

Per category (procwright `sfx --chip GB`): jump/coin/powerup/select/hurt = pulse; laser, blip and teleport with saw or sine source = wave channel; explosion = noise, 15-bit; hit = 7-bit noise burst; jingle = pulse 1 lead (12.5/25/50 %), pulse 2 a third below at 25 %, wave bass from a triangle, sine, organ or 25 % square table, noise tick alternating 15/7-bit.

Sources: Pan Docs, Audio, Audio Registers and Audio details (https://gbdev.io/pandocs/Audio.html , https://gbdev.io/pandocs/Audio_Registers.html , https://gbdev.io/pandocs/Audio_details.html); gbdev wiki, Gameboy sound hardware (https://gbdev.gg8.se/wiki/articles/Gameboy_sound_hardware).

Next chips in the series: SNES SPC700, Genesis YM2612 + SN76489, C64 SID, Apple II speaker, PC speaker, AdLib OPL2, Sound Blaster, Amiga Paula.
