# AI Mistakes build status (handoff file)

Updated after every milestone. Read `planning/ai-mistakes-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `models.py`, `casekit.py`, `kinds.py`, `rubric.py`, `fix.py`, chapter 1 (`cases_c1.py`), `tools/check_cases.py`, `tests/test_engine.py`.
- M2 Bench UI: `index.html`, `style.css`, `app.js`, `app-case.js`, `app-panels.js`, `game.py`, `progress.py`, `render.py`, save contract, shared hint ladder, Lab Wall. Browser test.
- M3: chapters 2-4 (`cases_c2..c4.py`), `fieldguide.py`, `achievements.py` (facts for the goals strip), three-goals strip, live Wikipedia summary reads.
- M4: chapters 5-6, 36 cases, all 12 kinds, all proved (`tools/check_cases.py` prints 0 problems). First complete game.
- M5: opening screen, tutorial, settings (`settings.js`), About (`info.py`), What's New, keyboard help, `sources.json`, `changelog.json`, `register.json`. Browser tests for keyboard play, panels, 320px and the opening screen.
- M6: 14 achievements (`achievements.json`, panel, message), reachability test.

- M7: Desktop boot (`pc-config.json`, `pc.css`, `pc.js`, `pc.html`), docs.

## Next
- All seven milestones are done. Not part of this build: hub registration (`python3 scripts/register_game.py ai-mistakes`), which also wires the site-wide lists; `sw.js` precache; a row in the root `CLAUDE.md`.

## Open problems / notes
- `pc.html` was written with `generate-pc-pages.py`'s `build()` for this game only (running the script's `main()` rewrites every game's page).
- `pc.js` removes the short phone labels on Desktop so the shared icon buttons get clean names.
