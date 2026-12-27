# Workshop and robotics bench puzzles (TODO-NEXT DP-WO-1 to DP-WO-6)

The dream game's workshop and robotics bench (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first, the same way as the builder's
workshop (`planning/workshop-plan.md`), sawmill and mine puzzles. Not on the hub yet: the owner checks the feel first.

| TODO | Folder | Working title | Puzzle | Levels | Best result | What a solved level gives |
|---|---|---|---|---|---|---|
| DP-WO-1 | `games/bench-circuit/` | Circuit Bench | Lay wire and contacts on a peg board so lamps, motors and bells behave for every sensor state (BIG) | 30 | as few parts as the bench plan | a working gadget |
| DP-WO-2 | `games/bench-gears/` | Gear Train | Choose and flip wheels so the output turns at the right speed and way | 20 | fewest wheels | a drive unit |
| DP-WO-3 | `games/bench-salvage/` | Strip Down | Take a broken machine apart, tool by tool, to get the wanted parts out | 20 | fewest moves | a recovered part |
| DP-WO-4 | `games/bench-calibrate/` | Calibration Bench | Turn linked knobs until every needle sits on its mark | 20 | fewest clicks | a tuned instrument |
| DP-WO-5 | `games/bench-line/` | Robot Line | Choose stations along a belt and share out the jobs at the lowest cost (BIG) | 30 | lowest cost | a robot part |
| DP-WO-6 | `games/bench-wiring/` | Wiring Diagram | Rewire a tangled board to match its schematic with the least wire | 20 | least wire | a mended board |

How each differs from the site's other games: Circuit Bench is spatial routing with sensor contacts and short circuits (not logic gates, and not the free
circuit sandbox of Circuit Playground); Gear Train is ratios and turning direction; Strip Down is ordering removals (the reverse of Salvage Yard's
fitting); Calibration Bench is linked controls; Robot Line is sharing timed-free work between stations (not Assembly Line's belt routing);
Wiring Diagram reads a schematic (not Robot Repair Shop's probing).

## Shared
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py` are used unchanged.
- `shared/bench_core.py`, `shared/bench-words.js` and `shared/bench.css` are the only bench additions (reset message, done and locked wording, cog badges,
  a few drawing styles).

## Before putting them on the hub
`python3 scripts/register_game.py bench-<name>` per game, then add to `sw.js` the shared files the script does not list: `workshop_core.py`,
`bench_core.py`, `workshop-kit.js`, `bench-words.js`, `workshop-settings.js`, `workshop.css`, `bench.css`.
