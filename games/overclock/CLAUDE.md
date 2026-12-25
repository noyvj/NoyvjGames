# Overclock

Plan: `planning/overclock-plan.md` (its **Reframe** section at the top wins). Personal project, no BCM tag, working title.
Read the plan, then `BUILD-STATUS.md` here.

## One-line pitch
A space skill-tree arcade puzzle: arrange modules on your ship's Reactor Ring, watch what the enemy will do next, swap and
overclock to fire the right thing at the right time, and unlock more modules in a skill tree. Short scored runs of authored
sectors. **No deck, no randomness, no permadeath** (the owner dislikes roguelikes and deck-builders).

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM: `game.py` is the entry point
  (`handle(json) -> json`, plus `get_state()` / `load_state()` for the shared save widget); the `app*.js` files are glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100%. There is no random source at all.

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Reactor Ring engine | Ring rules, content as JSON with validation | Done (2026-12-24) |
| 2 | Sectors, runs and score | 12 sectors, refit and fight flow, score, medals, solver and reference plans | Done (2026-12-24) |
| 3 | Skill tree and save | Cores, unlocks, `get_state`/`load_state` | Done (2026-12-24) |
| 4 | Playable page | First complete game in the browser | Done (2026-12-24) |
| 5 | Settings and confirm | Effect toggles, difficulty, confirm dialogs, story off by default | Done (2026-12-24) |
| 6 | Achievements and changelog | 15 achievements, What's New, collection | Done (2026-12-24) |
| 7 | Onboarding | Opening screen, tutorial, About, keyboard help, hints on request | Done (2026-12-24) |
| 8 | Mobile, accessibility, performance | 320px, dock, list view, screen reader, timing | Done (2026-12-24) |
| 9 | Hub registration | Separate step: `scripts/register_game.py overclock` | Not started |
| 10 | Opt-in leaderboard | `overclock/total_score` in `app/boards.py`, `shared/leaderboard.js` | Done (2026-12-24) |
| 11 | Pass 2 | Desktop boot, more content | Desktop boot done (2026-12-24); more content not started |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag overclock-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/overclock/register.json`, then `scripts/register_game.py overclock`).

## Leaderboard and Desktop boot
- Board: the best score of each sector added up (`progress.total_score()`), all-time only, reported from `app-5-kit.js`; nothing is sent unless the box in the sector chart is ticked.
- Desktop: `pc.html` is generated (`scripts/generate-pc-pages.py`) from `index.html` + `pc-config.json`; layout in `pc.css`, its tutorial in `pc.js`. Sector chart or enemy on the left,
  ring on the right, actions, last turn and module shelf in the side column.

## For the local AI
- Read only the file you are changing. Every file is kept small (`shared/tests/test_game_file_sizes.py`).
- Page: `index.html`, `style.css` (page), `ring.css` (fight and ring), `card.css` (cards, gauge, drag, sheet), `phone.css`,
  `settings.js` (switches), `app.js` (boot), `app-1-core` helpers, `-2-ring`, `-3-fight`, `-4-panels`, `-5-kit` (difficulty,
  effects, achievements, What's New), `-6-help` (tutorial, keys). A new `.py` module goes in `ENGINE_MODULES` (`app-1-core.js`).
- Desktop only: `app-7-desk` (keys, undo, next three), `-11-catalogue`. Phone only (Classic, 600px or less): `-12-phone`
  (drag, ring size, intent preview, lock-in, vibration, fast fights), `-13-sheet`, `-14-slide`. Both: `-8-gauge` (heat),
  `-9-card` (Desktop hover card), `-10-drag` (drag, wheel).
- `look.py`: read-only questions (`A.peek`: slot, intent, arrange, catalogue). It must never change the game.
- A drag or swipe may only swap (free between fights, undoable in a fight); Overclock on a phone needs a slide or two presses.
- Views: `view.py`, `words.py`, `goals.py`, `achievements.py` (+ `achievements.json`), `hints.py`, `search.py`.
- Browser tests start from `tests/test_example_browser.py`.
- Numbers and text of modules, enemies, sectors, ships and tree nodes are in `content/*.json`, never in code.
- Rules: `engine.py`. Sector runs and score: `run.py`. Medals, cores, tree: `progress.py`. The page's requests: `game.py`.
- After changing a number in `content/`, run `/usr/bin/python3 games/overclock/tools/solve.py` to rebuild the reference plans,
  then `/usr/bin/python3 -m pytest -q games/overclock/tests`.
- Never add a random source, a timer or anything that can be missed or lost.
