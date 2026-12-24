# Fog Rescue build status (handoff file)

Updated after every milestone. Read `planning/fog-rescue-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 to M7 (2026-12-24, branch `batch/fog-rescue`): 40 woods with solver proofs, the playable page, Lost and Found board, forest map, Cast book,
  hint ladder, goals, standard kit, Easy/Normal/Hard, 14 achievements, Desktop boot, tests.

## Next
- Hub registration (`scripts/register_game.py fog-rescue`, TODO QI-15-R). It adds the share-card meta tags, hub card and precache entries.
- Tick QI-15-1 to QI-15-7 in `planning/TODO.md` (this build did not touch `planning/`).

## Open problems / notes
- The woods were drawn by `tools/make_woods.py` (seeded search with fairness checks), not drawn by hand. No person has played through all 40.
- The engine and page files were written together, so the commits for M2 to M6 are slices of one build: only the last commit is meant to be run.
