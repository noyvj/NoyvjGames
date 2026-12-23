# Robot Repair Shop build status (handoff file)

Updated after every milestone. Read `planning/robot-repair-shop-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine and checker (2026-12-24): `rules.py` (bays, parts, faults, chains), `solver.py` (what the probes still allow, exhaustive par and best probe), `robot_kit.py`, `robots_1.py` (shelf 1, 6 robots), `robots.py`, `tools/consistent.py`, tests (proofs: stored fix unique, par exact, best plan always within par).
- M2 Bay UI (2026-12-24): `index.html`, `style.css`, `settings.js`, `app-1-core.js`, `app-2-bench.js`, `app-3-panels.js`, `app.js`, `game.py`, `state.py`, `view.py`, `render.py`, `render_bay.py`, favicon, browser helpers. Cables move by click, drag, number keys or lists; probe buttons; Test Rig; probe log; save contract.
- M3 Shelves 2-4 (2026-12-24): `robots_2.py` to `robots_4.py` (24 robots), `gifts.py` (24 gifts so far; Chalk Notes, Stethoscope, Twin Probe are tools), `friends.py` (visit queue, door, collect), Friends panel, door card, Twin Probe and Chalk Notes. Shelf n+1 opens at 4 of 6. The Stethoscope button comes with the hint ladder (M4).
- M4 Shelves 5-6 (2026-12-24): `robots_5.py` (chains), `robots_6.py` (six wires, all parts): 36 robots, 36 gifts, `hints.py` (nudge, hint, answer with faint ghost cables and "Wire it for me"; Stethoscope), `goals.py` (three goals). Difficulty is in the engine; the picker is mounted in M5. First complete game.
- M5 Standard kit (2026-12-24): opening screen, tutorial, About (`info.py`, `sources.json`: three Wikipedia pages read 2026-12-24), What's New (`changelog.json`), keyboard help, confirm dialogs, difficulty picker, light theme, accessibility.
- M6 Achievements (2026-12-24): `achievements.py`, `achievements.json` (14), panel, count on the button, toast, share hooks, `achievements_earned` written only. Reachability test plays all 36 robots on Easy, Normal and Hard.

- M7 Desktop boot and wrap-up (2026-12-24): `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, `register.json` (with smoke actions), docs, changelog. Scripted pass at 1440x900 and 360x740 on both pages: no script errors, no sideways scroll, no page scroll on Desktop.

## Next
- Hub registration only: `scripts/register_game.py robot-repair-shop`, which also precaches the game's files (including `achievements.json`, `changelog.json`, `sources.json`).

## Open problems / notes
- "Right First Time" is "fixed on the first Test Rig run" (the plan says "with one rewire").
- The few-probes tag means: first Test Rig run right, probes at or under par, no hint, answer or Stethoscope.
- Not checked: a real phone's touch dragging, a screen reader walk.
