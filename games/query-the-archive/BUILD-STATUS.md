# Query the Archive build status (handoff file)

All seven folder milestones are built (tags `query-the-archive-milestone-01` to `-07`). Read `planning/query-the-archive-plan.md`, `CLAUDE.md` here,
then this file.

## Done
- M1 Engine: `archive.py` + `vocab.py` (real and backup), `sqltext.py`, `guard.py`, `explain.py`, `check.py`.
- M2 Clerk UI: page, editor, chips, result table, stacks, save contract.
- M3, M4: 36 slips (`slips_1..6.py`), Clause Drawer (20), hint ladder, three goals, free desk.
- M5 standard kit: opening screen, tutorial, settings, About (live Wikipedia read), What's New, keyboard help, confirm dialogs, light theme.
- M6: 14 achievements, `achievements.json`, reachability tests.
- M7: Desktop boot (`pc.html`), `register.json`, docs, changelog.

## Next
- Hub registration (separate task, QI-35-R): `games/query-the-archive/register.json`, then `scripts/register_game.py query-the-archive`.
- Not done here: share card and share meta, JSON-LD (written by the hub scripts), service worker precache, root docs and dev logs.

## Notes
- Pyodide 0.26.4 needs `loadPackage("sqlite3")`; verified in headless Chromium (authorizer refuses writes, step budget stops a runaway join).
- Offline first load needs that package cached by the service worker's runtime cache (not checked).
- No difficulty picker (the plan has none). Ideas-list files (`IDEAS.md`, closing task C-2) not written here.
