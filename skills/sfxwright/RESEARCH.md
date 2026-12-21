# Research

Full surveys: `ai-docs/research/` in the repository. Search plan for refresh:

- Releases: Stability-AI/stable-audio-3, Comfy-Org/workflow_templates, comfyanonymous/ComfyUI, SonyResearch/Woosh, xiaomi-research/controlfoley, phazei/ComfyUI-HunyuanVideo-Foley, elevenlabs/skills, kanaworksai-hue/audio-studio-mcp, HamSanders/soundbox.
- Pages: stability.ai/community-license-agreement, elevenlabs.io/docs/overview/capabilities/sound-effects, elevenlabs.io/use-policy, mirelo.ai/blog, partner.steamgames.com/doc/gettingstarted/contentsurvey, itch.io/docs/creators/quality-guidelines, freesound.org/help/faq.
- Beat: `ai-sfx`.

Books: Zdanowicz and Bambrick, *The Game Audio Strategy Guide* (Routledge, 2020) for the job-first gate, 3D mono, layer staging, repeated-trigger tests and footstep counts (2026-11-13).

Books: Loy, *Musimathics* vols. 1 and 2 (MIT Press) for the Karplus-Strong `pluck`, the Doppler `whoosh passby` shape and the 30 ms tuned-hit line (2026-11-14). Pitch and Doppler shape are unit-tested; the hit length is a book rule, unverified. Its FM bell was built and dropped: see LEARNINGS.

Unsettled: quality per job, output after crossing the Stability cap, ElevenLabs resale and training data, watermarks on open models, cleanup artifacts.

