# Night Cameras

Seed: `planning/night-cameras-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`; built 2026-12-25.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
A night desk with eight small monitors at Hollis Cold Annex (invented): something small happened, and switching cameras and stepping through twelve
frames tells you who did it, and when. No jump scares, every night has a plain explanation. Quick ideas round D3, owner-approved.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); the `app*.js` files are glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | World graph, schedules, camera coverage, frame builder, hypothesis solver, chapter 1 (6 cases) with proofs and tests | Done (all 36 cases landed here) |
| 2 | Desk UI | Monitor wall, scrub bar, floor plan, notebook grid, answer and result card, save contract. Playable slice | Done |
| 3 | Chapters 2-4, Night Book, hints | 18 more cases, Night Book, annex map, hint ladder, three-goals strip | Done |
| 4 | Chapters 5-6 | 12 more cases (36 in all), camera-down cases, chained cases. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About, What's New, keyboard help, confirm dialogs, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## The rules (code in `world.py` and `solver.py`)
- Twelve frames, 00:30 to 06:00. A walker is in one room per frame and moves to a next room or stays. Habits: "lingers" (Nadia) stays two frames or
  more in every room; "rolls" (Tug) moves every frame. Each part of the building lists rooms some people never enter.
- A camera shows the people and things of its rooms. A `blind` camera (per case) shows things but never people; a camera can be `down` on some frames.
- Each case has one event (chapter 6: some have two). The thing shows its new state from the event frame on; the cause is in that room at that frame
  (the draught, a cause with no walk, only needs the window). Link "same": one cause did both, in order. Link "after": the second only after the first.
- Fair means: all eight cameras leave exactly the true story; `key` is a smallest set that does, with no spare camera; from chapter 2 nobody is filmed
  doing it and no single camera is enough. `tests/test_cases.py` proves all of it for every case.

## Difficulty (shared/difficulty.js; never changes the rules)
Easy: the sheet says between which frames each thing changed, cameras say what they show. Normal: cameras say what they show. Hard: no labels, no
time span, and a wrong answer names only the frame. The choice is per browser, not in the save.

## For the local AI
- Map: `cast.py` (the 14 causes, what each can do, habits), `areas.py` (six floor plans: rooms, doors, eight cameras, things), `cases_1.py`..`cases_6.py`
  (the data) and `cases.py` (index, chapter names), `world.py` (what a case is), `solver.py` (fairness), `frames.py` (a camera at a frame, in words),
  `render.py` (SVG), `notebook.py` (marks), `explain.py` (wrong answers, suggestions), `achievements.py` + `achievements.json` (keep identical),
  `state.py` (save), `view.py` (everything the page draws), `info.py` (About), `game.py` (actions).
- Page: `index.html`, `app-1-core.js` (engine module list: add a new .py there), `app-2-desk.js` (sheet, monitor, frames, cameras, plan, keys),
  `app-3-notes.js` (notes grid, answer, result), `app-4-panels.js` (stats, goals, suggestions, case picker, Night Book, map), `app-5-kit.js` (About,
  achievements, settings effects, difficulty, tutorial), `app.js` (boot), `style.css`, `settings.js`. Desktop: `pc-config.json`, `pc.css`, `pc.js`;
  `pc.html` is generated (`scripts/generate-pc-pages.py`), never edit it.
- Changing a story's words: edit them in `cases_N.py` AND in `tools/stories.py`. Changing walks or cameras: `tools/make_cases.py` redraws all chapters
  from fixed seeds (it overwrites hand edits; `make_cases.py c3n2` prints one case). Changing an area's rooms, doors or cameras changes every case
  there: redraw, then run the tests.
- Case ids (`c3n4`) are in saves: never rename or renumber them. A save is checked field by field (`state.py`); only non-default fields are written.
- Tests: `/usr/bin/python3 -m pytest games/night-cameras/tests` (about 80 seconds). Copy `tests/test_example_browser.py` for a browser test.

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag night-cameras-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/night-cameras/register.json`, then `scripts/register_game.py night-cameras`).
