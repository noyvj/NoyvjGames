# Apothecary and kitchen puzzles (TODO-NEXT DP-AP-1 to DP-AP-6)

The dream game's apothecary and kitchen puzzles (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first, the same way as the
builder's workshop, sawmill, mine and library puzzles. Not on the hub yet: the owner checks the feel first. All ingredients, brews and complaints
are invented; nothing in them is food or health advice. They are deliberately unlike Station Medic (diagnosis and supply), Reaction Bench
(balancing equations) and Binary Bakery (flipping trays).

| TODO | Folder | Working title | Puzzle | Levels | What a solved level gives |
|---|---|---|---|---|---|
| DP-AP-1 | `games/apothecary-recipe/` | Taste Pot | Spoon invented ingredients until every taste is inside its mark | 20 | a recipe card |
| DP-AP-2 | `games/apothecary-labels/` | Shelf Labels | Work out which herb is in which jar from smell, colour and use clues | 20 | a labelled shelf |
| DP-AP-3 | `games/apothecary-boil/` | Boil Down | Choose heat steps that leave an exact number of ladles | 20 | a bottle of stock |
| DP-AP-4 | `games/apothecary-pantry/` | Pantry Fit | Pack a larder so the most-used things are within reach | 20 | a tidy larder |
| DP-AP-5 | `games/apothecary-feast/` | Feast Plan | Plan courses around guests' likes and dislikes | 20 | a guest's keepsake |
| DP-AP-6 | `games/apothecary-remedy/` | Remedy Book | Combine the keepers' clues to write down each brew (BIG) | 30 | a page of the Remedy Book |

Every level is proved solvable by each game's tests. Labels and Remedy Book have exactly one answer and no clue that could be left out. Taste Pot,
Boil Down, Pantry Fit, Feast Plan and Remedy Book also record a best result.

## Shared with the workshop, sawmill and library
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py`, unchanged.
- `shared/apothecary_core.py` and `shared/apothecary-words.js` are the only additions: the reset message, done and locked wording, and little
  stoppered jars in place of the little buildings.

## Before putting them on the hub
`python3 scripts/register_game.py apothecary-<name>` per game, then add to `sw.js` the shared files the script does not list: `workshop_core.py`,
`apothecary_core.py`, `workshop-kit.js`, `apothecary-words.js`, `workshop-settings.js`, `workshop.css`. The smoke harness, server catalogue name,
size budgets and save fixtures are already in place.

## Feel questions for the owner
- Taste Pot's sliders do the same as the + and - buttons. Keep both?
- Pantry Fit allows a little more stretching than the best layout. Is that slack right?
- Remedy Book shows which keeper is unhappy only once the brew is complete, and its best result is "right first time". Is that the right pressure?
- Should Wenna (the healer) front these puzzles in the dream game?
