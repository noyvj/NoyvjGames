# The Quiet Program

Seed: `planning/the-quiet-program-plan.md` (TODO QI-26, owner decisions 2026-10-12: Wick is steady and kind, a short line every Evening behind the
Story toggle). Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`; built 2026-12-25.
Read the plan first, then `BUILD-STATUS.md` here.

## One-line pitch
A failing network is held together by a gentle old program called Wick, and you are the one voice it listens to while it carries the last post.
Everything (Wick, the Harrow Net, its habits) is invented. Nothing timed, nothing lost, no luck, no self-harm or on-screen death words (a test
scans for them).

## Stack
- Pyodide Python, plain HTML/CSS with code-drawn SVG, no build step. Engine modules are plain Python with no DOM: `game.py` is the entry point
  (`handle(json) -> json`, plus `get_state()` / `load_state()` for the shared save widget); the `app*.js` files are glue only.
- No audio files.

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Net, link and beat rules, Wick faults, solver proof, chapter 1 (6 Evenings) with tests | Done |
| 2 | Evening UI | SVG net, advice lines, beat playback, Wick lamp, result card, Restore, save contract. Playable slice | Done |
| 3 | Chapters 2-3, fragments, hints | 12 more Evenings, memory fragments, net map, hint ladder, three-goals strip | Done |
| 4 | Chapters 4-5 and endings | 12 more Evenings (30 in all), Quiet Hours, three endings. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with the fiction note, What's New, confirm dialogs, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## The rules (code in `plan.py`)
- An Evening is a connected piece of the 14-station Harrow Net: lines are open, flaky (odd beats only) or down. Messages have one or two addresses
  and a last beat.
- A beat is a list of advice lines; Wick holds `hold` of them. Tokens: `s:A:sd>pl` send, `c:A:sd>pl` two copies (2 lines, two-address only),
  `r` Remember this, `n:sd-pl` nudge. One message per line per beat; a copy moves at most one hop a beat.
- Habits, listed per Evening and shown on the fault card: forgets (first line lost unless it is `r`; `r` covers that beat and the next), echo
  (each flicker used takes one line from the next beat), ignores (one named line needs a nudge earlier in the beat), shy (a beat with no movement:
  Wick moves the first waiting message along its first working line).
- Grade: delivered / mostly / quiet; any grade keeps the Evening if something was sent. A fragment only when delivered.
- Every Evening is open from the start. Endings open once `c5e6` is delivered.

## Difficulty (shared/difficulty.js; never changes the rules)
Easy: the whole pending beat is previewed in words; short-way mark at par+2. Normal: lines a habit would lose are tagged; mark at par. Hard: no
tags, "Can this still deliver?" says only yes or no. The choice is per browser, not in the save.

## For the local AI
- Map: `net.py` (stations, wiring), `wick.py` (habits' words, mood), `plan.py` (rules), `solver.py` (A*, fewest lines), `evenings_1.py`..`evenings_5.py`
  (data) and `evenings.py` (index), `hints.py`, `fragments.py` (40), `story.py` (Quiet Hours, endings), `achievements.py` + `achievements.json`
  (keep identical), `goals.py`, `info.py` (About), `render.py` (SVG), `view.py` (everything the page draws), `game.py` (actions, save).
- Page: `index.html`, `app-1-core.js` (engine module list: add a new .py there), `app-2-net.js` (net, advice buttons, pickers, keys),
  `app-3-panels.js` (stats, goals, hints, map, fragments, Quiet Hours), `app-4-kit.js` (About, achievements, difficulty, tutorial), `app.js`
  (boot), `style.css`, `settings.js`. Desktop: `pc-config.json`, `pc.css`, `pc.js`; `pc.html` is generated (`scripts/generate-pc-pages.py`), never
  edit it.
- Changing an Evening: edit its dictionary, then run `/usr/bin/python3 games/the-quiet-program/tools/solve.py <id>` and copy the `par` and `ref` it
  prints. `tests/test_evenings.py` fails if they are wrong or if a plan made without reading the habits still delivers everything.
  `tools/make_evenings.py` redraws all thirty from fixed seeds (about 2 minutes) and overwrites hand edits; titles and messages are in `tools/words.py`.
- Evening ids (`c3e5`) and station ids are in saves: never rename them. A saved plan is replayed, never trusted (`Game.load`); changing a net drops
  stored plans that no longer play.
- Only non-default fields are written; a fresh game saves as `{}`.
- Tests: `/usr/bin/python3 -m pytest games/the-quiet-program/tests`. Copy `tests/test_example_browser.py` for a browser test.

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag the-quiet-program-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/the-quiet-program/register.json`, then `scripts/register_game.py the-quiet-program`).
