# Night Cameras build status (handoff file)

Updated after every milestone. Read `planning/night-cameras-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 engine and all 36 cases with proofs (2026-12-25).
- M2 desk UI, M3 and M4 suggestions, Night Book, map and all chapters, M5 standard kit, M6 achievements, M7 Desktop boot, docs.

## Next
- Hub registration (`scripts/register_game.py night-cameras`): it adds the title card, share card and JSON-LD blocks, favicon entries and offline lists.

## Open problems / notes
- index.html has no share-meta or JSON-LD block yet on purpose (the registration generators add them).
- `shared/level-select.js`, `shared/goals-panel.js` and `shared/hint-ladder.js` (named in the plan) were not used; the page has its own small versions.
- The plan's optional real-world CCTV note on the About page was left out, so the game makes no real-world claim.
