# Repair the Ship's Code build status (handoff file)

Updated after every milestone. Read `planning/repair-the-ships-code-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `sandbox*.py` (own tree-walking interpreter, no exec/eval, step budget and size limits), `run.py`, `check.py`, `levelkit.py`,
  and all 36 levels already written (`levels_1.py` to `levels_6.py`, `levels.py`), proved by `tests/test_levels.py` and `tests/test_sandbox.py`.
  (Milestones 3 and 4 therefore only need their UI parts.)

- M2 Editor UI: `game.py`, `view.py`, `state.py`, `tokens.py` (tap mode), `index.html`, `app-1..3`, `style.css`, `settings.js`.
  The engine already has hints, bestiary and the achievement facts.

- M3 hints and Bug Bestiary (`app-4-panels.js`). M4 all 36 playable and saved, proved in the real browser Python.
- M5 standard kit: `app-5-kit.js`, `info.py`, `sources.json`, `changelog.json`.

## Next
- M6 `achievements.json` + tests (engine and panel already work). M7 Desktop, CLAUDE.md local-AI notes, register.json.

## Open problems / notes
- Level ids: n1-n6, c1-c6, r1-r6, l1-l6, w1-w6, s1-s6. `/usr/bin/python3` is 3.9, so no newer syntax in the engine.
