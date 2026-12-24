# Orbit Maths build status (handoff file)

Updated after every milestone. Read `planning/orbit-maths-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `units.py` (unit table, dimensional quantities), `check.py` (exact arithmetic over an AST whitelist, answer parsing and judging), `sheets_base.py`, `sheets_s1.py` (8 sheets), `catalog.py`, `tests/test_engine.py` (two independent answers, dependency nudging, unused-data and units-reminder lints).
- M2 Sheet UI: `game.py` (handle + save contract), `calc.py`, `render.py` (scenes), `rocket.py` (Pad View), `sheet_view.py`, `index.html`, `style.css`, `app-1-core.js`, `app-2-sheet.js`, `app.js`, favicon in the root `icons/`; playable slice with a browser solve-and-reload test.
- M3 Stages 2-4 (`sheets_s2/3/4.py`, 32 sheets), Notebook (`notebook.py`, 20 pages), hint ladder (`hints.py`, difficulty via shared/difficulty.js), three-goals strip (`goals.py`), `app-3-panels.js`.
- M4 Stage 5 (`sheets_s5.py`, 40 items), Practice Pad (`gen.py`, `practice.py`, shared/seed.py; 2,000 seeds per stage proved exact), launch reveal. First complete game.
- M5 Standard kit: opening screen, tutorial, `settings.js`, About (`info.py`, `facts.py`) with live Wikipedia reads, `sources.json`, What's New, keyboard help (and N/H keys), story toggle, optional shared sfx, `app-4-kit.js`, kit tests.

## Next
- M6 Achievements and Real figures sheets.

## Open problems / notes
- Local Python is 3.9: no 3.10+ syntax.
