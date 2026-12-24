# Circuit Playground

Seed: `planning/circuit-playground-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (G6), owner-approved: "a free sandbox for building circuits with live voltage readouts." Checked against `PLAYER-PROFILE.md`: electronics and physics named as interests, computers and science fiction, collecting every part, sandbox plus optional goals, three goals visible, easy to 100%, effects toggleable, "more game than teaching", no timers, nothing lost. Personal project, no BCM tag, working title. One-line pitch: a quiet workbench where you drop batteries, resistors, lamps and switches on a board, wire them up and read the volts and amps on every part, with small optional workbench jobs to give it direction.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Parts, nets, nodal solver, diode and capacitor steps, Kirchhoff property tests, reference circuits | Done |
| 2 | Bench UI | SVG board, part drawer, wire drawing, live readouts, undo and clear, save contract. Playable slice (the sandbox) | Done |
| 3 | Jobs and Discoveries | 30 Workbench jobs, 20 Discoveries, Workshop Wall, hint ladder, three-goals strip | Done |
| 4 | Parts and polish | Remaining parts (potentiometer, push button, capacitor Step), warnings, Parts Drawer. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with live-read sources, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag circuit-playground-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step, not yet run (`games/circuit-playground/register.json`, then `scripts/register_game.py circuit-playground`).

## For the local AI (exact names; checked against the code)
- Entry: `game.py` `handle(json) -> json`, `get_state()`, `load_state(d)`. Engine modules are listed in `ENGINE_MODULES` (top of `app-1-core.js`, dependencies first). Page scripts are glue only: `app-1-core.js`, `app-2-board.js`, `app-3-panels.js`, `app-4-jobs.js`, `app-5-kit.js`, `app.js`.
- Actions of `handle()`: `open`, `layout {cols}` (3, 4, 6), `place {kind, slot?}`, `remove {slot}`, `move {slot, to}`, `flip {slot}`, `value {slot, value}`, `toggle {slot}`, `hold {slot, down}`, `pot {slot, pos}`, `wire {a, b}` / `unwire {a, b}` (ends are "3a"), `step`, `discharge {slot}`, `undo`, `clear`, `job {id}`, `job_leave`, `job_fresh`, `hint`, `place_answer`, `reset`. A refused request is a normal view with `"ok": false`; an unknown action returns `{"error": ...}`.
- Rules: `parts.py` (14 types, values), `board.py` (24 spaces, wires, compact text), `solver.py` (exact nodal analysis with fractions, diode search, capacitor Step of 0.5 s), `readings.py` (words and warnings), `topology.py` + `checks.py` (job checks), `jobs_1..3.py` (30 jobs, each with `ref` and `near` boards), `discoveries.py` (20), `achievements.py` (manifest `achievements.json`), `hints.py`, `goals.py`, `wall.py`, `drawer.py`, `state.py` (save), `watch.py` (what gets counted), `view.py`, `render.py` + `symbols.py` (SVG).
- Desktop boot: `pc-config.json`, `pc.css` (scoped to the pc layout), `pc.js` (tutorial). `pc.html` is generated: never edit it; after changing `index.html` or `pc-config.json`, rebuild only this game with `build("circuit-playground", cfg)` from `scripts/generate-pc-pages.py`.
- About and records: `info.py` (every fact has a `sources.json` entry with its read date), `changelog.json`, `register.json`.
- Tests: `tests/` (`/usr/bin/python3 -m pytest -q games/circuit-playground`); browser tests are in `tests/test_example_browser.py`.
- A new job needs `ref` (must pass) and `near` (must fail). Do not put volts or rules into JavaScript, add a clock, randomness or audio files, or tell anything by colour alone.
