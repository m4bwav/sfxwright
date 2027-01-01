# Research

Findings and sources behind [SKILL.md](SKILL.md). Changes: [CHANGELOG.md](CHANGELOG.md); lessons from use: [LEARNINGS.md](LEARNINGS.md); test runs: [TESTS.md](TESTS.md). Full surveys: `ai-docs/research/` in the repository.

## Search plan

Lists first, keywords second: a new model has a name nobody searches for.

Subject (models and services, rights):

- Hugging Face, the most liked and the newest models for text-to-audio and video-to-audio, also the tags `sound-effects` and `video-to-audio` (the pipeline filter for the second returns nothing); read each card and licence, not the tag
- Stability-AI/stable-audio-3, OpenMOSS/MOSS-TTS, SonyResearch/Woosh, HunyuanVideo-Foley, Lightricks' Foley LoRA (LTX-2.5 support?)
- elevenlabs.io/docs/overview/models, mirelo.ai/blog and /pricing
- stability.ai/community-license-agreement, elevenlabs.io/use-policy, mirelo.ai/terms, partner.steamgames.com/doc/gettingstarted/contentsurvey, itch.io/docs/creators/quality-guidelines, freesound.org/help/faq, AI Act article 50

Tooling (ComfyUI, engines, small synths):

- docs.comfy.org/llms.txt: audio nodes and partner nodes
- create.roblox.com/docs/audio/assets, Godot's AudioStreamRandomizer
- KilledByAPixel/ZzFX, HamSanders/soundbox, GhazaGG/Game-Sound-Effect-for-Claude (a peer skill; its `match.py` fits a patch to a recording: compare it with `fit`)

Practice (sound design):

- arXiv cs.SD and eess.AS: "sound effects", foley, "video-to-audio"
- designingsound.org, asoundeffect.com; the everscout beat `ai-sfx`

Testing (evaluation):

- benchmarks that test one property of a prompt or a room at a time; listening tests and how many people listened; what CLAP scores are used for

Unsettled: quality per job (one listener, one seed), MOSS-SoundEffect v2 against SA3 on more than one take (4 to 4 in eight pairs) and TinyAudio against SA3 by ear, output after crossing the Stability cap, ElevenLabs resale and training data, cleanup artifacts.

Books: Zdanowicz and Bambrick, *The Game Audio Strategy Guide* (Routledge, 2020) for the job-first gate, 3D mono, layer staging, repeated-trigger tests and footstep counts (2026-11-13).

Books: Loy, *Musimathics* vols. 1 and 2 (MIT Press) for the Karplus-Strong `pluck`, the Doppler `whoosh passby` shape and the 30 ms tuned-hit line (2026-11-14). Pitch and Doppler shape are unit-tested; the hit length is a book rule, unverified. Its FM bell was built and dropped: see LEARNINGS.

