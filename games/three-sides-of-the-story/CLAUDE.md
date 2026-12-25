# Three Sides of the Story

Seed: `planning/three-sides-of-the-story-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`; built 2026-12-25.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
One dry week in the invented river town of Calder Weir, lived three times (Ilse the fruit farmer, Dev the water engineer, Rosa the clinic nurse), then a
short Council. A text-thread format like Stranded: no portraits or sprites (the owner bans visual novels). Each person is partly right; nobody wins.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM: `game.py` is the entry point (`handle(json) -> json`, plus
  `get_state()` / `load_state()` for the shared save widget); the `app*.js` files are glue only.
- No audio files. Nothing timed, nothing lost, no luck.

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Graph walker, stats, fixed events, ledger and reachability validators, Ilse's view | Done |
| 2 | Thread UI | Message thread, choices, week map, rewind, reservoir gauge, save contract | Done |
| 3 | Dev and Rosa | The other two views, fixed events told three ways, Compare, hint ladder, goals strip | Done |
| 4 | Council | The Council meeting (8 scenes), 12 endings, notebook | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with sources, What's New, keyboard help, light theme | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html` | Done |

## Rules of the story (code in `graph.py`, `game.py`)
- A thread is its list of answer numbers, replayed. Three views of 14 scenes (two a day), the Council 8 (day 7). Four threads, all open from the start.
- Stats per thread: reservoir (starts 31), trust, fairness. The reservoir shown = this thread's own changes plus the other views' changes made on
  earlier days (the Council counts all). `needs` may only ask about trust, fairness or this thread's flags, so other threads never lock an answer.
- A line `[speaker, text, "thread:flag"]` is said only if that flag is on that thread's current path ("!" negates). That is how threads echo each other.
- Ten fixed events happen on the same day in all three views; the News line follows the reservoir bucket (high 30+, middle 27-29, low).
- Compare shows a side only after that moment was met there. Collected things (scenes, endings, versions, cards, compared) never roll back.
- Difficulty (per browser, not saved) changes only what is shown: Easy shows each answer's effect, Hard hides numbers and closed answers.

## For the local AI
- Map: `graph.py` (walker), `views_ilse.py` / `views_dev.py` / `views_rosa.py` / `council.py` (all story text), `events_week.py` + `events.py` (the ten
  moments), `story.py`, `notebook.py`, `cards.py` + `sources_read.py` (fact cards and their pages), `achievements.py` + `achievements.json` (keep
  identical), `info.py` (About), `render.py` (town, gauge, marks), `view.py` (what the page gets), `game.py` (actions, hints, save), `ledger.py` and
  `reach.py` (the proofs; `reach.py` also finds hint routes).
- Page: `index.html`, `app-1-core.js` (engine module list: add a new .py there), `app-2-thread.js` (messages, answers, map, gauge, keys),
  `app-3-panels.js` (stats, goals, hints, Compare, Notebook, cards), `app-4-kit.js` (About, achievements, difficulty, tutorial), `app.js` (boot),
  `style.css`, `settings.js`. Desktop: `pc-config.json`, `pc.css`, `pc.js`; `pc.html` is generated (`scripts/generate-pc-pages.py`), never edit it.
- Scene ids (`dev-3a`), ending ids, event ids, card ids and achievement ids are in saves: never rename them. Adding, removing or reordering a scene's
  choices changes what stored answer numbers mean; append new choices at the end.
- A new world fact goes in a scene's `facts` so `tests/test_stories.py` can check no two threads disagree. No words from its BANNED list.
- A new fact card needs a page read, an entry in `sources_read.py`, the same page in `sources.json`, and a scene that names the card.
- A save is replayed, never trusted (`Game.load`). Only non-default fields are written; a fresh game saves as `{}`.
- Tests: `/usr/bin/python3 -m pytest games/three-sides-of-the-story/tests`. Copy `tests/test_example_browser.py` for a browser test.

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag three-sides-of-the-story-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/three-sides-of-the-story/register.json`, then `scripts/register_game.py three-sides-of-the-story`).
