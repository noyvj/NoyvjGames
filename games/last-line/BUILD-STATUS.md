# Last Line build status (handoff file)

Updated after every milestone. Read `planning/last-line-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 to M5: the generator, the living hedge and forecast, the wave resolver, the board and replay, the endless run with its save. The game is playable.
- Full property run passed (`LASTLINE_FULL=1`: 10,000 seeds for the map, 1,000 seeds x 200 waves for the hedge).

## Next
- M6 settings, confirm dialogs, content JSON; M7 campaign; M9 achievements and changelog; M10 onboarding, mobile, perf. M8 (leaderboard backend) and M11 (hub registration) are left out on purpose.

## Open problems / notes
- Data files are flat in the game folder (towers.json, enemies.json), not in content/, so the service-worker precache in register_game.py picks them up.
