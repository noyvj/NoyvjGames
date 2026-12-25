# Space Museum

Seed: `planning/space-museum-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (C4), owner-approved: "curate a museum of objects you have collected across the site, arranged in rooms." Checked against `PLAYER-PROFILE.md`: collects everything, a shelf or sticker book for collections, completion percentage bars, pictures and scenes over numbers, Unpacking-style calm placing (small, heavily changed), short wins that build a bigger picture, space and science fiction, dark moody, no timers, nothing lost. Personal project, no BCM tag, working title. One-line pitch: a quiet museum in a decommissioned orbital ring where every achievement you earn anywhere on the site becomes an object you can place, label and arrange in themed rooms.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app*.js` are glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Catalogue builder, tags, brief checks, layout rules, solver proof that every brief is satisfiable from finds alone, 4 rooms | Done |
| 2 | Room UI | SVG rooms, drag and keyboard placing, object cards, lamp, tray, save contract. Playable slice | Done |
| 3 | All 12 rooms and finds | Remaining rooms, 36 arrangements, museum finds, labels, Floor Plan, three-goals strip, hint ladder | Done |
| 4 | Site objects | Reader for other games' saves, donations shelf, new-arrivals tray, missing-object repair. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## For the local AI
- Map: `catalogue.py` (24 starters, 40 finds, how an achievement becomes an object), `briefs.py` (clause kinds, check and
  describe), `solver.py`, `rooms_1.py`..`rooms_3.py` (12 rooms, data only) and `rooms.py` (jobs, slot names, sign and card
  words, looks), `layout.py`, `progress.py` (finds, goals, percentage), `hints.py`, `reader.py` (other games' saves),
  `achievements.py` + `achievements.json` (keep identical), `state.py` (save), `render.py` (SVG), `view.py`, `info.py`
  (About), `game.py` (actions, listed in its docstring).
- Page: `index.html`, `app-1-core.js` (engine module list: add a new .py there), `app-2-room.js` (slots, keys, drag),
  `app-3-tray.js`, `app-4-kit.js`, `app-5-reader.js` (reads other games), `app.js` (boot), `style.css`, `settings.js`.
  Desktop: `pc-config.json`, `pc.css`, `pc.js`; `pc.html` is generated (`scripts/generate-pc-pages.py`), never edit it.
- **Never write another game's keys or saves.** The reader only reads `<slug>:state` and `GET /users/me/saves`.
- `catalogue.json` is generated: `python3 tools/build_catalogue.py` (hand-written names in `tools/overrides.py`, default
  theme per game in `catalogue.GAME_THEME`). The page mints anything newer itself, so a stale file hides nothing.
- Ids in saves, never rename or renumber: rooms `r01`..`r12`, jobs `r01.b` / `.x` / `.y`, museum objects `m.s01` / `m.f01`,
  site objects `s.<slug>.<achievement id>`. Met jobs, lit lamps and arrivals are kept for good.
- Changing a room or brief: edit `rooms_*.py`, run `python3 tools/brief_solver.py` (every job must be satisfiable from the
  starters) and the tests. A save only keeps non-default fields; a fresh game saves as `{}`.
- The percentage counts museum finds, lamps and arrangements only, never other games' objects.
- Tests: `/usr/bin/python3 -m pytest games/space-museum/tests`. Copy `tests/test_example_browser.py` for a browser test.

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag space-museum-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/space-museum/register.json`, then `scripts/register_game.py space-museum`).
