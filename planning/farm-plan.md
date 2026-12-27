# Farm and greenhouse puzzles (TODO-NEXT DP-FA-1 to DP-FA-6)

The dream game's farm puzzles (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first, the same way as the builder's workshop
(`planning/workshop-plan.md`), sawmill (`planning/sawmill-plan.md`) and mine (`planning/mine-plan.md`) puzzles. Not on the hub yet: the owner checks the
feel first.

| TODO | Folder | Working title | Puzzle | Levels | Best result | What a solved level gives |
|---|---|---|---|---|---|---|
| DP-FA-1 | `games/farm-rotation/` | Bed Turns | Crops per bed and season: fill the order, keep the soil, no family twice running | 20 | richest soil | a harvest box |
| DP-FA-2 | `games/farm-water/` | Dry Furrows | Dig channels from a spring; terraces where water only runs downhill | 20 | least channel | a watered plot |
| DP-FA-3 | `games/farm-seeds/` | Seed Trays | Match packets to beds from needs and neighbour clues (deduction) | 20 | none | a seedling |
| DP-FA-4 | `games/farm-frost/` | Frost Cloths | Cover every tender plant; canes and hardy kale stay bare | 20 | fewest sheets | a bed saved |
| DP-FA-5 | `games/farm-bees/` | Bee Rounds | Straight flights for 1 to 3 bees, hedges, flowers that wait for a partner | 20 | shortest flying | a honey jar |
| DP-FA-6 | `games/farm-jars/` | Pantry Shelves | Shelve jars so each can be reached in its week | 20 | none | a preserve |

All are different in kind from the site's Derelict Garden (placing fixtures so plants bloom), Le Champ de Mots (French) and Water Works (sharing a
valley's water between five voices).

## Shared
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py` are used unchanged.
- `shared/farm_core.py` and `shared/farm-words.js` are the only farm additions (reset message, done and locked wording, potted plants).

## Before putting them on the hub
`python3 scripts/register_game.py farm-<name>` per game (the smoke harness entries, save fixtures and catalogue names already exist), then add to `sw.js`
the shared files the script does not list: `workshop_core.py`, `farm_core.py`, `workshop-kit.js`, `farm-words.js`, `workshop-settings.js`, `workshop.css`.

## Feel questions for the owner
- Dry Furrows and Frost Cloths allow things that are not needed (a dry channel square, overlapping sheets). Is that the right kind of forgiving?
- Seed Trays ticks each clue as you go. Keep the ticks, or show them only when every packet is sown?
- Pantry Shelves lists the jars above the shelves on a phone, so the last cupboards need some scrolling. Would a sideways jar strip feel better?
