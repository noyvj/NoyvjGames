# Loadout Lab build status (handoff file)

Updated after every milestone. Read `planning/loadout-lab-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 to M7 (2026-12-24, branch `batch/loadout-lab`): stat engine with full enumeration, 40 challenges with proofs, playable bench, Build Book, Parts
  Shelf, Broken stamps, hint ladder, goals, standard kit, Easy/Normal/Hard, 14 achievements, Desktop boot, tests.

## Next
- Hub registration (`scripts/register_game.py loadout-lab`, TODO QI-22-R). It adds the share-card meta tags, hub card and precache entries.
- Tick QI-22-1 to QI-22-7 in `planning/TODO.md` (this build did not touch `planning/`).

## Open problems / notes
- The requirements of the 40 challenges were found by `tools/make_challenges.py` (seeded search); names and briefs were written by hand. No person
  has played through them, so how hard each feels is untested.
- The engine and page files were written together, so the commits for M1 to M6 are slices of one build: only the last commit is meant to be run.
