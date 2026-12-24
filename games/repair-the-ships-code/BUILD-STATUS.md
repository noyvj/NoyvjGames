# Repair the Ship's Code build status (handoff file)

Updated after every milestone. Read `planning/repair-the-ships-code-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `sandbox*.py` (own tree-walking interpreter, no exec/eval, step budget and size limits), `run.py`, `check.py`, `levelkit.py`,
  and all 36 levels already written (`levels_1.py` to `levels_6.py`, `levels.py`), proved by `tests/test_levels.py` and `tests/test_sandbox.py`.
  (Milestones 3 and 4 therefore only need their UI parts.)

- M2 Editor UI: `game.py`, `view.py`, `state.py`, `tokens.py` (tap mode), `index.html`, `app-1..3`, `style.css`, `settings.js`.
  The engine already has hints, bestiary and the achievement facts.

## Next
- M3: `app-4-panels.js` (hint ladder, Bug Bestiary). M5: `app-5-kit.js`, `info.py`, sources, changelog. M6 panel and manifest. M7 Desktop.

## Open problems / notes
- Level ids: n1-n6, c1-c6, r1-r6, l1-l6, w1-w6, s1-s6. Scripts: `/usr/bin/python3` is 3.9, so no newer syntax.
