# Repair the Ship's Code build status (handoff file)

Updated after every milestone. Read `planning/repair-the-ships-code-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `sandbox*.py` (own tree-walking interpreter, no exec/eval, step budget and size limits), `run.py`, `check.py`, `levelkit.py`,
  and all 36 levels already written (`levels_1.py` to `levels_6.py`, `levels.py`), proved by `tests/test_levels.py` and `tests/test_sandbox.py`.
  (Milestones 3 and 4 therefore only need their UI parts.)

## Next
- M2 Editor UI: `game.py` (handle/get_state/load_state), `index.html`, `app*.js`, `style.css`, ship cutaway, tap mode.

## Open problems / notes
- Level ids: n1-n6, c1-c6, r1-r6, l1-l6, w1-w6, s1-s6. Scripts: `/usr/bin/python3` is 3.9, so no newer syntax.
