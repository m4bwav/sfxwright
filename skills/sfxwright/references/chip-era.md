# Chip-era synthesis: making a sound the real chip could play

Series (owner, 2026-12-19): one chip at a time, generic sounds only (no game names, characters or ripped samples). procwright owns the seeded generation and the limit checks (`pcg.py sfx --chip NES|GB|SNES --preset P`, with `--range N` for breaks and spread, `--mp4` for a clip); this page is the synthesis detail for designing or judging the sound. musicwright-game's references/chiptune.md is the music side.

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

## SNES (S-SMP SPC700 + S-DSP)

| Part | What it sounds like | Design levers |
|---|---|---|
| 8 sample voices | whatever BRR sample you load: no oscillators, so timbre is a sample design job; short looped single cycles (16-64 samples) save audio RAM and still give square, saw, sine or any additive wave | 14-bit pitch per voice (f = 32000 P / 4096 / L for an L-sample loop); signed 8-bit volume (negative = phase flip, an old surround trick) |
| BRR | 4-bit nibbles with a per-block shift and one of 4 predictor filters: bright waves lose a little high end and gain a faint grit | design cycles with gentle edges; keep block 0 of a loop on filter 0 so the loop restarts clean |
| ADSR / GAIN | hardware envelopes per voice: fast attack + quick decay to a low sustain = plucks and blips; slow attack = pads | the drivers mostly set ADSR per instrument and change volume per frame |
| noise | one global LFSR shared by every voice set to noise, 32 rates | explosions sweep the rate down; hats and snares at high rates; two noise sounds at once must share one rate |
| echo | delay 16-240 ms, feedback, 8-tap FIR: the console's signature room | 32-96 ms with modest feedback for lasers, coins and power-ups; FIR lowpass for a darker tail; the echo buffer costs 2 KB of audio RAM per 16 ms |

Synthesis rules that make it sound authentic:
- Output is 32 kHz through a 4-tap Gaussian interpolator, so everything is slightly soft; don't chase crisp highs.
- Audio RAM is 64 KB for driver, music, samples and echo together: budget the echo delay against the sample set.
- Echo on the sound effect and its feedback carry the era; keep the dry sound short and let the echo tail it.
- No ripped instrument samples: build cycles procedurally (additive harmonics, sampled noise bursts you make yourself) and encode them to BRR.

Per category (procwright `sfx --chip SNES`): jump/coin/powerup/select/hurt = square cycle; laser/blip/teleport = saw or sine cycle; explosion and hit = DSP noise; laser, coin, powerup, teleport and explosion get a seeded echo (delay, feedback, FIR flat/lowpass/soft/bright); jingle = additive lead + third-below harmony, sine bass, noise snare, echo on the lead.

