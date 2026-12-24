# Repair the Ship's Code build status (handoff file)

Read `planning/repair-the-ships-code-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- All seven milestones (tags `repair-the-ships-code-milestone-01` to `-07`): engine and sandbox, editor with tap mode, all 36 levels, hints and Bug
  Bestiary, standard kit, 14 achievements, Desktop boot, `register.json`.

## Next
- Hub registration (`scripts/register_game.py repair-the-ships-code`). It also moves the favicon to the root `icons/` (a copy is already there), and the
  share-card tags still need generating.

## Open problems / notes
- Differences from the plan: the hint ladder, goals and level picking (the ship map) are the game's own instead of `shared/hint-ladder.js`,
  `goals-panel.js` and `level-select.js`; no Easy/Normal/Hard (the plan asks for none); no share-a-fix code (optional in the plan).
- "Famous bugs" cards cite the Wikipedia articles that were read, not the ESA and NASA reports themselves.
- A phone screen reader has not been tried by a person.
