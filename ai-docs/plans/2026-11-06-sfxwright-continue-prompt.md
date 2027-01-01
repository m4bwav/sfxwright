# Continue sfxwright

Start in the folder that holds the plugin clones. This prompt does not change between sessions; state lives in `sfxwright/ai-docs/HANDOFF.md`.

## Load state

Read `sfxwright/ai-docs/HANDOFF.md`, the newest files in `ai-docs/log/`, `ai-docs/decisions/`, both surveys in `ai-docs/research/`, and the brief at `prompts/2026-11-06-sfxwright-plugin-kickoff.md` (success measures, integration list, stop points). Read `voicewright` as the model for shape and for "when installed" notes, and musicwright `mw.py` before writing any audio check. Use `evergreen-new` for units, `evergreen-test` for evals, `wikiwright` for the wiki, and comfyui-gen rules for hosts.

## Check every session

- New books: check the books folder the owner names for this session (or the git-ignored local file ai-docs/books/local-paths.md, if present) against `books/sfx-wanted-books.md` by title. Distill any new or approved one by `books/plugin-learnings/INDEX.md`. Never look for or download copies.
- Answers: `python askwright/skills/askwright/scripts/ask.py sweep` first; it also finds answered pages that HANDOFF.md does not name (one waited nine days). Act on those whose project is sfxwright, then `consume` them. Open pages: `ask.py read <page>`; if down, `serve --detach`.
- New `ai-sfx` beat leads: `python everscout/scripts/everscout.py leads --beat ai-sfx --since <the date HANDOFF.md was updated>` (`--since` is required).

## What waits on the owner

The items under Waiting on the owner in HANDOFF.md. Always the owner's: books to obtain, installing engines, nodes or large models, paid API use, listening picks, outward posts, directory or registry submissions, hooks or settings outside these repos, and other people's repos.

## Order of work

1. Read answers and act on them.
2. Work the Owed list in HANDOFF.md in order, skipping what waits on the owner and queueing those on an askwright page.
3. The kickoff's order: formats, script and routes; bake-off page; edit and finish tools; evals; pilot; integration PRs; wiki; release.

## Stop early

If nothing is workable without the owner, say so in two lines, print the start command, and write nothing to the repo.

## Rules

Worktrees for shared clones. Kill by PID only. Queue behind a busy GPU and watch renders with a background loop that has a deadline. No audio without clear rights in the public repo. Thresholds change only with a calibration note saying what they were calibrated on. Heuristics are never presented as verdicts.

## Hand over

Run the evergreen-wrapup skill (skip quietly if absent; a failure is reported but never blocks), update HANDOFF.md and the log, then print the start command with the folder: `Execute <absolute path of this file>`.

Wiki gallery items follow the AGENTS.md rule: a description before each image or player, its command or prompt in a code block after it, wikiwright `check` at 0 errors before pushing the wiki.
