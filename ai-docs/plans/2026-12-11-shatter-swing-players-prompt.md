# Add the shatter and swing players to the README and the wiki

For a session on a PC that has ffmpeg, the `sfxwright` clone, the wiki clone `sfxwright.wiki` beside it, and a browser signed in to GitHub (Claude in Chrome). The session that built 0.7.0 had no signed-in browser, so it could not upload the two videos. Read `ai-docs/log/2026-12-05-readme-wiki-sound-players.md` first: it says how the four existing players were made.

## State when this was written

- Branch `synth-shatter-swing` holds 0.7.0: `synth shatter` and `synth swing`, tests, changelog. A pull request for it is open against `main`.
- Nobody has heard either sound. The numbers pass; ears have not judged them.
- The wiki describes 0.1.28. Bringing the whole wiki to 0.7.0 is a separate job. Do not start it here.

## Steps

1. `git -C sfxwright fetch origin`. Find out whether the pull request for `synth-shatter-swing` is merged. Work in a worktree: at `origin/synth-shatter-swing` while it is open, at `origin/main` once it is merged.
2. Run `python -m unittest discover -s tests` and `python scripts/budget.py`. All tests should pass here. (Where 0.7.0 was built, two `convolve` tests failed on untouched `main` as well, because that ffmpeg had no `irnorm` option for `afir`.) Stop and report if anything fails.
3. Render both sounds into a scratch folder outside the repository:
   - `python skills/sfxwright/scripts/sfx.py synth shatter --seed 7 --out shatter.wav`
   - `python skills/sfxwright/scripts/sfx.py synth swing --seed 7 --param thickness=0.006 --out swing.wav`
   - `python skills/sfxwright/scripts/sfx.py check shatter.wav swing.wav` should flag nothing. Expected lengths: about 0.78 s and 0.35 s.
4. Ask the owner to play both WAV files before anything is uploaded. If they say one does not sound like breaking glass or a sword swing, leave that one out, write what they heard as a lesson in `skills/sfxwright/LEARNINGS.md`, and go on with the other. If both fail, stop after the lesson.
5. Make one MP4 per sound the way the log describes: the logo `.github/images/logo.png` beside an ffmpeg `showwavespic` waveform, H.264 yuv420p and AAC, 0.7 s of padding at the end. Match the look of the four existing players. If the earlier command is not at hand, this one works (give `-t` the sound's length plus 0.7; without `-t` the still picture never ends):
   `ffmpeg -y -i shatter.wav -loop 1 -t 1.48 -i logo.png -filter_complex "[0:a]aformat=channel_layouts=mono,showwavespic=s=880x320:colors=#f2b84b[w];[1:v]scale=300:300[l];color=c=#14161c:s=1280x400:d=1.48[bg];[bg][l]overlay=40:50[b1];[b1][w]overlay=370:40,format=yuv420p[v];[0:a]apad=pad_dur=0.7[a]" -map "[v]" -map "[a]" -t 1.48 -c:v libx264 -tune stillimage -r 25 -c:a aac -b:a 160k -movflags +faststart shatter.mp4`
6. Upload both MP4 files through the wiki page editor (`/wiki/_new`, file input `#wiki-fileupload`), read the two `https://github.com/user-attachments/assets/...` addresses from the text area, and match each address to its sound by duration. Leave the editor without saving.
7. README, section "Hear it": change "Four sounds" to the new count and add after the retro blip, each address on a line of its own:
   - `**Breaking glass**: \`sfx.py synth shatter --seed 7\``
   - `**Sword swing**: \`sfx.py synth swing --seed 7 --param thickness=0.006\``
   While the pull request is open, commit this to `synth-shatter-swing` and push. If it is already merged, use a new branch `readme-shatter-swing-players` and open a pull request.
8. Wiki. Only after 0.7.0 is on `main`, and only after the owner says yes at the keyboard to the diff:
   - `Home.md`, section "Hear it": the same two entries and the new count.
   - `Routes-and-Synth-Recipes.md`, recipe table, after the `ir` row:
     - `| \`shatter\` | \`material\` glass (as \`modal\`), \`size\` 1 (0.3-3, bigger is lower and slower), \`pieces\` 12 (1-60; 1 is one object bouncing), \`burst\` 1 (0-1, the rupture noise; 0.7.0) |`
     - `| \`swing\` | \`seconds\` 0.45, \`speed\` 30 (m/s at the tip), \`thickness\` 0.008 (m, sets the whistle pitch), \`length\` 0.9 (m), \`wake\` 0.2 (0-1, the rush; 0.7.0) |`
   - Run the wiki check as `ai-docs/HANDOFF.md` says under "Wiki upkeep", with `SFX_REPO` pointing at the worktree. Show the owner the diff, then push the wiki.
9. Write one event file in `ai-docs/log/` and take the players line out of "Owed" in `ai-docs/HANDOFF.md`. The blind listen against a model take stays owed.

## Rules

`AGENTS.md` holds them. The ones that matter most here: the repository and the wiki are public, so no private names, hostnames, paths or lab audio; only sounds from `sfx.py synth` go in the players; plain short sentences, no em dashes; no AI attribution in commits, pull requests or pages. Pushing the wiki and merging are the owner's to approve.

## Finish

Say which players went up, where the README change is, whether the wiki was pushed, and what the listener said about how the two sounds sound.
