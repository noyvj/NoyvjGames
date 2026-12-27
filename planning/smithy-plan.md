# Smithy and metalwork puzzles (TODO-NEXT DP-SM-1 to DP-SM-6)

The dream game's smithy puzzles (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first, the same way as the observatory
puzzles (`planning/observatory-plan.md`). Not on the hub yet: the owner checks the feel first. All names and text are invented.

| TODO | Folder | Working title | Puzzle | Levels | What a solved level gives |
|---|---|---|---|---|---|
| DP-SM-1 | `games/smithy-heat/` | Colour of Heat | Choose the colour each job is worked at; heat carries over, coal is limited | 20 | a piece of ironwork |
| DP-SM-2 | `games/smithy-alloy/` | Scrap Crucible | Share whole pieces of scrap between crucibles for an exact weight and mix | 20 | an ingot |
| DP-SM-3 | `games/smithy-mould/` | Rising Air | Turn a sand mould and drill holes so no air is trapped | 20 | a casting |
| DP-SM-4 | `games/smithy-order/` | Hammer Order | Order the jobs under written rules, walking the smithy as little as possible | 20 | a finished piece |
| DP-SM-5 | `games/smithy-rivets/` | Rivet Hold | Rivet loose plates until nothing can swing, with the fewest rivets | 20 | a frame on the wall |
| DP-SM-6 | `games/smithy-repair/` | Mend the Tool | Lay fragments so every break meets its own shape; strangers stay in the bin | 20 | a mended tool |

Kept apart from the older games: Boil Down walks one number to a target (Colour of Heat plans a window per job with heat carried over); Taste Pot adds
spoonfuls freely (Scrap Crucible partitions whole pieces, once each); Joinery tiles plain shapes (Mend the Tool matches break edges and rejects
strangers); Reading Order deduces an order from letters (Hammer Order's rules are written out and the walk count is the craft); Blueprint Balance and
Shoring carry loads (Rivet Hold is about rigidity); nothing else models trapped air.

Every level is proved solvable by each game's tests, and the best result is proved where there is one (least coal, fewest pieces, fewest holes, fewest
walks, fewest rivets; Mend the Tool has exactly one mend and no best result).

## Shared
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py`, unchanged.
- `shared/smithy_core.py` and `shared/smithy-words.js` are the only additions: the reset message, done and locked wording, little pieces of
  ironwork for the collection, and a forge and anvil among the pines.

## Before putting them on the hub
`python3 scripts/register_game.py smithy-<name>` per game, then add to `sw.js` the shared files the script does not list: `workshop_core.py`,
`smithy_core.py`, `workshop-kit.js`, `smithy-words.js`, `workshop-settings.js`, `workshop.css`. The smoke harness, server catalogue name, size
budgets and save fixtures are already in place.

## Feel questions for the owner
- Colour of Heat shows what each colour costs before you choose. Is that too much help?
- Rising Air: should the first band show trapped squares live, instead of only after casting?
- Mend the Tool is quick to solve once you start at the ends. Would more look-alike strangers be welcome?
- Rivet Hold names which plates still move. Keep that, or only say that something moves?
