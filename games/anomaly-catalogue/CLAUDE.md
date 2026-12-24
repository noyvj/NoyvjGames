# Anomaly Catalogue

Seed: `planning/anomaly-catalogue-plan.md`. Personal project, no BCM tag, working title. Built 2026-12-24 (all 7 folder milestones).
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
You are the night surveyor of an empty, slightly wrong station: compare each room's Last Survey frame with Now, tap what differs, name its kind and file it
in a Field Catalogue. Calm and dark, nothing timed, nothing lost, nothing that chases or harms.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM: `game.py` is the entry point (`handle(json) -> json`, plus
  `get_state()` / `load_state()` for the shared save widget); `app*.js` is glue only.
- No audio files (shared/sfx.js cues only, off by default). No clock, no randomness.

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Scene engine and checks | Scene model, comparer, anomaly kinds, geometry lints, floor 1 with proofs | Done |
| 2 | Room UI | SVG frames, Compare, Look closer, filing note, save contract | Done |
| 3 | Floors 2-4 | 12 more rooms, Field Catalogue binder | Done |
| 4 | Floors 5-6, hints, goals | 24 rooms, cross-references, hint ladder, three-goals strip | Done |
| 5 | Standard kit | Opening screen, tutorial, About with sources, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Rules of the game
- A room is 360 by 270 drawing units: back wall above y = 188, floor below; six columns, rows c (ceiling), w (wall), d (against the wall), f (floor),
  s (on a surface). Now = the room's objects plus its declared changes (3 to 6, 105 in all).
- Seven kinds: missing, added, moved, changed, light, impossible, sound. `tools/compare.py` holds how each is told apart.
- A right kind files the entry; a wrong kind only says "Not that, try another". A floor opens when 3 of 4 rooms below are surveyed, and stays open.
- Difficulty changes help only: Easy offers three kinds and says which half still has something; Hard hides the room's count and has no Answer rung.

## For the local AI (exact names; every one was checked against the code)
- File map: `game.py` (actions), `view.py` (state to the JSON the page draws), `state.py` (what is saved), `scene.py` (room writing helpers `o gone new
  sound odd_new moved changed light odd room`, layout, hit boxes, SVG), `words.py` (names, sizes, spoken variants), `draw.py` + `shapes_wall.py` /
  `shapes_floor.py` / `shapes_small.py` (drawings, one function per shape in `DRAWINGS`), `rooms_1..6.py` (one floor each), `rooms.py`, `hints.py`,
  `achievements.py`, `info.py` (About). Page: `index.html`, `app-1-core.js` (shared object `window.AnomalyCatalogueApp`, `send()`, `ENGINE_MODULES`),
  `app-2-room.js` (frames, crosshair, lens, filing note, list view), `app-3-panels.js` (tally, goals, floors, notes, hints, catalogue, difficulty),
  `app-4-kit.js` (About, achievements, What's New, tutorial), `app.js` (boot), `settings.js`, `style.css`; Desktop: `pc-config.json`, `pc.css`, `pc.js`,
  `pc.html` (generated; rebuild with `build("anomaly-catalogue", cfg)` from `scripts/generate-pc-pages.py`).
- Actions of `handle()` (`{"action": ...}`): `open`; `difficulty {level}`; `room {id}` ("r01".."r24"); `next`; `tap {x, y}` (drawing units);
  `spot {key, frame}` (frame "last" or "now"); `file {kind}`; `close`; `compare`; `lens {x, y}`; `hint`; `catalogue`; `reset`. A refused request returns a
  normal view with `"ok": false`; an unknown action returns `{"error": ...}`.
- View keys: `ok message difficulty room floors totals goals achievements achievements_summary info` (`catalogue` and `lens` only for those actions).
  `room`: `id number name floor floor_name found total left surveyed frames{last,now} lists{last,now} pending hint notes`.
- `get_state()` keys (non-default only, plus `schema`; a fresh game is `{}`): `current filed taps compares lens hinted rungs achievements_earned` (the
  last is written, never read back). Add a key only if `State.load` checks it.
- Add or change a room: edit its floor file, then run `tests/test_rooms.py`: the comparer must find exactly the declared changes, hit boxes must not
  overlap, and words must tell each anomaly apart. Changing how many anomalies a room has changes catalogue numbers and `rooms.TOTAL` (tests and
  `info.py`, the changelog and register.json quote 105).
- Add a drawing: a function `fn(w, h, o)` in a shapes file, its size in `words.SHAPES`, its spoken variants in `words.VARIANTS` (and `words.LIT` /
  `words.FLIPS` if it lights or faces a side). A difference must change the shape, never only a colour.
- New engine module: add it to `ENGINE_MODULES` (dependencies first). New panel: section + toggle button in `index.html`, a render function pushed to
  `A.renderers`, a `windows` entry in `pc-config.json`, rebuild `pc.html`. Do not edit `sw.js`.
- Tests: `test_rooms.py` (proofs), `test_game.py`, `test_save.py`, `test_achievements.py`, `test_shell.py`, `test_desktop_boot.py`,
  `test_register.py`, `test_browser.py`; new browser tests copy `tests/test_example_browser.py`.
- Do not: add a clock, randomness or a timer; add a penalty or a wrong-answer counter; add figures, faces or anything that chases or harms (owner
  decision: odd objects only); decide what differs in JavaScript.

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag anomaly-catalogue-milestone-0N`.
- Hub registration is a separate step (`register.json`, then `scripts/register_game.py anomaly-catalogue`).
