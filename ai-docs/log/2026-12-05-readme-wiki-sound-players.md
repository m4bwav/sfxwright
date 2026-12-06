# 2026-12-05 README and wiki sound players

Added a "Hear it" section with four inline players (explosion, fire, sea, retro from `sfx.py synth --seed 7`) to README.md (PR #59) and wiki Home.md.

How, for next time:
- GitHub only shows a player for `https://github.com/user-attachments/assets/<uuid>` URLs on a line of their own. A committed .mp4 is only a link.
- MP4 = still logo over an ffmpeg `showwavespic` waveform, H.264 yuv420p + AAC, `apad=pad_dur=0.7`, `-shortest`.
- Upload route that works for an agent: the wiki page editor (`/wiki/_new`) has a real file input (`#wiki-fileupload`, accepts .mp4); Claude in Chrome `file_upload` on its file-input ref, then read the textarea for the URLs. Leave the page without saving. The new-issue form has no file input (it is created on click and opens a native picker).
- Parallel uploads can come back in any order: match each URL by loading it in a `<video>` in the page and reading `duration`. curl gets a 9-byte answer without a session.
- Synth sounds were chosen because they carry no licence question; lab audio stays out of the public repo.
