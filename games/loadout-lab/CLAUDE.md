# Loadout Lab

Seed: `planning/loadout-lab-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
A workshop puzzle: fit a Core, Drive, Frame and Tool from 24 parts to hit a job card's numbers, file every passing build in a Build Book and find the one
Broken (wildly overpowered) build on each bench. Quick ideas round C2. Invented lab (Quarry Lab) and inventory robot (Quill). Nothing timed, no luck.

## How it differs from the plan
- Four slots of six parts give 1,296 builds per challenge (the plan's "about 38,000" does not fit 24 parts in four slots).
- A challenge's bench condition (`rigs.py`, 34 of them) changes part numbers, so Broken builds differ between challenges (the plan's plain "strict
  maximum" would otherwise be the same three builds everywhere).
- Par (lightest passing Mass) is shown once a job is passed; it gives nothing extra.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Stat engine and enumerator | Parts, synergy rules, evaluator, full-build enumerator, chapter 1 (8 challenges) with proofs | Done (2026-12-24) |
| 2 | Workshop UI | Slots and part tiles, live stat panel with Why lines, Run, save contract. Playable slice | Done (2026-12-24) |
| 3 | Chapters 2-3 | 16 more challenges, bounds and pair bonuses, Build Book | Done (2026-12-24) |
| 4 | Chapters 4-5, hints, goals | 16 more challenges (40), conversions, Broken stamps, hint ladder including the Broken clue, three-goals strip. First complete game | Done (2026-12-24) |
| 5 | Standard kit | Opening screen, tutorial, About with Sources, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done (2026-12-24) |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done (2026-12-24) |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done (2026-12-24) |

## For the local AI
- Map: `parts.py` (24 parts, pair bonuses), `rigs.py` (bench conditions; the words are built from the numbers), `calc.py` (the one evaluator, order of
  steps in its docstring), `challenges_1.py`..`challenges_5.py` (data) and `challenges.py` (index, chapter names, opening rule), `achievements.py` +
  `achievements.json` (keep identical), `goals.py`, `quill.py` (robot remarks), `hints.py` (ladder and Broken clue), `render.py` (part icons, rover),
  `info.py` (About), `game.py` (actions, save), `view.py` (what the page draws).
- Page: `index.html`, `app-1-core.js` (engine module list: add a new .py there), `app-2-bench.js` (job card, numbers, shelf, picker, keys),
  `app-3-panels.js` (stats, goals, hints, Build Book, Parts Shelf), `app-4-kit.js` (About, achievements, difficulty, tutorial), `app.js` (boot),
  `style.css`, `settings.js`. Desktop: `pc-config.json`, `pc.css`, `pc.js`; `pc.html` is generated (`scripts/generate-pc-pages.py`), never edit it.
- Build codes are four digits (slot by slot, part 0 to 5) and are in saves: never reorder, remove or renumber a part. Challenge ids are in saves too.
- Changing any part number, pair bonus or bench condition changes which builds pass. Then run
  `/usr/bin/python3 games/loadout-lab/tools/enumerate.py` and fix `passes`, `par`, `broken` (and any PROBLEMS) in the challenge data;
  `tests/test_challenges.py` fails until they are true. `tools/make_challenges.py` redraws all 40 from its plan and overwrites hand edits.
- A save is checked, never trusted: each filed build is evaluated again and dropped if it no longer passes. A fresh game saves as `{}`.
- Tests: `/usr/bin/python3 -m pytest games/loadout-lab/tests`. Copy `tests/test_example_browser.py` for a browser test (`tests/browser_helpers.py`).

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag loadout-lab-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/loadout-lab/register.json`, then `scripts/register_game.py loadout-lab`).
