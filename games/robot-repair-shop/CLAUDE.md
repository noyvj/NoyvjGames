# Robot Repair Shop

Seed: `planning/robot-repair-shop-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (B2), owner-approved: "fix quirky robots by solving their fault puzzles; each repaired robot becomes a friend that gives you a gift later." Checked against `PLAYER-PROFILE.md`: robots, a helper and healer role, collecting one of each, quiet tragic-but-gentle characters with a robot that shows feeling, short wins into a slow arc, three goals, no timers, nothing lost, friendly welcome-back. Personal project, no BCM tag, working title. Related but distinct from Station Medic (hidden-cause deduction over patients) and Robot Script (programming): here each robot is a small wiring puzzle.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files; the only sound is the optional shared chimes (AU-3: shared/sfx.js + shared/sfx-cues.js, off by default, no game code). Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine and checker | Wiring model, probes, parts, consistent-wiring search, shelf 1 (6 robots) with proofs | Done |
| 2 | Bay UI | SVG patch bay, probe buttons, cable dragging and keyboard, Test Rig, save contract. Playable slice | Done |
| 3 | Shelves 2-4 | 18 more robots, inverters and stuck wires, Friends shelf and visit queue | Done |
| 4 | Shelves 5-6, gifts, hints, goals | 12 more robots (36), 36 gifts, hint ladder, three-goals strip. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, About with Sources, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag robot-repair-shop-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/robot-repair-shop/register.json`, then `scripts/register_game.py robot-repair-shop`).

## For the local AI (exact names; checked against the code)
- Entry: `game.py` `handle(json) -> json`, `get_state()`, `load_state(d)`. Engine modules are listed in `ENGINE_MODULES` (top of `app-1-core.js`, dependencies first). Page scripts are glue only: `app-1-core.js`, `app-2-bench.js`, `app-3-panels.js`, `app-4-kit.js`, `app.js`.
- Actions of `handle()`: `open`, `pick {robot}`, `next`, `press {cmd, also?}` (also = Twin Probe tool), `plug {bay, socket, port}`, `part {bay, port, part}` (part: inverter bypass buffer, or "" to take out), `test`, `restart`, `visit {robot}`, `hint`, `apply_fix`, `listen {port}`, `difficulty {level}`, `reset`. A refused request is a normal view with `"ok": false` and a `message`; an unknown action returns `{"error": ...}`.
- Rules live in `rules.py` (bays, parts, faults, chains), the probe reasoning and par in `solver.py`, robot data in `robots_*.py`, gifts and tools in `gifts.py`, the visit queue in `friends.py`, achievements in `achievements.py` (manifest `achievements.json`, a test keeps them equal), the hint ladder in `hints.py`, the three goals in `goals.py`, save checks in `state.py`, the view in `view.py`, drawings in `render.py` / `render_bay.py`.
- Desktop boot: `pc-config.json` (windows, toolbar, zones), `pc.css` (every rule scoped to the pc layout), `pc.js` (tutorial steps). `pc.html` is generated: never edit it; after changing `index.html` or `pc-config.json`, rebuild only this game with `build("robot-repair-shop", cfg)` from `scripts/generate-pc-pages.py`.
- About and records: `info.py` (every fact has a `sources.json` entry with the date it was read), `changelog.json`, `register.json` (hub registration, not yet run).
- Tests: `tests/` (`/usr/bin/python3 -m pytest -q games/robot-repair-shop`); browser tests copy `tests/test_example_browser.py`.
- Do not: put the number of a robot, port or gift into JavaScript, edit `pc.html` by hand, decide in JavaScript what a command does, add a clock, randomness or timer, or tell anything by colour alone.
