# Query the Archive build status (handoff file)

Updated after every milestone. Read `planning/query-the-archive-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `archive.py` + `vocab.py` (real and twin), `sqltext.py`, `guard.py`, `explain.py`, `check.py`, `slips.py` + `slips_1.py`; tests for determinism, safety, near misses.
- M2 Clerk UI: `game.py`, `record.py`, `views.py`, `drawer.py`, `hints.py`, `achievements.py`, page (`index.html`, `app*.js`, two stylesheets), browser test. Drawer, hint ladder, stacks and goals already work.

- M3 shelves 2-4 (`slips_2..4.py`, 18 slips), Clause Drawer, hint ladder, goals: all tested.

- M4 shelves 5-6 (`slips_5.py`, `slips_6.py`): 36 slips, first complete game.

- M5 standard kit: opening screen, tutorial, settings, About (`info.py`, live Wikipedia read), What's New, keyboard help, confirm dialogs, light theme.

- M6 14 achievements, `achievements.json`, reachability test, browser tests.

## Next
- M7 Desktop boot, register.json, docs.

## Open problems / notes
- Pyodide 0.26.4: `sqlite3` is a separate package (`loadPackage("sqlite3")`); verified in headless Chromium (authorizer, step budget).
