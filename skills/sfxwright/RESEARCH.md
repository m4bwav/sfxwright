# Research

Full surveys: `ai-docs/research/` in the repository. Search plan for refresh:

- Releases: Stability-AI/stable-audio-3, Comfy-Org/workflow_templates, comfyanonymous/ComfyUI, SonyResearch/Woosh, xiaomi-research/controlfoley, phazei/ComfyUI-HunyuanVideo-Foley, elevenlabs/skills, kanaworksai-hue/audio-studio-mcp, HamSanders/soundbox.
- Pages: stability.ai/community-license-agreement, elevenlabs.io/docs/overview/capabilities/sound-effects, elevenlabs.io/use-policy, mirelo.ai/blog, partner.steamgames.com/doc/gettingstarted/contentsurvey, itch.io/docs/creators/quality-guidelines, freesound.org/help/faq.
- Beat: `ai-sfx`.

Books: Zdanowicz and Bambrick, *The Game Audio Strategy Guide* (Routledge, 2020) for the job-first gate, 3D mono, layer staging, repeated-trigger tests and footstep counts (2026-11-13).

Books: Loy, *Musimathics* vols. 1 and 2 (MIT Press) for the Karplus-Strong `pluck`, the Doppler `whoosh passby` shape and the 30 ms tuned-hit line (2026-11-14). Pitch and Doppler shape are unit-tested; the hit length is a book rule, unverified. Its FM bell was built and dropped: see LEARNINGS.

Unsettled: quality per job, output after crossing the Stability cap, ElevenLabs resale and training data, watermarks on open models, cleanup artifacts.

File-free web route, recorded 2026-11-28, not built (harvestwright: kevintngo-audio https://github.com/kevintngo/lumenwake tier - 2026-11-28): kevintngo/lumenwake (MIT) ships 77 library and generated effects as a parametric "sketch codec". A build tool reduces each sound to key-framed noise band levels, tracked partials and a pitched buzz, written as base-64 text; the game rebuilds the buffers at start, so no audio file is fetched. Its shipped file: about 2.0 KB per second. Our test on ten short sounds, by `compare`'s measure: sketch 21,340 bytes, 3.77 dB band error, envelope r 0.963; Opus 16 kbit/s 25,083 bytes, 1.98 dB, 0.985; Opus 6 kbit/s 10,258 bytes, 5.85 dB, 0.925. Inline in a JavaScript bundle Opus must be base64, so the sketch deflates to about half of Opus 16 at about twice the error. Rule: make the sound by the normal route, then pack it; never design it in code. Inline Opus 16 is the default until a size-limited web game needs the sketch (about 500 lines of analyser and 250 of player to write). Entry test if built: at most 4 dB mean band error and 2.2 KB per second on the same ten inputs, then a blind listen against inline Opus. Nothing was heard.

Unverified lead, 2026-11-28: one source (a README in the same author's zoom1) names VSCO 2 Community Edition and the Versilian Community Sample Library (VCSL) as CC0 instrument sample sets. Licence not checked; verify at the source before any use.
