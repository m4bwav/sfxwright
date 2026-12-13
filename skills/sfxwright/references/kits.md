# Style kits for UI and launch sounds

<!-- harvestwright: earshot-kits https://github.com/Leonxlnx/earshot tier - 2026-12-13 -->

A kit is a starting sound list for one style: the roles to plan, the ones that style leaves out, and how loud each sits against the others. Draft `sounds.json` from it with `init` and `add`, then cut. These are our own design calls from practice, not measurements; the idea of per-style kits comes from earshot (MIT, Leon Lin), read as data only.

## Roles

tick (scroll, slider step), click (press), hover, move (panel slides, page turns), open and close, confirm, error, notify, hit (a reveal or impact), rise and fall (motion into and out of a hit), ding (success), ambience bed.

## Styles

| Style | Plan | Leave out | Levels (loudest window, against confirm at 0 dB) |
|---|---|---|---|
| calm | click, confirm, notify, soft open and close | tick, hover, hit, rise, error tone (use a soft click) | click -6, open/close -9, notify -3 |
| crisp | tick, click, hover, confirm, error, notify | rise, fall, bed | tick -12, hover -15, click -6, error 0 |
| launch | hit, rise, fall, subdrop, ding, whoosh moves | tick, hover | rise peaks at 0 into the hit, fall -6, ding -3, bed -18 |
| minimal | click, confirm, error | everything else | click -6, error -3 |

## Rules of thumb

- The more often a sound plays, the quieter and shorter it is: hover and tick are the quietest, confirm and error the loudest UI sounds.
- One motion leads a rise; a fall sits well under the hit it follows.
- Takes per role: 3 to 5 for anything that repeats (tick, click, step), 1 for one-off moments (launch hit).
- Align repeated takes on their onset; align a rise on its peak so it lands on the hit (`SFX layer` aligns on peaks, `SFX place` on sync points).
- Level a kit with `SFX level --offset` using the table above, then listen as a set.
