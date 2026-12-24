# Last Line

Seed: `planning/last-line-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Classic tower defense: place and upgrade defenses along a winding path against escalating waves; chase a personal-best wave-survived count. Arcade-strategy fun, leaderboard-friendly, no narrative or lesson. Fun-first; no BCM tag.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Seeded maze generator | `base_maze`, connectivity, braiding, pads, gates, property tests, timing report. Text/ASCII print of a map | Done: `grid.py`, `maze.py`, `pads.py` (+ `tools/mapdump.py`); property tests (LASTLINE_FULL=1 for 10,000 seeds); about 23 ms median per map in CPython |
| 2 | Living hedge + forecast | `hedge_state`, `repair`, novelty check, forecast markers, tests over 1,000 seeds x 200 waves | Done: `hedge.py` (repair, length bounds, odd-wave novelty rule keeps random access), `forecast()`; `tests/test_hedge.py` |
| 3 | Wave resolver | `resolve_wave` (fixed-step sim inside), one placeholder tower and enemy, event log. Tests: determinism, bounded log | Done: `sim.py` (whole-number fixed steps, event log with a frame every 2 ticks), `content.py` + `towers.json` / `enemies.json` |
| 4 | Board UI + replay | DOM grid, pads, build/sell, forecast display, Send wave, log replay with 1x/2x/4x/pause/skip | Done: `index.html`, `board.css`, `app-*.js`, `run.py`, `view.py`, `game.py`; replay with 1x/2x/4x, pause, skip |
| 5 | Endless run + save | Rosters (3 towers, 4 enemies), economy, lives, endless scaling, `{meta, run}` save with seed + wave, shared save widget. **First complete, playable game** | Done: 3 towers and 4 enemies, economy, endless scaling, `{meta, run}` save, shared save widget, mobile dock and HUD, `tools/bot.py` (balance). **First complete playable game** |
| 6 | Settings + confirm + content JSON | As baseline milestone 4 | Done: settings (text size, board and replay toggles, replay speed, health numbers, motion, contrast, theme), confirm dialogs for sell / new run / erase, `towers.json`, `enemies.json`, `waves.json` checked on load |
| 7 | Campaign | Level list with authored seeds and parameters, stars, level select, mechanics introduced every fifth level | Done: 12 gardens in `levels.json` (twin gates at 5, raised plinths at 10), stars by lives kept, `shared/level-select.js`; every level three-star proved by `tools/solve_campaign.py` plans replayed in tests |
| 8 | Leaderboard | Register the board in `app/boards.py`, `shared/leaderboard.js` include, run-end report, opt-in copy | Done: `last-line/endless_best_wave` (weekly, all-time), posted when an endless run ends (tower falls, or another run replaces it), only if the box is ticked. Plus Easy/Normal/Hard (`shared/difficulty.js`): starting lives only |
| 9 | Achievements + changelog | As baseline milestone 5 | Done: 18 achievements (`achievements.py`, `achievements.json`), panel, toast, `changelog.json` and What's New |
| 10 | Onboarding + mobile + perf | As baseline milestone 6; the tutorial must teach the forecast markers | Done: tutorial teaching the forecast marks, About, opening screen, keyboard help, mobile dock and HUD, 320px check, Desktop boot (`pc.html`), worst-case perf tests, browser tests. Feedback uses the shared Report a problem and opening-screen Feedback |
| 11 | Hub integration + ship | As baseline milestone 7 | Not started |
| 12 | Pass 2 | Prune verb, more towers and enemies, scouting upgrade, second growth style, optional weekly seed board, visual pass | Not started |

## Difficulty
Easy, Normal, Hard (`shared/difficulty.js`, remembered by the page; the `difficulty` action tells the engine). It changes the starting lives and nothing else (`run.lives_for`), so
the stored three-star plans hold on every level (tested). A run that has not started takes the choice at once; a run under way keeps its own, saved as `difficulty`.

## File map
- Engine (no DOM): `grid.py`, `maze.py`, `pads.py`, `hedge.py`, `waves.py`, `sim.py`, `run.py`, `campaign.py`, `progress.py`, `achievements.py`, `info.py`, `view.py`, `content.py`; `game.py` is the entry point. Seeds come from `shared/seed.py`, loaded into Pyodide by `app.js`.
- Data: `towers.json`, `enemies.json`, `waves.json`, `levels.json` (flat in this folder, not `content/`, so the hub's precache picks them up).
- Page: `index.html`, `style.css`, `board.css`, `settings.js`, `app-1-core.js` ... `app-6-kit.js`, `app.js`. `pc.html` is generated from `index.html` + `pc-config.json` (never edit by hand).
- Tools: `tools/bot.py` (greedy player, balance), `tools/solve_campaign.py` (writes `tests/plans.json`, the three-star proofs: re-run after any change to towers, enemies, levels, the generator or the simulator), `tools/mapdump.py`.
- Tests: `/usr/bin/python3 -m pytest -q games/last-line/tests`; `LASTLINE_FULL=1` runs the 10,000-seed and 1,000 x 200 property runs (about 6 minutes).

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag last-line-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/last-line/register.json`, then `scripts/register_game.py last-line`).

## For the local AI
- Read only the file you are changing. Every file is kept small (`shared/tests/test_game_file_sizes.py`).
- Rules of building and sending: `run.py`. The page's requests: `game.py`. Numbers of towers, enemies, waves and gardens are in the `.json` files, never in code.
- A new `.py` module must be listed in `ENGINE_MODULES` in `app-1-core.js`. Never edit `pc.html` by hand.
- Browser tests start from `tests/test_example_browser.py`.
- After changing towers, enemies, levels, the maze or the simulator, run `tools/solve_campaign.py`, then `/usr/bin/python3 -m pytest -q games/last-line/tests`.
- Never add a timer, anything that can be missed, or a difficulty rule that changes more than the starting lives.
