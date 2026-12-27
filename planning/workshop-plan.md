# Builder's workshop puzzles (TODO-NEXT DP-BU-1 to DP-BU-6)

The first building of the dream game (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first. Each is later reused as the workshop's puzzle. Not on the hub yet: the owner checks the feel first.

| TODO | Folder | Working title | Puzzle | Levels | What a solved level gives |
|---|---|---|---|---|---|
| DP-BU-1 | `games/workshop-joinery/` | Joinery | Fit timber pieces into a frame outline with no gaps | 20 | a building type |
| DP-BU-2 | `games/workshop-balance/` | Blueprint Balance | Lay beams on posts so no post carries more than its limit | 20 | a sturdier building |
| DP-BU-3 | `games/workshop-cutlist/` | Cut List | Cut the ordered planks from the logs in the yard, wasting least | 20 | a timber order filled |
| DP-BU-4 | `games/workshop-scaffold/` | Scaffold Climb | Build a way up to the roof gap with the planks you have | 20 | a roof closed |
| DP-BU-5 | `games/workshop-toolrack/` | Tool Tidy | Hang tools in a rack by size and use | 20 | a tool in good order |
| DP-BU-6 | `games/workshop-floorplan/` | Floor Plan | Lay out rooms so each has the door and light it needs (BIG) | 30 | a finished house plan |

## Shared by all six
- `shared/workshop_core.py`: DOM-free state (levels, undo, hint ladder, solved and best-possible records, save and load, achievements). A game supplies only its rules module.
- `shared/workshop-kit.js`, `shared/workshop-settings.js`, `shared/workshop.css`: the page glue and the one dim cozy dark-forest look, drawn entirely in code (no image or audio files).
- Every level open from the start; nothing timed, nothing lost, no luck; unlimited undo; suggestions only on request (nudge, hint, answer; Hard stops before the answer).
- Every level proved solvable by a solver in the game's tests; where there is a "best possible" the solver proves it too.

## For the dream game later
`Workshop.upgrades()` returns the names of everything earned (building types, sturdy builds and so on), which is the hook the settlement can read from a save.

## Before putting them on the hub
`python3 scripts/register_game.py workshop-<name>` per game, then add to `sw.js` the four shared files (`workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css`), which the registration script does not list itself.

Feel questions for the owner: is the forest look right in both site themes; Floor Plan's larger houses give about 33px squares on a phone (below the site's 44px touch target).
