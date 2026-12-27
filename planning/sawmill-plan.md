# Sawmill and woodcutters puzzles (TODO-NEXT DP-SA-1 to DP-SA-6)

The dream game's sawmill puzzles (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first, the same way as the builder's
workshop puzzles (`planning/workshop-plan.md`). Not on the hub yet: the owner checks the feel first.

| TODO | Folder | Working title | Puzzle | Levels | Best result | What a solved level gives |
|---|---|---|---|---|---|---|
| DP-SA-1 | `games/sawmill-stack/` | Log Stack | Stack uneven, heavy-ended logs so nothing tips | 20 | lowest pile | a woodpile |
| DP-SA-2 | `games/sawmill-grain/` | Grain Reading | Read an offcut's rings and tool marks; set tool, angle and run | 20 | right first cut | a sawn board |
| DP-SA-3 | `games/sawmill-belt/` | Sorting Belt | Pull linked and sprung switches so each log reaches its bin | 20 | fewest pulls | a delivery |
| DP-SA-4 | `games/sawmill-replant/` | Replanting Map | Replant stumps, keep the cabin's paths to the edge | 20 | most saplings | a grove |
| DP-SA-5 | `games/sawmill-sharpen/` | Sharpening | Find each blade's angle from the sparks | 20 | within the count | a sharp tool |
| DP-SA-6 | `games/sawmill-survey/` | Forest Survey | Walk the fog and mark trees from neighbour counts (BIG) | 30 | no tree bumped | a map page |

## Shared with the workshop
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py` are byte-for-byte copies
  from the workshop branch, so merging both branches gives no conflict in them. They are not edited here.
- `shared/sawmill_core.py` and `shared/sawmill-words.js` are the only sawmill additions: the sawmill's reset message, done and locked wording, and
  log ends in place of the little buildings.
- Both branches add lines to `shared/tests/smoke_support.py` and `test_smoke_everything.py`, so those two will conflict when both merge: keep both sides.

## Before putting them on the hub
`python3 scripts/register_game.py sawmill-<name>` per game, then add to `sw.js` the shared files the script does not list: `workshop_core.py`,
`sawmill_core.py`, `workshop-kit.js`, `sawmill-words.js`, `workshop-settings.js`, `workshop.css`. Set `session` in register.json if a tier should differ.

## Feel questions for the owner
- Log Stack and Sorting Belt are the most "puzzly"; Grain Reading and Sharpening are gentle. Is that mix right for the sawmill?
- Grain Reading tells each face in words under the picture (for screen readers), which also makes it easier. Keep them always shown?
- Sharpening is pure reasoning from sparks; the count of touches is generous (the solver's worst case plus one).
- Forest Survey's 8 by 8 woods give squares of about 38px on a 360px phone (below the site's 44px touch target).
- When these move into the dream game, `Workshop.upgrades()` returns everything earned.