Sources: fullsnes, SNES APU (https://problemkaputt.de/fullsnes.htm#snesapudspbrrsamples); SNESdev wiki, S-DSP registers and BRR samples (https://snes.nesdev.org/wiki/S-DSP_registers , https://snes.nesdev.org/wiki/BRR_samples); Nintendo SNES Development Manual, book 1, sound chapter.

## Genesis / Mega Drive (YM2612 FM + SN76489 PSG)

| Part | What it sounds like | Design levers |
|---|---|---|
| 6 FM channels, 4 operators | the console's bite: brassy, metallic, bell-like and slap-bass tones from phase modulation | 8 algorithms (chain = growl, two pairs = two-tone, all carriers = organ); feedback 0..7 on operator 1 turns a sine into a saw then noise; MUL ratios (0 = x0.5, 1..15) pick the harmonics, odd ratios like 7 or 14 give bells; modulator TL (0.75 dB steps) sets brightness |
| FM envelopes | per-operator AR, D1R, SL, D2R, RR | fast decay on the modulator = a bright attack that dulls (plucks, coins); slow attack on the carrier = swells |
| pitch | 11-bit F-number plus a 3-bit octave block, f = fnum x 53267 x 2^(block-1) / 2^20 | sweeps rewrite the F-number per frame; crossing a block boundary needs both registers |
| PSG tones | 3 plain squares, 10-bit dividers (f = 3579545 / 32N), 2 dB volume steps | true square leads, beeps and arpeggios beside the FM |
| PSG noise | Sega 16-bit LFSR: white or periodic (buzzy), three fixed rates or tone 3's divider | explosions and hits; clock it from a silent tone 3 to sweep the noise pitch |
| board | Model 1 output low-pass near 3.4 kHz; 9-bit FM DAC | keep the treble modest; grit comes from the DAC and FM, not from hiss |

Synthesis rules that make it sound authentic:
- Lean on FM: two-operator patches already cover most period sound effects; feedback is the cheapest brightness knob.
- Use the PSG for the squares and the noise; FM channels are the scarce, valuable ones when music is playing.
- Channel 6 can be an 8-bit PCM DAC for drum samples; make your own samples, never lift them.

Per category (procwright `sfx --chip GEN`): jump/coin/powerup/select/hurt = PSG square; saw sounds (laser, some blips) = one-operator FM saw by feedback 6; sine sounds = seeded two-operator bell or e-piano; explosion = white PSG noise clocked by tone 3; hit = periodic noise; jingle = FM lead (brass, e-piano or bell) + FM bass + PSG harmony + noise hat.

Sources: Plutiedev, YM2612 registers and PSG (https://plutiedev.com/ym2612-registers , https://plutiedev.com/psg); SMS Power, SN76489 (https://www.smspower.org/Development/SN76489); Sega Genesis Technical Overview, sound sections.

## Commodore 64 (MOS 6581 / 8580 SID)

| Part | What it sounds like | Design levers |
|---|---|---|
| 3 voices | thick, analog-feeling 8-bit computer sound | each voice picks triangle (soft, flute-like), sawtooth (buzzy), pulse (hollow to nasal by width) or noise; 16-bit pitch, f = Fn x 1022727 / 2^24 |
| pulse width | 12-bit, duty = PW / 4096 | sweep PW every frame (PWM) for the chorus-like shimmer the C64 is known for |
| ADSR | 4-bit attack, decay, sustain, release per voice, gated by the driver | no per-frame volume register: shape each sound by ADSR; retrigger needs the gate off for a frame |
| ring mod / hard sync | ring: voice N's triangle times voice N-1's square (bell, gong, metallic); sync: voice N restarts on each cycle of voice N-1 | sweep the synced voice's pitch for the classic sync growl; the modulator voice can stay silent |
| filter | one resonant low/band/high pass, 11-bit cutoff, 4-bit resonance, any voices routed through | cutoff sweeps on bass and noise are the signature; the 6581's curve differs chip to chip, the 8580 is cleaner |
| noise | 23-bit LFSR whose pitch follows the voice frequency | explosions through a closing low-pass; short high bursts as hats |

Synthesis rules that make it sound authentic:
- Three voices total: drums usually steal a voice for a frame or two (noise burst, then back to the note), the multiplexing trick.
- Use the filter; an unfiltered SID sounds thin.
- No sampled drums needed; never lift samples or tunes.

Per category (procwright `sfx --chip SID`): square sounds = pulse with the duty as width (teleport sweeps it); saw = sawtooth, a saw laser hard-synced to a silent voice 3; sine = triangle ring-modulated by voice 3; noise = noise through the low-pass sweeping shut; jingle = pulse lead with PW sweep, filtered saw bass, voice 3 shared by a noise hat and a triangle harmony.

Sources: MOS 6581 SID datasheet; Commodore 64 Programmer's Reference Guide, chapter 4 and appendix O; reSID (https://github.com/libsidplayfp/resid); Codebase64 SID articles (https://codebase64.org/doku.php?id=base:sid_programming).

## Apple II (1-bit speaker)

| Part | What it sounds like | Design levers |
|---|---|---|
| speaker | a raw buzzy click-tone; one bit, no chip | every read of $C030 flips the cone; the 6502 (1020484 Hz) times each edge in a delay loop, a half lasting 13 + 5 n cycles |
| volume | none in hardware | narrow the high half of the pulse: a 50 % square is loudest, 5 % is a quiet thin buzz; fades are width sweeps |
| pitch | as fine as the loop: 5 cycles a count | slides and arpeggios by changing the count each step; long counts give low growls |
| noise | software LFSR | flip on the LFSR bit; step delay sets the colour; skip flips to fade |
| two voices | duet routines: two counters in one loop, flip when either expires | the XOR of two squares, rough and detuned at high notes; keep the lead low |

Synthesis rules that make it sound authentic:
- One sound at a time, and the game stops while it plays: keep sounds short (blips under 0.1 s were the norm).
- Fades by pulse width, never by a smooth amplitude curve.
- The monitor bell (about 940 Hz, 0.1 s) is the reference beep.

Per category (procwright `sfx --chip APPLE2`): square sounds keep their duty (folded to 50 % or less) and narrow as they fade; saw = 20 % pulse; sine = square; noise = LFSR at four times the pitch; jingle = duet, lead and bass in one loop, a short rest between notes.

Sources: Apple II Reference Manual (1979), speaker soft switch and monitor WAIT/BELL; Jim Sather, Understanding the Apple II (1983), chapter 7; Paul Lutus, Electric Duet (1981).

## IBM PC speaker (8253/8254 timer channel 2)

| Part | What it sounds like | Design levers |
|---|---|---|
| timer square | a hard, bright beep; one 50 % square | channel 2 in mode 3, f = 1193182 / divisor (16-bit), written to ports 43h/42h; port 61h bits 0-1 switch it on and off |
| volume | none | sounds start and stop at full level; shape them with pitch and length instead, or use PWM |
| pitch | fine: under 2 cents of error across the musical range | per-frame divisor changes for slides, vibrato and arpeggios |
| harmony | one voice | arpeggiate the chord at 50-60 Hz on held notes; the ear fills in the chord |
| PWM samples | rough 6-bit sound with a faint carrier whine | timer channel 0 interrupts at ~18.6 kHz (PIT / 64) and sets a one-shot high time of 1..63 ticks; noise, speech and fades become possible, the CPU is busy meanwhile |

Synthesis rules that make it sound authentic:
- Square only and full volume: tones end with a hard cut, not a fade.
- Noise does not exist in the timer: play it as PWM samples or fake it with fast random divisors.
- Keep the carrier above hearing (C 128 ticks or fewer, 9.3 kHz up).

Per category (procwright `sfx --chip PCSPK`): square, saw and sine = the timer square, cut when the envelope falls under a quarter; noise sounds = PWM playback of an LFSR scaled by the envelope; jingle = one voice with a 60 Hz chord arpeggio on held notes and a PWM tick on the beats.

Sources: Intel 8253 and 8254 datasheets; IBM PC Technical Reference (1981) and PC AT Technical Reference (1984), timer and port 61h; RealSound-style PWM playback as described in Ralf Brown's port list (ports 40h-43h, 61h).

## AdLib (Yamaha YM3812 "OPL2")

| Part | What it sounds like | Design levers |
|---|---|---|
| 2-op FM channel (x9) | thin, glassy or reedy FM; less dense than 4-op Genesis FM | modulator into carrier (CNT 0) or both heard (CNT 1); TL 0..63 of the modulator sets brightness; MULT ratios (0.5, 1..10, 12, 15) set the harmonic family |
| feedback | 0..7 on the modulator | 5-6 gives saw-like buzz, 7 turns into noise |
| waveforms | sine, half-sine, abs-sine, quarter sine (OPL2 only has these four; 8 is OPL3) | non-sine waveforms give the classic hollow, nasal AdLib timbres |
| pitch | 10-bit F-number and 3-bit block at 49716 Hz, a few cents at worst | per-frame F-number writes for slides and arpeggios |
| rhythm mode | channels 7-9 become kick, snare, tom, cymbal and hi-hat | gives a drum kit but leaves 6 melodic channels |

Synthesis rules that make it sound authentic:
- Two operators only: a bright sound needs a loud modulator, not stacked layers.
- No noise channel: explosions are feedback-7 FM or rhythm-mode snare and hat.
- No sample playback on the AdLib itself (that is the Sound Blaster's DAC).

Per category (procwright `sfx --chip OPL2`): square = modulator at 2x the carrier (odd harmonics), saw = feedback 6, sine = additive organ, noise = feedback-7 self-modulation; jingle = lead, harmony and bass on channels 1-3 with rhythm-mode drums.

Sources: Yamaha YM3812 Application Manual and YM3014B datasheet; Ad Lib Programmer's Guide (1987); Jeffrey S. Lee, Programming the AdLib/Sound Blaster FM Music Chips (1992).

## Sound Blaster 1.x/2.0 (OPL2 + DSP 8-bit PCM)

| Part | What it sounds like | Design levers |
|---|---|---|
| FM | the AdLib's OPL2, same timbres and limits | as above |
| DSP DAC | one mono 8-bit unsigned PCM stream: gritty, hissy, quantisation noise on quiet tails | sample rate by time constant TC = 256 - 1000000 / rate (DSP 1.xx/2.00 up to about 23 kHz); 8, 11, 15 or 22 kHz are the usual picks |
| DMA | one transfer up to 64 KB | keep each sample short; long ones need chained transfers |
| output | fixed low-pass on the card | low rates sound dull and aliased, which is part of the character |

Synthesis rules that make it sound authentic:
- One PCM voice: a new sample cuts the one playing; mixing two effects means mixing in software first.
- Music on FM, effects and drums on the DAC: that split is the period sound.
- Let quiet tails stay grainy: 8-bit has 48 dB of range, do not dither it away.

Per category (procwright `sfx --chip SB`): tonal presets = the OPL2 mapping; explosion, hit and other noise sounds = a seeded digitized noise burst at 8-22 kHz; jingle = FM lead, harmony and bass with PCM kick and snare samples.

Sources: Creative Labs, Sound Blaster Series Hardware Programming Guide (DSP commands, time constant); Creative Labs, Developer Kit for Sound Blaster Series, 2nd ed. (1993); the OPL2 sources above.

## Amiga Paula (OCS/ECS 8364)

| Part | What it sounds like | Design levers |
|---|---|---|
| 4 DMA channels | 8-bit signed samples, crunchy and bright; no interpolation, so pitched-up samples alias and pitched-down ones get steppy | rate = 3546895 / period (PAL), period >= 124 (about 28.6 kHz); length in 16-bit words |
| volume | 0..64 linear per channel, no envelope hardware | the driver writes it each 50 Hz frame, so envelopes step |
| stereo | hard pan: channels 0 and 3 left, 1 and 2 right | put lead and drums on opposite sides, as trackers did |
| output | fixed RC low-pass near 4.4 kHz plus the switchable LED filter near 3.3 kHz | LED on = muffled, LED off = the brighter A500 sound |

Synthesis rules that make it sound authentic:
- Single-cycle tables for tones: short loops (16-64 bytes) give chip-like squares and saws; keep the period legal at the highest note by shortening the loop.
- One-shots loop a 2-byte silent word at the end; anything else rings on.
- Four voices total: music and effects share them, so effects steal a channel.
- Use your own or generated samples; do not lift samples from commercial games.

Per category (procwright `sfx --chip PAULA`): tonal presets = a procedural single cycle (square with duty, saw, sine or seeded additive) with the period re-set each frame; explosion, hit and other noise sounds = a seeded noise one-shot with a sliding period; jingle = the four-channel tracker layout (lead, harmony, bass, kick + noise hat).

Sources: Commodore-Amiga, Amiga Hardware Reference Manual, 3rd ed. (1991), chapter 5 "Audio Hardware"; Commodore A500 schematics (output filters).

That closes the series: NES, Game Boy, SNES, Genesis, C64, Apple II, PC speaker, AdLib, Sound Blaster, Amiga.