File-free web route, recorded 2026-11-28, not built (harvestwright: kevintngo-audio https://github.com/kevintngo/lumenwake tier - 2026-11-28): kevintngo/lumenwake (MIT) ships 77 library and generated effects as a parametric "sketch codec". A build tool reduces each sound to key-framed noise band levels, tracked partials and a pitched buzz, written as base-64 text; the game rebuilds the buffers at start, so no audio file is fetched. Its shipped file: about 2.0 KB per second. Our test on ten short sounds, by `compare`'s measure: sketch 21,340 bytes, 3.77 dB band error, envelope r 0.963; Opus 16 kbit/s 25,083 bytes, 1.98 dB, 0.985; Opus 6 kbit/s 10,258 bytes, 5.85 dB, 0.925. Inline in a JavaScript bundle Opus must be base64, so the sketch deflates to about half of Opus 16 at about twice the error. Rule: make the sound by the normal route, then pack it; never design it in code. Inline Opus 16 is the default until a size-limited web game needs the sketch (about 500 lines of analyser and 250 of player to write). Entry test if built: at most 4 dB mean band error and 2.2 KB per second on the same ten inputs, then a blind listen against inline Opus. Nothing was heard.

Verified 2026-12-02 (was an unverified lead of 2026-11-28, from a README in kevintngo/zoom1): VSCO 2 Community Edition (github.com/sgossner/VSCO-2-CE, about 3,000 samples, 3 GB) and the Versilian Community Sample Library (github.com/sgossner/VCSL, over 4,000 samples, 5 GB) both carry the CC0 1.0 Universal text in their LICENSE files; the VCSL README adds "no royalties, no credit, no special terms". WAV at 44.1 kHz 16/24-bit plus SFZ patches. Instrument samples, so a source for tonal hits, stingers and UI tones, not for effects. Row added to rights.md.

Mixer snapshots, recorded 2026-12-02, no code (harvestwright: oni-adaptive-audio, Oxygen Not Included install read at tier A): ONI ships its sounds in FMOD banks split by source category (music, ambiences, environment, buildings, UI, effects) plus a Snapshots bank of 79 KB, data only. An FMOD snapshot is a saved mixer state (duck a bus, filter it, change send levels) switched by game state, so the mix changes without touching any sound file. For a game: one snapshot per state that changes what the player must hear (paused, menu or overlay open, crisis, dialogue), effects and ambience on their own buses so a snapshot can duck one category. Which states ONI uses is unknown. This is a mix-time job for the engine, not something `sfx.py` makes; sfxwright's part is naming each sound's bus (`role`) in the plan so the buses exist.

librosa onset_detect tested 2026-12-04 against sfx_audio.onsets (harvestwright: ap-librosa https://github.com/librosa/librosa, ISC): five synthetic decaying noise hits over a -40 dB floor. Stdlib found 5 of 5, each 8-10 ms early, in 0.006 s; librosa found 6 with one false hit, the true ones 15-30 ms late, 4.6 s on first call (import plus numba JIT). Keep the stdlib onsets.

Percussion, read 2026-12-15 (harvestwright: sos-synth-secrets-percussion, Gordon Reid, *Synth Secrets*, Sound on Sound 2001-2002, the public pages on timpani, bass and snare drums, cymbals, bells, cowbells and claves): a kick's pitch falls with its amplitude, since head tension grows with the square of the displacement; a snare is two short shell tones near 180 and 330 Hz plus noise that grows with the hit; a cymbal's energy moves up the spectrum in the first 0.2 s and the highs then die first; a cowbell is two tones 1:1.44 through a band-pass near 2.6 kHz with a sharp first decay; a bell is stretched partials that beat, an atonal strike and a hum an octave down that lingers. Built as `synth drum`; unheard. Timpani, built 2026-12-21 from the same notes: the kettle's air pulls the radial modes to about 1 : 1.5 : 1.99 : 2.44 over the principal (the 1,1 mode), amplitudes about 5:4:3:1, and the principal dies first, so a long note can end a fifth higher; the strike is a short burst of enharmonic partials (two sawtooths ring-modulated, high-passed above the principal); the air cavity holds the pitch, so a harder hit is only louder. Built as `synth drum --param kind=timpani`; unheard.

Machines, read 2026-12-15 (harvestwright: farnell-designing-sound-machines, the public MIT Press companion pages for Farnell, *Designing Sound*, practicals 20-25): a four-stroke engine fires each cylinder once per two turns, and uneven cylinders make the half-order lope; a jet is inharmonic blade-pass partials scaled by shaft speed over a combustion roar that brightens faster than the speed, with the shaft trailing the throttle. Built as `engine` and `jet`, written fresh; firing rate and spool lag are unit-tested, the sound is unheard. Clock, fan and helicopter are left for a later round.

Kitchen foley, read 2026-12-15 (harvestwright: tsugi-procedural-foley, Tsugi's GameSynth blog, a sample-free kitchen scene in two parts, prose only): cloth is narrow noise bands under a slow random level; room tone is a low-passed pink rumble, narrow drifting fan bands and a small hum, a busier fan widening the bands and raising cutoff and hum; a slice is a short saturated crunch, high-passed, the board knock 30 ms later so neither masks, each cut varied about 15%. Built as `cloth`, `roomtone` and `chop`, fresh; movement rate, fan and knock lag are unit-tested, the sound unheard. Untested lead: narrow bell boosts give a hit a material, wood near 100-300 Hz, metal 0.5-5 kHz (`edit --op bell`).

Rolling and scraping, read 2026-12-11 for 0.8.0: the Sound Design Toolkit (Baldan, Delle Monache and Rocchesso, SoftwareX 2017, GPL) lists solid contacts (impact, rolling, scraping, friction, crumpling, breaking), liquids, gases and motors as physical models. Our recipes already covered impact, breaking, bubbles, wind, fire and motors; rolling and scraping were missing. Rolling follows Rath and Rocchesso 2005 (the ball's path is the running maximum of the surface under its contact, plus a rotation wobble); scraping follows van den Doel, Kry and Pai 2001 (a surface profile read at contact speed drives the modes). Built as `synth rolling` and `synth scrape`, unheard. Friction squeal, read 2026-12-11 for 0.10.0: a contact point carries a few modes and is dragged at the bow speed; it sticks while the needed force stays under static friction times the normal force, and slips at a kinetic friction that falls toward its floor as the slip speed rises, which pumps energy into one mode (McIntyre, Schumacher and Woodhouse, JASA 74(5) 1983; Avanzini, Serafin and Rocchesso, IEEE TSAP 13(5) 2005). A smooth tanh friction law was numerically stiff at 4x oversampling and gave noise (flatness 0.2 to 0.7); solving stick exactly each step gave tonal output (flatness 0.09 to 0.36). Built as `synth squeal`, unheard. Crumpling is not built: `shatter` covers the nearest job.

Breaking, swinging and thunder, read 2026-12-11 for 0.7.0. Breaking: Warren and Verbrugge 1984 (J. Exp. Psychol. HPP 10(5), 704-712) found that listeners tell breaking from bouncing by timing alone: several damped pulse trains out of step read as breaking, one train as bouncing, and the noise burst at the start is not needed. Houle and Sethna 1996 (Phys. Rev. E 54, arXiv cond-mat/9512055) measured power-law click energies in crumpling, exponent 1.3 to 1.6 over two decades. Built as `synth shatter`. Swinging: Selfridge, Moffat and Reiss 2017 (Applied Sciences 7(11), 1177, CC BY 3.0) model a swung object as a row of aeolian-tone sources, f = St u / d, lift level rising with u^6, a drag tone at 2f, a wake of brown noise; their listening test rated it as plausible as recordings for most objects, the sword least. Built as `synth swing` with fewer parts (no directivity, no cavity tones). Thunder, not built: in Reiss, Tez and Selfridge (AES 2021) no synthesis model came close to a recording, and in Fineberg, Walters and Reiss (AES 2022, arXiv 2204.08026) the best synthesized thunder scored 6.15 of 10 against 8.17 for a recording, with the Farnell model at 5.04. A procedural thunder would lose to a model or a library sound, so `gen` keeps that job. Both new recipes are unheard.

### R-20261217-1 · 2026-12-17 · AutoSynth: editable synthesizer programs from audio and text
- Summary: Predicts a synth program (MIDI events, synth parameters, modulation routes) from reference audio, or from text via a text-to-audio model then inversion. Matches sfxwright's procedural recipes: a generated take could be turned into an editable recipe. Check for released code before building.
- Track: subject
- Sources: https://arxiv.org/abs/2610.10774
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-keepers.json)

### R-20261217-2 · 2026-12-17 · FoleyForge: instruction-based editing of sound effects
- Summary: Rectified-flow model edits an existing SFX from a free-form instruction while keeping its identity, with loudness, strength and contour controls. Watch for weights; it would fill sfxwright's 'edit a take' gap between DSP and full regeneration.
- Track: subject
- Sources: https://arxiv.org/abs/2611.08695
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-keepers.json)

### R-20261219-1 · 2026-12-19 · Synthetic Reference Audio: Generated Sound as an Intermediate Step to Real Library Recordings in Film
- Summary: Pro Tools study with 13 sound designers: AI that only marks where sound is needed kept authorship and pride intact; generated placeholder audio then swapped for library recordings is the use pros accept. For sfxwright: offer spotting and reference-temp modes.
- Track: subject
- Sources: https://arxiv.org/abs/2612.03517
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b2-keepers.json)

### R-20261219-2 · 2026-12-19 · CoTTAGE: An Explainable Judge for Text-to-Audio Generation
- Summary: Reason-then-score judge for text relevance and audio quality that correlates with human ratings and gives grounded explanations. Watch item for sfxwright take scoring.
- Track: subject
- Sources: https://arxiv.org/abs/2611.17644
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b2-keepers.json)

### R-20261220-1 · 2026-12-20 · Sound effect synthesis from language-independent mimicry: a case study on explosion sounds
- Summary: PronounSE learns spectral correspondences between a vocal imitation and a target sound effect, so the output follows the mimicry's nuances. For sfxwright: vocal sketching as a control input.
- Track: subject
- Sources: https://doi.org/10.1108/atsip-02-2026-0010
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b3-keepers.json)
