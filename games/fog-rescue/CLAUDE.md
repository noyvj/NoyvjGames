# Fog Rescue

Seed: `planning/fog-rescue-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`; built 2026-12-24.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Carry one small flame through the foggy Thornwick Wood (invented), lighting lanterns one after another so lost animals and travellers follow the glow
to the cabin. Nothing timed, nothing lost, no luck. Quick ideas round B3, owner-approved.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); the `app*.js` files are glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine and solver | Graph, lantern and creature rules, BFS solver, dead-state check, all 40 woods with proofs | Done |
| 2 | Wood UI | SVG wood and fog, tap-to-light, walking animation (toggleable), step back and restore, save contract. Playable slice | Done |
| 3 | Chapters 2-3 | Owl, short reach and blocked paths, Lost and Found board | Done |
| 4 | Chapters 4-5, hints, goals | Fox and Lamb, Cast book, hint ladder, three-goals strip | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with Sources, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## The rules (the whole game in eight lines; code in `wood.py`)
- A wood is a grid: trees block, everything else is path. Lanterns stand on some tiles; the cabin's porch lamp is one of them.
- The flame may jump to a lantern at most `reach` steps away along paths. The old lantern goes out. The same lantern cannot be relit.
- Who sees the new light (within `glow` path steps; the Owl within 2 tiles counted over trees) moves, each in creature order:
  Fawn walks to it; traveller walks up to 3 steps; Owl glides to it; Fox stops 2 steps short, or slips back to 2 if closer.
- Then each Lamb walks to the nearest other creature it can hear (path distance within `glow`, ties: first in reading order).
- Anyone who steps onto the cabin tile stays. Cleared when everyone is there. Ties between paths break north, east, south, west.

## Difficulty (shared/difficulty.js; never changes the rules)
Easy: ghost preview of where everyone would walk, flame mark at par+2. Normal: preview names who would move, mark at par. Hard: no preview, the
"Can I still reach home?" check says only yes or no, mark at par. The choice is per browser, not in the save.

## For the local AI
- Map: `wood.py` (rules), `solver.py` (BFS, dead states), `woods_1.py`..`woods_5.py` (the data) and `woods.py` (index, chapter names, opening rule),
  `cast.py` (creature rule sentences, 12 travellers), `achievements.py` + `achievements.json` (keep identical), `goals.py`, `info.py` (About),
  `render.py` (board SVG, figure icons, forest map), `game.py` (actions, hints, save).
- Page: `index.html`, `app-1-core.js` (engine module list: add a new .py there), `app-2-board.js` (board, pickers, keys), `app-3-panels.js`
  (stats, goals, hints, Lost and Found, Cast book), `app-4-kit.js` (About, achievements, difficulty, tutorial), `app.js` (boot), `style.css`,
  `settings.js`. Desktop: `pc-config.json`, `pc.css`, `pc.js`; `pc.html` is generated (`scripts/generate-pc-pages.py`), never edit it.
- Changing a wood: edit its dictionary (map letters are listed at the top of `wood.py`), then run
  `/usr/bin/python3 games/fog-rescue/tools/solve.py <id>` and set `par` to the length it finds. `tests/test_woods.py` fails if par is wrong.
  `tools/make_woods.py` redraws whole chapters from a fixed seed; it overwrites hand edits.
- Wood ids (`c3w5`) are in saves: never rename or renumber them. Changing a map makes a stored walk that no longer reaches home be dropped on load.
- A save is replayed, never trusted (`Game.load`). Only non-default fields are written; a fresh game saves as `{}`.
- Tests: `/usr/bin/python3 -m pytest games/fog-rescue/tests`. Copy `tests/test_example_browser.py` for a browser test (`tests/browser_helpers.py`).

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag fog-rescue-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/fog-rescue/register.json`, then `scripts/register_game.py fog-rescue`).
