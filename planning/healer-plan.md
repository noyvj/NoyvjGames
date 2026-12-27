# Healer's hut and shrine puzzles (TODO-NEXT DP-HE-1 to DP-HE-6)

The dream game's healer puzzles (`planning/DREAM-GAME-PLAN.md`, keeper Wenna in `planning/DG-4-KEEPERS.md`), built as six small games of their own
first, the same way as the builder's workshop, sawmill, mine, library and apothecary puzzles. Not on the hub yet: the owner checks the feel first.
Every herb, ailment, rite and remembered person is invented; nothing is medical advice and nothing belongs to a real religion or side. They are
deliberately unlike Station Medic (scans, treatments and a supply cabinet), the apothecary set (tastes, labels, pantry) and Hull Repair (Flow-style
routing): each asks a different kind of question.

| TODO | Folder | Working title | Puzzle | Levels | What a solved level gives |
|---|---|---|---|---|---|
| DP-HE-1 | `games/healer-drying/` | Drying Loft | Hang herbs so window shade and floor air leave each one content | 20 | a dried bundle |
| DP-HE-2 | `games/healer-signs/` | Fog Casebook | Work out which invented ailments together leave exactly these signs | 20 | a casebook page |
| DP-HE-3 | `games/healer-bandage/` | Neat Wrap | Wrap every square of a shape once, past splints, joints and knots | 20 | a mended friend |
| DP-HE-4 | `games/healer-candles/` | Candle Evening | Light each candle in the one order the evening's customs allow | 20 | an evening remembered |
| DP-HE-5 | `games/healer-garden/` | Stones and Stems | Place stones and plants from what people remember | 20 | a finished corner of the garden |
| DP-HE-6 | `games/healer-dreams/` | Dream Threads | Join matching dream signs with arcs above or below the thread, never crossing | 20 | a quiet night |

Every level is proved solvable by each game's tests. Casebook, Candle Evening and Stones and Stems have exactly one answer with no idle clue or
rule. Casebook and Neat Wrap also record a best result. Nothing is timed, lost or lucky; every level is open from the start.

## Shared with the workshop, sawmill, library and apothecary
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py`, unchanged.
- `shared/healer_core.py` and `shared/healer-words.js` are the only additions: the reset message, done and locked wording, and little paper lanterns
  in place of the little buildings.

## Before putting them on the hub
`python3 scripts/register_game.py healer-<name>` per game, then add to `sw.js` the shared files the script does not list: `workshop_core.py`,
`healer_core.py`, `workshop-kit.js`, `healer-words.js`, `workshop-settings.js`, `workshop.css`. The smoke harness, server catalogue name, size
budgets and save fixtures are already in place.
