# Query the Archive build status (handoff file)

Updated after every milestone. Read `planning/query-the-archive-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `archive.py` + `vocab.py` (real and twin), `sqltext.py`, `guard.py`, `explain.py`, `check.py`, `slips.py` + `slips_1.py`; tests for determinism, safety, near misses.

## Next
- M2 Clerk UI (game.py, page).

## Open problems / notes
- Pyodide 0.26.4: `sqlite3` is a separate package (`loadPackage("sqlite3")`) - to be verified in the browser at M2.
