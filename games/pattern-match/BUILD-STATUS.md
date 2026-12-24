# Pattern Match build status (handoff file)

All seven milestones are built. Read `planning/pattern-match-plan.md`, `CLAUDE.md` here, then this file.

## Done
- M1 to M6: own matcher, 36 proved tapes, receiver page, Toolbox, hints, goals, Signal Log, sky map, Practice Static, standard kit, 14 achievements.
- M7: Desktop boot (`pc.html`, built by calling `build("pattern-match", ...)` in `scripts/generate-pc-pages.py`, so no other game's page was rewritten),
  `register.json`, docs, changelog.

## Not done (outside this build)
- Hub registration (`scripts/register_game.py pattern-match`), which also adds share-card and JSON-LD meta, the hub card and the save slug.
- No Easy/Normal/Hard setting (the plan does not ask for one; the hint ladder is opt-in).

## Notes
- The plan asks that removing any keep or drop line lets a wrong pattern pass. With 3-6 wrong patterns and 8-16 lines per tape that cannot hold;
  what is tested instead is that every visible line is told apart by some tempting wrong pattern or small change of the answer (tests/test_tapes.py).
- Par is the shortest pattern tools/shortest.py knows (a tape's "short" entry). Some are golfed and look odd, e.g. `(ain|ow|h)(y| stor)`; the Answer
  rung shows the readable `ref` instead, so par can be shorter than the answer.
- Achievement 6: the plan says both "Thirty Par" and "all authored par marks"; it needs 30.
