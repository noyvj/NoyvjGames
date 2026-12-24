# Orbit Maths build status (handoff file)

Updated after every milestone. Read `planning/orbit-maths-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `units.py` (unit table, dimensional quantities), `check.py` (exact arithmetic over an AST whitelist, answer parsing and judging), `sheets_base.py`, `sheets_s1.py` (8 sheets), `catalog.py`, `tests/test_engine.py` (two independent answers, dependency nudging, unused-data and units-reminder lints).

## Next
- M2 Sheet UI (playable slice).

## Open problems / notes
- Local Python is 3.9: no 3.10+ syntax.