File-free web route, recorded 2026-11-28, not built (harvestwright: kevintngo-audio https://github.com/kevintngo/lumenwake tier - 2026-11-28): kevintngo/lumenwake (MIT) ships 77 library and generated effects as a parametric "sketch codec". A build tool reduces each sound to key-framed noise band levels, tracked partials and a pitched buzz, written as base-64 text; the game rebuilds the buffers at start, so no audio file is fetched. Its shipped file: about 2.0 KB per second. Our test on ten short sounds, by `compare`'s measure: sketch 21,340 bytes, 3.77 dB band error, envelope r 0.963; Opus 16 kbit/s 25,083 bytes, 1.98 dB, 0.985; Opus 6 kbit/s 10,258 bytes, 5.85 dB, 0.925. Inline in a JavaScript bundle Opus must be base64, so the sketch deflates to about half of Opus 16 at about twice the error. Rule: make the sound by the normal route, then pack it; never design it in code. Inline Opus 16 is the default until a size-limited web game needs the sketch (about 500 lines of analyser and 250 of player to write). Entry test if built: at most 4 dB mean band error and 2.2 KB per second on the same ten inputs, then a blind listen against inline Opus. Nothing was heard.

Verified 2026-12-02 (was an unverified lead of 2026-11-28, from a README in kevintngo/zoom1): VSCO 2 Community Edition (github.com/sgossner/VSCO-2-CE, about 3,000 samples, 3 GB) and the Versilian Community Sample Library (github.com/sgossner/VCSL, over 4,000 samples, 5 GB) both carry the CC0 1.0 Universal text in their LICENSE files; the VCSL README adds "no royalties, no credit, no special terms". WAV at 44.1 kHz 16/24-bit plus SFZ patches. Instrument samples, so a source for tonal hits, stingers and UI tones, not for effects. Row added to rights.md.

Mixer snapshots, recorded 2026-12-02, no code (harvestwright: oni-adaptive-audio, Oxygen Not Included install read at tier A): ONI ships its sounds in FMOD banks split by source category (music, ambiences, environment, buildings, UI, effects) plus a Snapshots bank of 79 KB, data only. An FMOD snapshot is a saved mixer state (duck a bus, filter it, change send levels) switched by game state, so the mix changes without touching any sound file. For a game: one snapshot per state that changes what the player must hear (paused, menu or overlay open, crisis, dialogue), effects and ambience on their own buses so a snapshot can duck one category. Which states ONI uses is unknown. This is a mix-time job for the engine, not something `sfx.py` makes; sfxwright's part is naming each sound's bus (`role`) in the plan so the buses exist.

librosa onset_detect tested 2026-12-04 against sfx_audio.onsets (harvestwright: ap-librosa https://github.com/librosa/librosa, ISC): five synthetic decaying noise hits over a -40 dB floor. Stdlib found 5 of 5, each 8-10 ms early, in 0.006 s; librosa found 6 with one false hit, the true ones 15-30 ms late, 4.6 s on first call (import plus numba JIT). Keep the stdlib onsets.

Percussion, read 2026-12-15 (harvestwright: sos-synth-secrets-percussion, Gordon Reid, *Synth Secrets*, Sound on Sound 2001-2002, the public pages on timpani, bass and snare drums, cymbals, bells, cowbells and claves): a kick's pitch falls with its amplitude, since head tension grows with the square of the displacement; a snare is two short shell tones near 180 and 330 Hz plus noise that grows with the hit; a cymbal's energy moves up the spectrum in the first 0.2 s and the highs then die first; a cowbell is two tones 1:1.44 through a band-pass near 2.6 kHz with a sharp first decay; a bell is stretched partials that beat, an atonal strike and a hum an octave down that lingers. Built as `synth drum`; unheard. Timpani, built 2026-12-21 from the same notes: the kettle's air pulls the radial modes to about 1 : 1.5 : 1.99 : 2.44 over the principal (the 1,1 mode), amplitudes about 5:4:3:1, and the principal dies first, so a long note can end a fifth higher; the strike is a short burst of enharmonic partials (two sawtooths ring-modulated, high-passed above the principal); the air cavity holds the pitch, so a harder hit is only louder. Built as `synth drum --param kind=timpani`; unheard.

Machines, read 2026-12-15 (harvestwright: farnell-designing-sound-machines, the public MIT Press companion pages for Farnell, *Designing Sound*, practicals 20-25): a four-stroke engine fires each cylinder once per two turns, and uneven cylinders make the half-order lope; a jet is inharmonic blade-pass partials scaled by shaft speed over a combustion roar that brightens faster than the speed, with the shaft trailing the throttle. Built as `engine` and `jet`, written fresh; firing rate and spool lag are unit-tested, the sound is unheard. Clock, fan and helicopter are left for a later round.

Robot babble and computer tones, read 2026-12-22 (harvestwright: soundcodex-pd-droid, https://www.youtube.com/watch?v=2JSQqL_Nhd0 and https://www.youtube.com/watch?v=WH876sZ3KGE, Sound Codex's Pure Data tutorials, read from their subtitles; the first credits Farnell, *Designing Sound*). Babble is one sine under a restless clock: each tick draws a pitch, and a coin decides whether to jump or slide to it; the level gets the same treatment, and a voice low-passed near 250 Hz ring-modulates the result so it sounds alive. Computer tones are one ramp sampled each time a faster ramp wraps, so the pattern repeats when the rates divide and creeps when they do not. Ours draws pitch evenly in octaves where the tutorial draws it evenly in Hz, and replaces the microphone with a synthetic buzz, and fits whole steps and whole ramps into the length so the tones loop. Built as `synth droid`; the pitch and timing are tested, nobody has listened yet.

Kitchen foley, read 2026-12-15 (harvestwright: tsugi-procedural-foley, Tsugi's GameSynth blog, a sample-free kitchen scene in two parts, prose only): cloth is narrow noise bands under a slow random level; room tone is a low-passed pink rumble, narrow drifting fan bands and a small hum, a busier fan widening the bands and raising cutoff and hum; a slice is a short saturated crunch, high-passed, the board knock 30 ms later so neither masks, each cut varied about 15%. Built as `cloth`, `roomtone` and `chop`, fresh; movement rate, fan and knock lag are unit-tested, the sound unheard. Untested lead: narrow bell boosts give a hit a material, wood near 100-300 Hz, metal 0.5-5 kHz (`edit --op bell`).

Rolling and scraping, read 2026-12-11 for 0.8.0: the Sound Design Toolkit (Baldan, Delle Monache and Rocchesso, SoftwareX 2017, GPL) lists solid contacts (impact, rolling, scraping, friction, crumpling, breaking), liquids, gases and motors as physical models. Our recipes already covered impact, breaking, bubbles, wind, fire and motors; rolling and scraping were missing. Rolling follows Rath and Rocchesso 2005 (the ball's path is the running maximum of the surface under its contact, plus a rotation wobble); scraping follows van den Doel, Kry and Pai 2001 (a surface profile read at contact speed drives the modes). Built as `synth rolling` and `synth scrape`, unheard. Friction squeal, read 2026-12-11 for 0.10.0: a contact point carries a few modes and is dragged at the bow speed; it sticks while the needed force stays under static friction times the normal force, and slips at a kinetic friction that falls toward its floor as the slip speed rises, which pumps energy into one mode (McIntyre, Schumacher and Woodhouse, JASA 74(5) 1983; Avanzini, Serafin and Rocchesso, IEEE TSAP 13(5) 2005). A smooth tanh friction law was numerically stiff at 4x oversampling and gave noise (flatness 0.2 to 0.7); solving stick exactly each step gave tonal output (flatness 0.09 to 0.36). Built as `synth squeal`, unheard. Crumpling is not built: `shatter` covers the nearest job.

Breaking, swinging and thunder, read 2026-12-11 for 0.7.0. Breaking: Warren and Verbrugge 1984 (J. Exp. Psychol. HPP 10(5), 704-712) found that listeners tell breaking from bouncing by timing alone: several damped pulse trains out of step read as breaking, one train as bouncing, and the noise burst at the start is not needed. Houle and Sethna 1996 (Phys. Rev. E 54, arXiv cond-mat/9512055) measured power-law click energies in crumpling, exponent 1.3 to 1.6 over two decades. Built as `synth shatter`. Swinging: Selfridge, Moffat and Reiss 2017 (Applied Sciences 7(11), 1177, CC BY 3.0) model a swung object as a row of aeolian-tone sources, f = St u / d, lift level rising with u^6, a drag tone at 2f, a wake of brown noise; their listening test rated it as plausible as recordings for most objects, the sword least. Built as `synth swing` with fewer parts (no directivity, no cavity tones). Thunder, not built: in Reiss, Tez and Selfridge (AES 2021) no synthesis model came close to a recording, and in Fineberg, Walters and Reiss (AES 2022, arXiv 2204.08026) the best synthesized thunder scored 6.15 of 10 against 8.17 for a recording, with the Farnell model at 5.04. A procedural thunder would lose to a model or a library sound, so `gen` keeps that job. Both new recipes are unheard.

### R-20270101-1 · 2027-01-01 · Practice: player-performed tunes that set off an effect and become a song
- Finding: in the best-known example the player has five notes (a minor sixth chord and its octave). Tunes are 5 to 8 notes long; six of the twelve are a three-note cell played twice. The five-note limit holds only for the part the player performs. The game then answers with a free phrase, and the song is either orchestrated at once or heard elsewhere as background music. Rising openings get falling answers and the reverse. Pieces that loop end on an open chord; pieces that mark an event stop on a major chord. One of them brings the tune back at half speed in the strings. Two song guides agree note for note on the twelve tunes, and one reports that a player's own tune is refused when it holds one of them, which is the clash `melody --check` looks for.
- Sources: https://danbruno.net/writing/ocarina/ ; https://zeldauniverse.net/features/the-brilliance-of-koji-kondos-sound-design-in-ocarina-of-time/ ; https://playocarina.com/songs/ocarina-of-time/ ; https://gamertagmythras.com/blog/zelda-ocarina-of-time/ocarina-of-time-songs-guide
- Not found: how the original times the hand-over from tune to orchestra, or how its effects are tuned. The timing in `melody` is ours.

### R-20261217-1 · 2026-12-17 · AutoSynth: editable synthesizer programs from audio and text
- Summary: Predicts a synth program (MIDI events, synth parameters, modulation routes) from reference audio, or from text via a text-to-audio model then inversion. Matches sfxwright's procedural recipes: a generated take could be turned into an editable recipe. Check for released code before building.
- Track: subject
- Sources: https://arxiv.org/abs/2610.10774
- Magnitude: minor
- Applied: none

### R-20261217-2 · 2026-12-17 · FoleyForge: instruction-based editing of sound effects
- Summary: Rectified-flow model edits an existing SFX from a free-form instruction while keeping its identity, with loudness, strength and contour controls. Watch for weights; it would fill sfxwright's 'edit a take' gap between DSP and full regeneration.
- Track: subject
- Sources: https://arxiv.org/abs/2611.08695
- Magnitude: minor
- Applied: none

### R-20261219-1 · 2026-12-19 · Synthetic Reference Audio: Generated Sound as an Intermediate Step to Real Library Recordings in Film
- Summary: Pro Tools study with 13 sound designers: AI that only marks where sound is needed kept authorship and pride intact; generated placeholder audio then swapped for library recordings is the use pros accept. For sfxwright: offer spotting and reference-temp modes.
- Track: subject
- Sources: https://arxiv.org/abs/2612.03517
- Magnitude: minor
- Applied: none

### R-20261219-2 · 2026-12-19 · CoTTAGE: An Explainable Judge for Text-to-Audio Generation
- Summary: Reason-then-score judge for text relevance and audio quality that correlates with human ratings and gives grounded explanations. Watch item for sfxwright take scoring.
- Track: subject
- Sources: https://arxiv.org/abs/2611.17644
- Magnitude: minor
- Applied: none

### R-20261220-1 · 2026-12-20 · Sound effect synthesis from language-independent mimicry: a case study on explosion sounds
- Summary: PronounSE learns spectral correspondences between a vocal imitation and a target sound effect, so the output follows the mimicry's nuances. For sfxwright: vocal sketching as a control input.
- Track: subject
- Sources: https://doi.org/10.1108/atsip-02-2026-0010
- Magnitude: minor
- Applied: none

### R-20261222-1 · 2026-12-22 · Models: an open one without a revenue limit, and what the services changed
- Summary: MOSS-SoundEffect v2 (Apache-2.0, 1.3B, 48 kHz, up to 30 s; released 2026-05-25) had been missed since the first survey, because the watch list named repositories and nobody read the list of models per task. TinyAudio (MIT, 87M). Mirelo SFX 2.1 (2026-12-15) makes stereo. ElevenLabs v3 is the default of ComfyUI's partner node; the API still defaults to v2, which ends on 2027-03-01. Stable Audio 3, Woosh and HunyuanVideo-Foley: no new weights since November.
- Track: subject, tooling
- Sources: https://huggingface.co/OpenMOSS-Team/MOSS-SoundEffect-v2.0, https://github.com/OpenMOSS/MOSS-TTS/tree/main/moss_soundeffect_v2, https://github.com/pwilkin/openmoss, https://github.com/richservo/comfyui-moss-tts, https://huggingface.co/junxiliu/TinyAudio, https://arxiv.org/abs/2609.31525, https://mirelo.ai/blog/mirelo-sfx-2-1-runway, https://mirelo.ai/pricing, https://docs.comfy.org/built-in-nodes/ElevenLabsTextToSoundEffects.md, https://docs.comfy.org/built-in-nodes/MireloVideoToSFX.md, https://elevenlabs.io/docs/overview/models.md, https://github.com/KilledByAPixel/ZzFX/commit/7e0cd48da2c1cb6b16b4a7ad7e87bf3f0cf321b8
- Magnitude: 0.6
- Applied: references/routes.md, licence names in `sfx.py`. No new model was run.

### R-20261222-2 · 2026-12-22 · Sound for a silent video, locally: an official LoRA
- Summary: Lightricks publishes a Foley LoRA for LTX-2.3 that keeps the picture fixed and generates only the sound; LTX-2.5 support is announced, not validated. The LTX-2 licence is free below USD 10M yearly revenue. PrismAudio and Foley-Omni are tagged MIT and are not free for commercial use.
- Track: subject
- Sources: https://docs.ltx.io/open-source-model/feature-guides/audio/video-to-audio-foley, https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2, https://huggingface.co/FunAudioLLM/PrismAudio, https://huggingface.co/CocoBro/Foley-Omni, https://github.com/hkchengrex/MMAudio#license
- Magnitude: 0.4
- Applied: references/routes.md, references/rights.md

### R-20261222-3 · 2026-12-22 · What a prompt can and cannot order
- Summary: GASA tests 25 properties one by one on eleven models, Stable Audio 3 among them: change is rendered, fixed values mostly are not, and models leave out one of two sounds that should overlap. RoomSFX: sources made apart, with one room response per place, beat models that bake everything into one track. StemCue: the time of each stem has to come from the editor. AcoustiTrace (abstract only) finds that good models still break simple acoustics.
- Track: practice, testing
- Sources: https://arxiv.org/abs/2612.04530, https://arxiv.org/abs/2612.09564, https://arxiv.org/abs/2612.17710, https://arxiv.org/abs/2608.02035
- Magnitude: 0.5
- Applied: references/routes.md (table of what is heard), references/plan.md

### R-20261222-4 · 2026-12-22 · Stores, libraries and the EU
- Summary: Steam's wording is unchanged. itch.io says it strictly enforces the AI tag on game asset and soundtrack pages and may delist a page without it. Freesound's panel for AI preferences (July 2026) concerns training, not use. AI Act article 50(2): makers of generative systems mark audio in a machine-readable way since 2026-08-02, older systems since 2026-12-02 (article 111).
- Track: subject
- Sources: https://partner.steamgames.com/doc/gettingstarted/contentsurvey, https://itch.io/docs/creators/quality-guidelines, https://freesound.org/help/faq/, https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50, https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-111
- Magnitude: 0.3
- Applied: references/rights.md

### R-20261222-5 · 2026-12-22 · What MOSS-SoundEffect v2 costs in time
- Summary: First run here, on eight prompts of the November comparison (1 to 12 s long), one seed each, with the card's settings (100 steps, CFG 4). The six timed sounds took 697 to 760 s each, whatever their length, because the model always renders 30 s; about 8 GB of GPU memory. SA3 Medium made 36 takes from the same list within 37 s in November (file times). Two more sounds were made without a recorded time.
- Track: tooling, testing
- Sources: own measurement with https://github.com/pwilkin/openmoss (Windows build, Vulkan, a 16 GB consumer card) and its BF16 GGUF; the PyTorch code was not timed
- Magnitude: 0.3
- Applied: references/routes.md. Which one sounds better: R-20270101-3.

### R-20261223-1 · 2026-12-23 · Starting Stable Audio 3 from a sound
- Summary: Pons lists fourteen uses people found for Stable Audio 3, mostly as short posts. Two were tried here. Parviainen's painted sounds (strokes of band-passed noise as the start of a take) hold: on Medium the takes kept the sketch's hits, order, swell and pitch slide up to a noise level of about 0.7; of these the words alone, spelled out, gave only the slide; near 0.85 the sketch is gone. His loop variations (no prompt, noise level 0.5, new seeds) hold in part: on one-shots a take varied with its own prompt stayed nearer to the original than one varied without a prompt. Unseen cases kept for the end (a walk with uneven steps, two procedural sounds, two new prompts) agreed. Judged by readings and spectrograms; nobody has listened.
- Also: ComfyUI's KSampler cuts `denoise` out of a schedule of int(steps / denoise) steps and Stable Audio 3 has a shift of 2, so 0.5 is a noise level of 0.67, and with 8 steps every value from 0.89 is pure noise. The encoder refuses mono, cuts a length that is not whole frames of 4,096 samples at both ends, half each (so a take would start early), and a very quiet source is not followed. ComfyUI has no node that gives this model the kept part of a sound for inpainting, so the post's silence trick for covers needs stable-audio-tools.
- Not tried: LoRA training on one's own sounds, mood directions inside the model (Camporese, layer 11), a real mouth recording as the sketch.
- Track: practice, tooling
- Sources: https://artintech.substack.com/p/14-unconventional-uses-of-stable (Jordi Pons, 2026-05-27), https://x.com/teropa/status/2058195868541427717 and https://x.com/teropa/status/2058884441905201358 (Tero Parviainen, as quoted there), https://github.com/Stability-AI/stable-audio-tools at 3241adb (sampling.py: `init_noise_level`), https://github.com/comfyanonymous/ComfyUI (samplers.py, model_base.py, nodes_audio.py)
- Magnitude: 0.5
- Applied: `gen --from`, references/routes.md, references/edit.md

### R-20261225-1 · 2026-12-25 · What steps in dry leaves measure like
- Summary: 1,208 single steps cut from six field recordings of people in leaves. Median per recording: 7 to 12 short cracks a second (9 dB over the 21 ms around them), peak to RMS 10 to 11.4 dB in 10 ms, 0.29 to 0.42 s within 15 dB of the loudest 20 ms. The centroid runs from 2.1 to 6.5 kHz between recordings, so it shows the microphone more than the ground. Steps from `footstep`, laid over the same noise bed and cut the same way, had no cracks on any of the six older surfaces.
- Result: `surface=leaves` was set on two recordings (58485, 16907). Three others (63152, 29321, 15215) set nothing, but the summary figures of the first two had been seen before the last tuning round, so only 15215 is wholly unseen. On these three the distance over crack rate, crest, length and flutter, in units of each recording's own spread, is 0.76 to 0.86 for leaves and 1.24 to 1.29 for grass, the nearest older surface (three seeds). A retuned table entry of the older recipe reaches 0.85 to 0.90. On the band-shape print of `find` leaves is worse than grass on two of the three (8.1 to 8.3 against 7.4 to 7.5, 9.3 to 9.6 against 9.1 to 9.2) and no better on the third (6.6 to 6.9 against 6.5 to 6.7).
- Limit: the measure shows crackle, not leaves as such. In a second measure of texture, written apart from the first, leaves also came nearer to two recordings of real gravel (0.64 and 1.17) than `surface=gravel` does (0.95 and 1.81).
- Level: the loudest crack set the peak of a take, so sets of six lay 3.5 dB apart in RMS (median, up to 7). With peaks held to 18 dB over the RMS, 478 of 480 sets of six (walk, run, sneak, paw, weight 0 and 2) pass `set`; the other two are at weight 0. Before that the distance above was 0.70 to 0.82, and the print 7.9, 9.2 and 6.5.
- Also: two gravel recordings have 11 and 29 cracks a second, `surface=gravel` has none.
- Not found: a free recording of a clawed foot or of steps on moss.
- Track: practice, testing
- Sources, all from radio aporee on archive.org, marked public domain there: https://archive.org/details/aporee_58485_67109, https://archive.org/details/aporee_16907_19692, https://archive.org/details/aporee_63152_72660, https://archive.org/details/aporee_29321_33742, https://archive.org/details/aporee_15215_17748, https://archive.org/details/aporee_14926_17397; gravel: https://archive.org/details/aporee_26730_30835, https://archive.org/details/aporee_59302_68062
- Magnitude: 0.3
- Applied: `synth footstep`, references/routes.md

### R-20270101-2 · 2027-01-01 · What squeaking hinges and brakes measure like
- Summary: Read from CC0 recordings of two film libraries. Four doors: voiced runs of 0.06 to 1.8 s, slip rate about 90 to 3,300 a second, sliding at a median 1.3 octaves a second with jumps to half or double, period jitter about 0.4 %, many harmonics below 1 kHz and few above, gaps with single ticks. Cars: one or two cries of 0.25 to 0.8 s at 2.1 to 2.6 kHz (one at 1.5 to 1.7), second harmonic 20 to 40 dB down, level wandering by 4 to 6 dB, over the noise of the car. The old recipe held one pitch for the whole file, with a tenth of the jitter.
- Result: mean distance over seven figures, in units of the recordings' spread. Tuning recordings: hinge 1.75 to 0.92, brake 1.85 to 0.54 (seeds 1 to 4). Recordings fetched after tuning, seeds 7 to 9: hinge 2.93 to 1.17, brake 4.99 to 4.35. Two recordings had no tone the tracker could read. So the hinge holds on unseen doors; the brake hardly does, because those squeaks are shorter (about 0.1 s) and noisier.
- Limit: the figures describe pitch, level and harmonics, not whether it sounds like a door. Nobody has listened yet. No open recording of a rubbed glass was found ("Wine glass" on Commons is a glass being filled), so that kind is from physics alone.
- Also: a real door squeak flags CLICK (23.5). On the brake the flagged samples are smoother than those around them.
- Track: practice, testing
- Sources, all CC0 on archive.org: https://archive.org/details/Red_Library_Creaks, https://archive.org/details/Red_Library_Doors, https://archive.org/details/GOLD_TAPE_31_Doors, https://archive.org/details/SSE_Library_DOORS, https://archive.org/details/GOLD_TAPE_13_13.1_Cars, https://archive.org/details/Red_Library_Cars_1, https://archive.org/details/Red_Library_Cars_2, https://archive.org/details/SSE_Library_VEHICLES
- Magnitude: 0.3
- Applied: `synth squeal` (sfx_squeal.py), references/routes.md

### R-20270101-3 · 2027-01-01 · MOSS-SoundEffect v2 against Stable Audio 3 Medium by ear
- Summary: One listener, eight blind pairs of the November prompts, same loudness, random sides, first take of each. 4 to 4. MOSS: crate, button, truck, spell. SA3 Medium: swords, footstep, wind, beast. The rule set beforehand was that MOSS must clearly win to be worth 12 minutes a sound. It did not, so the default stays.
- Limit: one take per side and one listener; a split like this says nothing about which is better per kind of sound.
- Track: testing
- Magnitude: 0.2
- Applied: references/routes.md

### R-20270101-4 · 2027-01-01 · What steps on gravel measure like
- Summary: Single steps cut from five public-domain field recordings. Median per recording: 4 to 23 short cracks a second (7 dB over the 21 ms around them), crest 8 to 11 dB in 10 ms, 0.3 to 0.6 s within 15 dB of the loudest 20 ms; the centroid runs from 0.7 to 8.3 kHz, so it shows the microphone. The old `surface=gravel` had no cracks and lasted 0.27 s.
- Result: mean distance over cracks, crest, length and flutter in fixed units. Two recordings to tune on: 1.73 and 1.92 before, 0.46 and 0.57 now. Three never used for tuning: 2.94, 2.26 and 1.98 before, 1.90, 1.59 and 1.10 now. Real wet or coarse gravel cracks two to three times as often as the recipe.
- Limit: nobody has listened. Paws on gravel keep the older recipe.
- Track: practice, testing
- Sources, radio aporee on archive.org, marked public domain there: tuning https://archive.org/details/aporee_26730_30835, https://archive.org/details/aporee_71445_83354; unseen https://archive.org/details/aporee_59302_68062, https://archive.org/details/aporee_72033_84124, https://archive.org/details/aporee_33848_38939
- Magnitude: 0.2
- Applied: `synth footstep`, references/routes.md

### R-20270101-5 · 2027-01-01 · Refresh: little changed since 2026-12-22
- Summary: No new weights for the models named here. Corrected: two community packs load MOSS-SoundEffect v2 in ComfyUI since September and November; we said there was none. Its 12 minutes a sound may be our setup: a port for an AMD chip reports 14 s for 5 s of sound at 50 steps, without saying whether it renders the full 30 s. Mirelo's terms (dated 2026-12-25) forbid removing its marks on purpose and ask free users for a credit. New and small: OptimAI-Sound-Edge (Apache-2.0, in a browser), SFX-Forge-78M (MIT, at most 4 s).
- Still holds: ElevenLabs v2 ends 2027-03-01; the Foley LoRA is not validated on LTX-2.5; Stability, LTX, HunyuanVideo-Foley, Woosh, Steam, itch.io and EU lines.
- Not read: the last commits of Stable Audio 3, Woosh and HunyuanVideo-Foley (GitHub bars those pages for robots).
- Track: tooling, subject
- Sources: https://github.com/HuizhiXu/comfyui-moss-soundeffect-v2, https://github.com/Linchwe/ComfyUI-MOSS-SFX, https://huggingface.co/peonist-ai/moss-soundeffect-v2-loom, https://mirelo.ai/terms, https://huggingface.co/optimainetwork/OptimAI-Sound-Edge, https://huggingface.co/aretaic/SFX-Forge-78M-DiT, https://huggingface.co/amd/FoleyStream, https://elevenlabs.io/docs/overview/models.md, https://docs.ltx.io/open-source-model/feature-guides/audio/video-to-audio-foley
- Magnitude: 0.35
- Applied: references/routes.md, references/rights.md
