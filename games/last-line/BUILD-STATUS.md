# Last Line build status (handoff file)

Updated after every milestone. Read `planning/last-line-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 to M7, M9, M10 (each committed and tagged `last-line-milestone-0N` / `-10`). The game is playable end to end: endless runs and a 12-garden campaign, Classic and Desktop pages.
- Full property run passed once at M2 (`LASTLINE_FULL=1`: 10,000 seeds for the map, 1,000 seeds x 200 waves for the hedge). The hedge and generator have not changed since.

## Not done, on purpose
- M8 leaderboard: `("last-line", "endless_best_wave")` needs a BOARDS entry in `app/leaderboards.py`, a `shared/leaderboard.js` include and a `NoyvjLeaderboard.report` call at the end of an endless run (`shared/tests/test_leaderboards_page.py` already mentions this board).
- M11 hub registration (`register.json` is ready; `scripts/register_game.py last-line`; add `last-played.js` then).
- M12 pass 2: prune verb, more towers and enemies, scouting upgrade, second growth style, weekly seed board, visual pass.

## Next
- M11 hub registration (another session), then M8.

## Open problems / notes
- Balance has only been checked by a greedy bot, not by a person: it survives about wave 17 to 25 in endless and three-stars every campaign garden. Bows alone stop working around garden 6 to 9.
- "New Game" on the opening screen keeps the run in progress (the same as other games with a local save); the New endless run button starts over.
