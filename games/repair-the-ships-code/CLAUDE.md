# Repair the Ship's Code

Seed: `planning/repair-the-ships-code-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (G1), owner-approved: "learn Python by fixing a starship's broken functions, with tests that go green as you fix each one." Checked against `PLAYER-PROFILE.md`: coding and logic puzzle games (yes), space and computers, helper and fixer role, short wins that build a bigger picture, hint ladder, easy-to-medium base difficulty, "more game than teaching", working it out themselves, no timers, nothing lost. Personal project, no BCM tag, working title. One-line pitch: the starship **Wren** is limping home on broken functions; open a system, read its failing tests, fix the code and watch the lights come back.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Sandbox runner with step budget, level format, checker, chapter 1 (6 levels) with fix, bug-diff and mutation proofs | Done |
| 2 | Editor UI | Editor, tests list, Run and Reset, ship cutaway, phone token mode, save contract. Playable slice | Done |
| 3 | Chapters 2-4, bestiary, hints | 18 more levels, Bug Bestiary, hint ladder, three-goals strip | Done |
| 4 | Chapters 5-6 and Home Run | 12 more levels (36 in all), final level. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with live-read sources, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag repair-the-ships-code-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/repair-the-ships-code/register.json`, then `scripts/register_game.py repair-the-ships-code`).

## For the local AI (exact names; checked against the code)
- File map: `game.py` (entry: `handle(json) -> json`, `get_state()`, `load_state(d)`); engine modules in `ENGINE_MODULES` (top of `app-1-core.js`,
  dependencies first): `sandbox_limits sandbox_nodes sandbox_calls sandbox run check levelkit levels_1 .. levels_6 levels tokens bestiary hints achievements
  state info view`; page scripts `app-1-core.js app-2-ship.js app-3-bench.js app-4-panels.js app-5-kit.js app.js`, `index.html`, `style.css`,
  `settings.js`, `pc-config.json` + `pc.js` + `pc.css` (`pc.html` is generated).
- **The sandbox rule:** player code is only ever run by `sandbox.py` (it walks the syntax tree itself). Never add `exec`, `eval`, `compile` or
  `runPython` of player text; never add `getattr` on a name the player chose. A new builtin or method goes in `sandbox_calls.py` with a size check, and
  a test in `tests/test_sandbox.py`.
- Actions of `handle()`: `open`, `level {id}`, `next`, `edit {code}`, `run {code}`, `reset`, `read {test}`, `swap {token, option}`,
  `line {key, option}`, `hint`, `apply`, `restart`. A refused request comes back as a normal view with `"ok": false`; an unknown action returns
  `{"error": ...}`.
- View keys: `ok message ship level hint stats tally bestiary goals achievements achievements_summary info`.
- `get_state()` keys (only non-default; a fresh game is `{}`): `schema current code fixed clean unaided tidy rungs attempt green careful tally
  achievements_earned` (`achievements_earned` is written, never read back). Loading never runs code.
- Level ids: `n1`-`n6`, `c1`-`c6`, `r1`-`r6`, `l1`-`l6`, `w1`-`w6`, `s1`-`s6`. A level is `level(...)` in `levels_N.py` (see `levelkit.py`): the broken
  `code`, `edits` (line number -> new text) and `tests` (first 5 shown). After editing one, run the tests: they prove the repair, that wrong repairs fail
  and that tap mode can reach it (`choices` gives whole-line options where swapping one word is not enough). Function names are unique across levels.
- `/usr/bin/python3` is 3.9 (tests) and Pyodide is newer: no `match`, no `X | Y` types.
- Browser keys: `repair-the-ships-code:state`, `:state-backup`, `:before-new`, `:mode` (type or tap). Desktop changes: edit `pc-config.json`, `pc.css`
  or `pc.js`, then rebuild `pc.html` with `build("repair-the-ships-code", cfg)` from `scripts/generate-pc-pages.py`.
- Do not: edit `pc.html` by hand, add a clock, randomness or timer, or tell anything by colour alone.
