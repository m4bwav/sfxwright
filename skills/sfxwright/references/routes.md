# Routes

## Listening result, 2026-11-06

One listener, blind, 12 sounds, level-matched, first take of each route with no seed fishing and no layering. Picks: SA3 Medium 10 of 12, procedural 2 of 8 (laser, campfire), SA3 Small SFX 0 of 12. Medium won the plastic button and gravel step too, against what the reading predicted. One person and one seed: strong enough to set defaults, not to prove a route is good. Vehicle, creature, magic and comic rows had only the two models to choose from. ElevenLabs and video routes were not tested, and the other rows below stay grade D (reading and inference).

| Job | Default | More | Note |
|---|---|---|---|
| One-shot, impact, foley hit | SA3 Medium, batch 4 | SA3 Small SFX only when Medium will not fit the hardware | ElevenLabs v3 if keyed and paid |
| Footsteps | One SA3 Medium step per take, or CC0 slices; then `sequence` | | Never a generated walk |
| UI | SA3 Medium for a physical button; `synth click, switch, beep` when there is no model or a synthetic beep is wanted | jsfxr family | Reports of jittery ElevenLabs UI sounds, one thread |
| Retro | `synth retro`, jsfxr, ZzFX 1.4.1 or later, Bfxr2 | | No AI. The noise of older ZzFX versions rings faintly metallic |
| Ambience, loop | SA3 Medium (picked for gentle wind), or `synth fire` for fire; 15 to 60 s, `loop`, FLAC | ElevenLabs v3 `loop` | Bed plus sparse events |
| Creature | Recorded voice or animals, slowed and processed | ElevenLabs v3, SA3 Medium | Low confidence |
| Vehicle, machine | SA3 Medium | ElevenLabs v3 | Doppler by prompt or in post |
| Magic, sci-fi | SA3 Medium, layered | ElevenLabs v3 | Wordless robot babble or a computer's looping tones: `synth droid` (unheard). A robot that says words is speech, not this, and `--ask` refuses it |
| Comic stinger | SA3 Medium | musicwright when it has a melody | Won its one blind test |
| Silent video, commercial, local | HunyuanVideo-Foley XL, outside EU, UK, KR | LTX-2.3 with Lightricks' Foley LoRA, clips of about 4 to 7 s, below USD 10M revenue | Install needs a yes. The LoRA is not validated on LTX-2.5 |
| Silent video, hosted | Mirelo SFX 2.1 on a paid plan: stereo, sounds move with the picture, about USD 0.02 a second | SFX 2.0 (mono), which has a ComfyUI partner node | The output carries an AI watermark |
| Over USD 1M revenue | Hosted, a Stability licence, or [MOSS-SoundEffect v2](#moss-soundeffect-v2-no-revenue-limit) | Procedural and CC0 stay free | Never default to SA3 |
| Web game that may ship no audio files | Make the sound by the normal route, then pack it: Opus at 16 kbit/s inline as base64 | A parametric sketch (see RESEARCH.md), not built here | Never design the sound in code. Score the packed copy with `compare` |
| Sample pack for sale | Procedural or own recordings | MOSS-SoundEffect v2, disclosed as AI | The other generators' terms are unclear or against it |

## ComfyUI

`gen` reads `/object_info` and picks by checkpoint name. Hosts: `--host`, or `SFX_COMFY_URLS` (comma list), or local defaults. Settings from the official templates: distilled 8 steps, CFG 1, lcm, simple; `_base` 50 and 7; Open 1.0 50, 4.98, dpmpp_3m_sde_gpu, exponential. FLAC, never the templates' MP3. `EmptyLatentAudio` minimum is 1 s: trim shorter sounds. Queues behind a busy host. Comfy-Org mirrors are ungated; the licence applies regardless. If comfyui-gen is installed, follow its host rules.

Partner nodes (paid, so ask), read 2026-12-22:

- **ElevenLabs Text to Sound Effects:** v3 by default. Write English, at most 450 characters; other languages are often read aloud instead. 0.5 to 30 s, with a loop switch. A ComfyUI that shows only v2 is outdated. The direct API still uses v2 when a request names no model, and v2 is switched off on 2027-03-01, so always send `model_id: eleven_text_to_sound_v3`.
- **Mirelo Text to SFX, Video to SFX:** SFX 2.0 only, 0.1 to 600 s, mono. The same seed does not repeat a sound: keep the file.

Foley LoRA for LTX-2.3 (Lightricks' guide, read 2026-12-22, not run here): mute the clip first, 960x544 at 24 fps, 89 frames as trained (the workflow loads up to 169), longer clips in windows. Audio guidance 6 to 8; near 4 it goes almost silent. Describe the action you can see and end with `No speech is present. No music is present.` Quiet scenes depend on the seed: make several.

## MOSS-SoundEffect v2, no revenue limit

Apache-2.0 weights (model card read 2026-12-22): 1.3B parameters, 48 kHz mono, up to 30 s, English or Chinese prompts, no fee and no registration. In a blind test here (one listener, eight pairs, one take each) it drew 4 to 4 with SA3 Medium: MOSS won a dropped crate, a button, a passing truck and a magic spell; SA3 won swords, a footstep, wind and a beast (R-20270101-3). At about 12 minutes a sound that is no reason to switch: use it where the revenue limit rules SA3 out.

- ComfyUI itself has no node for v2. Two small community packs load it (read, not run here; installing one needs a yes): [comfyui-moss-soundeffect-v2](https://github.com/HuizhiXu/comfyui-moss-soundeffect-v2) (about 11 GB of GPU memory) and [ComfyUI-MOSS-SFX](https://github.com/Linchwe/ComfyUI-MOSS-SFX) (a `low_vram` mode for 8 GB cards). The pack for the whole MOSS family loads the older v1 (8B, about 18 GB).
- It runs from its own repository in a Python 3.12 environment, about 11 GB of weights, or as 7 GB of GGUF files in `openmoss`, a C++ server by a third party. Installing either needs a yes.
- The card's settings: 100 steps, CFG 4, shift 5. It always renders 30 s and cuts to the length you ask for, so a click costs as much time as an ambience.
- Slow: 697 to 760 s for one sound (six timed, 1 to 12 s long, `openmoss` through Vulkan on a 16 GB card, about 8 GB used). SA3 Medium made 36 takes from the same prompts within 37 s. Plan five sounds an hour and nothing else on the card. The PyTorch route was not timed; a port for an AMD chip reports 14 s for a 5 s sound at 50 steps, so the 12 minutes may be this setup and not the model (R-20270101-5).
- `openmoss` picks the second graphics card unless told otherwise and ends when there is none: start it with `--main-gpu 0`.
- Record each take: `library FILE --type generated --model "MOSS-SoundEffect v2" --licence apache-2.0 --prompt TEXT --seed N`.

Small or no GPU: TinyAudio (MIT, 87M parameters) makes 10 s at 44.1 kHz with 0.5 GB of GPU memory, and a one-step version runs on a CPU at some loss of quality. In its makers' test ten listeners put the larger setting level with TangoFlux. Nobody has compared it with SA3, and it is untested here. OptimAI-Sound-Edge (Apache-2.0, 118 MB, 1 to 10 s) runs in a browser without a GPU; its makers hear an unwanted voice in about 10 % of its sounds. Untested too.

## Prompts

- **SA3:** `gen` adds `TrackType: SFX,` and `Length: X seconds`. Then source, material, space (close-up, distant, echoing), time (attack, decay, approaching). Recording words help: dead room, ribbon mic. Avoid vocal words and timing cues. Lengths: impacts 1 to 3 s, actions 3 to 6, ambience 6 to 15. What it hears in a prompt is measured below.
- **Open 1.0:** concrete physical description.
- **ElevenLabs:** action, setting, performance; "X, then Y"; exact repeat counts are unreliable.
- **Mirelo:** one line naming the sound.

What SA3 Medium does with each part of a prompt, from 0 (no better than noise) to 1 (as good as clips that people confirmed), 100 prompts per property, judged by a model that was checked against listeners (GASA, arXiv:2612.04530, table 3; Small SFX scores about the same on most):

| Heard | Half heard | Mostly ignored |
|---|---|---|
| coming closer or going away 0.76, pitch rising or falling 0.66, details of a person who is heard 0.61, mood 0.59, style 0.53, left or right 0.52, repeated or single 0.51, the source itself 0.51 | how many 0.43, the action 0.41, changing timbre 0.37 | a fixed pitch 0.27, which of two events comes first 0.27, moving left to right 0.23, the room 0.23, material 0.19, foreground against background 0.16, loudness 0.13, timbre 0.12, two sounds at once 0.07, duration 0.07, swelling or fading 0.05 |

So ask for one source doing one thing, and describe change (falling, approaching) rather than a fixed state (low, dull): a fixed value needs something to compare it with, a change does not. Build the right-hand column yourself: order and overlap with `layer`, `sequence` or `scene`, level and fades with `edit`, the room with a reverb, a pass from left to right with `scene`. Pick a take for its material by ear. A high CLAP score is no reason to pick a take: across the eleven models tested it said little about which one follows prompts (correlation 0.26).

## Start from a sound (`gen --from`)

<!-- harvestwright: stable-audio-uses-14 https://artintech.substack.com/p/14-unconventional-uses-of-stable blog - 2026-12-23 -->
SA3 can start from a sound instead of from noise. The file is noised part of the way, by `--change` (0 to 1), and made new from there. Two uses (after Pons, *14 unconventional uses of Stable Audio 3*, and the experiments by Parviainen he shows). Judged by measurements and spectrograms, not by ear:

**A sketch gives the timing, the words give the sound.** This does what words cannot order: when each hit falls, which comes first, a slow swell, a pitch curve. With words alone the model put the hits where it liked, and two sounds came out as one.

1. Draw it as a patch: one `noise` layer with a `bp` filter per stroke. `start_s` and `length_s` set the time, `cutoff_hz` the pitch, `filter.env` a slide, `env` the shape ([patch.md](patch.md)). `sequence`, any `synth` recipe or a sound made with the mouth work too. A mouth recording is the speaker's own: record it with `library FILE --type recording --licence own` first.
2. `gen "three knocks on a wooden door, close-up" --from strokes.wav --takes 6`. The words name the source and the material, not the timing.
3. `--change 0.5` to 0.6 keeps the timing. The average colour moves from the strokes towards what the words alone give, but not always far: gravel steps stayed nearer to the strokes. At 0.7 hits start to go missing or get added, above 0.8 the sketch is ignored. Draw the tails too: at 0.5 a bell rings as long as its stroke.

**A set of variations from the take you picked.** `gen --from picked.flac --takes 6` reuses the prompt on record. Each take gets an attack of its own, which `vary` cannot do, and stays closer to the pick in timing and colour than new seeds do. Keep the words: with an empty prompt (`gen ""`, the advice for loops of music) one-shots drifted in colour and level. `--change 0.3` for closer copies. Then `set`, and `level` when the levels differ. A varied loop needs `loop` again.

The takes inherit the source's licence and records. A library whose terms restrict AI (Sonniss, most commercial packs) is refused. `gen` raises a quiet source by its peak, so one loud click hides a quiet body and the takes do not follow it: take the click out or level the source first. In a graph of your own: the encoder takes stereo only, a quiet file is not followed (raise it to about -6 dBFS), and KSampler's `denoise` is not the noise level. With 8 steps 0.5 means 0.67, and from 0.89 the source is ignored without a warning. Give the levels with `ManualSigmas` and `SamplerCustom`, as `gen` does.

## Recipes (`synth`, no model)

`shaker, modal (material=wood|metal|glass|stone|plastic, strike=0-1 hit point, velocity=0-1 harder is brighter), footstep (surface=gravel|wood|stone|metal|grass|snow|leaves, state=walk|run|sneak, weight 0-2, foot=shoe|paw, claws 0-1 with paw on wood, stone, metal or gravel), click, switch, beep, wind (gentle=yes), fire, explosion (distance), whoosh (passby=0.05-0.5 for a Doppler pass), creak, retro (kind=coin|laser|jump|hit|explode|powerup|blip|select|hurt|teleport), bubbles (size, rate), rain (surface=hard|water|mixed), motor (rpm, poles, brush; electric), engine (rpm 300-9000, rpm_to for a rev, cylinders 1-12, load 0-1, pipe 0.2-4 m: four-stroke firings at rpm/120 x cylinders), jet (throttle 0.05-1, throttle_to, spool s of lag, whine 0-1), cricket, pluck (hz, t60), granular (grain_ms 5-60, density, hz, spread), sea (hs, tp peak period s, wind U10 m/s, foam 0-1; also as `--hs --tp --wind --foam --seconds` flags), gunshot (enclosure 0 open street to 1 small room sets the tail, distance 0-1 removes the crack first, pitch), impact (size 0.3-2.5 heavier is deeper, longer and louder; crack 0-1 the slap on top), shatter (material as modal, size 0.3-3 bigger is lower and slower, pieces 1-60 where 1 is one object bouncing, burst 0-1 the rupture noise), swing (speed 3-80 m/s at the tip, thickness in m sets the whistle pitch, length in m, wake 0-1 the rush, seconds), rolling (material as modal is the surface, speed 0.05-3 m/s faster is brighter, radius 0.3-10 cm bigger is darker, bumps 0-1 grit), scrape (material as modal, speed 0.05-3 m/s peak of one stroke, roughness 0-1, pressure 0-1), squeal (kind=hinge|brake|chalk|glass, speed 0.02-1 m/s, pressure 0-1, seconds by kind 1.2-3.5: hinge slides, halves and ticks, lower when pressed harder; brake is a cry over the wheel, which slows to a stop; glass swells and beats with the finger, faster with speed; only chalk has passed a listen, and `check` flags CLICK on the brake's clean tone and the hinge's ticks), cloth (speed 0.2-12 movements a second, weight 0-1 silk to heavy coat), roomtone (fan 0-1 opens the air and speeds the fan, hum 0-1, hum_hz 30-400: an indoor air bed), chop (cuts, interval s, crunch 0-1, board 0-1: the wood knock trails each crunch by 30 ms), drum (kind=kick|tom|snare|hat|openhat|cymbal|cowbell|clave|bell|timpani, hz pitch, decay 0.2-4 scales every time, velocity 0-1: kick and tom pitch falls with the amplitude, a harder snare is noisier, a harder timpani is only louder), droid (kind=chatter|readout, rate 1-30 steps a second, lo and hi 50-8000 Hz, glide 0-1 share of slides against jumps (chatter only), voice 0-1 throat: chatter is a droid's babble; readout is a stepped tone pattern that closes on the end of the file, with rate moved to the nearest whole number of steps in the length)`; `wind`, `rain` and `granular` take `colour=white|pink|brown` for the noise under them: pink for even washes, brown for rumble and distant wind (Boulanger ed., *The Csound Book*, ch. 11, 16; unheard). The last four (Farnell ch. 35-50, 0.1.12) have not been in a blind listen; use them as no-model drafts and ambience beds. `engine` and `jet` (Farnell ch. 45 and 47) are unheard too, and so are `cloth`, `roomtone` and `chop` (Tsugi's procedural foley breakdown). `droid` is unheard as well, and `check` often flags CLICK on it although its steps are smoothed: the flag falls on clean tones of about 2 to 3.4 kHz, and with hi=1200 it does not appear. `shatter` and `swing` (0.7.0) and `rolling` and `scrape` (0.8.0) are unheard too. Pass with `--param name=value`. Same seed, same file. In the listen, `retro` laser and `fire` beat the models; wood, metal, switch, gravel step, gentle wind and explosion lost. So use `retro` and `fire` by choice and the others as the no-model fallback.

`footstep surface=leaves` is dry leaf litter: cracks of a millisecond over a rustle. It was set on field recordings of people walking in leaves and measured against others (RESEARCH.md, R-20261225-1): its crackle and length are nearer to them than any other surface's, its colour is not, and nobody has compared the two by ear. Gravel has them too since 0.39.0, fewer and lower, from three contacts of the shoe; recordings of gravel lie nearer to it than to the old one, and nobody has listened yet (R-20270101-4). Grass and snow have none. `check` flags CLICK on about a third of the takes, half with `foot=paw` (48 kHz): brittle cracks are what it looks for, so listen, then `--waive CLICK`. `foot=paw` is one light contact with nail ticks. Nobody has listened to the paws on any surface, and no recording of a clawed foot was found to check them against: a draft until someone has. Sets of paws on wood or stone often get LEVEL_SPREAD; run `level` on them. For moss, take `foot=paw surface=snow` or a shoe and `edit --op lowpass --hz 1500`.

`modal` is a sum of fixed resonances, so it is right for small hard objects at low level. It cannot make what a large thin plate does when hit hard (a cymbal crash, a gong swell, a sheet-metal thunder roll): energy spreads into higher modes and the pitch glides as it decays (Bilbao, *Numerical Sound Synthesis* sec. 13.2.4). Use a model, a library sound, or `drum kind=cymbal`, whose energy climbs the spectrum for 0.2 s and then darkens (Reid, *Synth Secrets*, Sound on Sound 2002). `drum` has not been in a blind listen; its bell keeps a NOISE_FLOOR or END_SILENCE listen flag from its slow hum. Per-mode decay already falls with frequency in the tables, as in real strings and bars (sec. 7.3).

## Musicwright boundary

Blind listen 2026-11-07, one listener, one seed each, four prompts. SA3 Medium won the single piano note, the timpani hit and the comic pizzicato and slide-whistle sting; ACE-Step 1.5 XL won the three-note brass stinger. Readings had shown ACE filling the length and running hot (true peak up to +2.5 dBTP) with cut ends, so check its output. Line: a melody, key or tempo goes to musicwright; a single instrument hit or a short comic sting stays here on SA3 Medium. The comic result rests on one clip.
