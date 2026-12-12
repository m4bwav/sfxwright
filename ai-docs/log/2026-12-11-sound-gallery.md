# 2026-12-11 Sound gallery and compact players

Mark asked for every new sound in a wiki gallery, the missing recipe rows on the wiki, and the best on the README.

- New players (seed 7, 1280x400 style): gunshot, rolling, scrape, squeal, and the patch starters ui_click, ui_hover, ui_confirm, coin, whoosh.
- Left out: `impact` (check flags NOISE_FLOOR) and the `ui_error` patch (check flags CUT_HEAD). Mark has not listened to any of the new ones; picks were made on check numbers only.
- "Compact" meant the video frame: the 2026-12-05 players were 1280x720, the 2026-12-11 ones 1280x400. The entry text was already the same. Explosion, fire, sea and retro were re-rendered at 1280x400 with the same commands and their addresses swapped in README and wiki Home.
- README "Hear it" now has nine: the six plus gunshot, rolling and the ui_confirm patch, and links the wiki Sound-Gallery.
- Wiki: new Sound-Gallery and Synth-Patches pages, sidebar links, Home link, recipe rows for granular, sea, gunshot, impact, rolling, scrape, squeal. Wiki check still 160 commands, 8 differ, none on these pages.
- Upload order from one file-input call matched the order given, which helped when two files had the same length (retro and coin, both 1.0 s). Upload files with equal lengths in separate calls.
