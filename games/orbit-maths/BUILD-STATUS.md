# Orbit Maths build status (handoff file)

Updated after every milestone. Read `planning/orbit-maths-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `units.py` (unit table, dimensional quantities), `check.py` (exact arithmetic over an AST whitelist, answer parsing and judging), `sheets_base.py`, `sheets_s1.py` (8 sheets), `catalog.py`, `tests/test_engine.py` (two independent answers, dependency nudging, unused-data and units-reminder lints).
- M2 Sheet UI: `game.py` (handle + save contract), `calc.py`, `render.py` (scenes), `rocket.py` (Pad View), `sheet_view.py`, `index.html`, `style.css`, `app-1-core.js`, `app-2-sheet.js`, `app.js`, favicon in the root `icons/`; playable slice with a browser solve-and-reload test.
- M3 Stages 2-4 (`sheets_s2/3/4.py`, 32 sheets), Notebook (`notebook.py`, 20 pages), hint ladder (`hints.py`, difficulty via shared/difficulty.js), three-goals strip (`goals.py`), `app-3-panels.js`.
- M4 Stage 5 (`sheets_s5.py`, 40 items), Practice Pad (`gen.py`, `practice.py`, shared/seed.py; 2,000 seeds per stage proved exact), launch reveal. First complete game.
- M5 Standard kit: opening screen, tutorial, `settings.js`, About (`info.py`, `facts.py`) with live Wikipedia reads, `sources.json`, What's New, keyboard help (and N/H keys), story toggle, optional shared sfx, `app-4-kit.js`, kit tests.
- M6 14 achievements (`achievements.py`, `achievements.json`; they are also the three goals, so `goals.py` is gone), panel, toast, share; 12 Real figures sheets (`sheets_real.py`).
- M7 Desktop boot (`pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`), `register.json`, docs.
- Checked in headless Chromium at 320, 360, 420, 900, 1366 and 1440 pixels; no real phone, screen reader or signed-in save was tried.

## Next
- Hub registration (not part of this build): `scripts/register_game.py orbit-maths` (the favicon is already in the root `icons/`), then precache.

## Open problems / notes
- Local Python is 3.9: no 3.10+ syntax.
- Live reads: NASA and the maker's vehicle page do not allow a web page to read them, so the Real figures sheets use stored, dated figures; the About panel reads Wikipedia summaries live.
- Falcon 9 figures are from Wikipedia (the maker's page could not be read).
- Rocket Standing means at least half of every part (the plan's 'all five stages' is the same as All Forty).
