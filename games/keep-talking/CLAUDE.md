# Keep Talking (in the game: Tern Locker)

Seed: `planning/keep-talking-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (E1), owner-approved: "two players each see half of a puzzle and have to talk it out (voice or text in whatever app they already use), joined by an invite link." Checked against `PLAYER-PROFILE.md`: loved Keep Talking and Nobody Explodes for how people communicate badly, Among Us banter, co-op where two friends fix one problem, optional friend ties, helper role, no timers, no chat built in, no mandatory friend feature. Personal project, no BCM tag, working title. One-line pitch: one player holds the control panel, the other holds the manual, and neither can solve the vault door alone.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Seed to job, Wires and Symbol Pad generators, information-split proofs, 12 jobs with tests | Done |
| 2 | Solo UI | Panel and Manual screens, Pim, solo roles, answer entry, save contract. Playable slice (solo) | Done |
| 3 | More modules | Dials, Lamps, Maze, 24 more jobs (36 in all), hint ladder, three-goals strip. First complete game | Done |
| 4 | Invite links | Invite link parsing, role choice, two-browser play, tamper-proof link validator, Endless mode | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag keep-talking-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/keep-talking/register.json`, then `scripts/register_game.py keep-talking`).

## For the local AI (exact names)
- File map: `game.py` (actions, state, view), `jobs.py` (chapters, titles, job codes, which seed makes which module), `kind_lines.py`, `kind_keys.py`,
  `kind_dials.py`, `kind_lamps.py`, `kind_cross.py` (one module kind each: `generate`, `solve`, `view_panel`, `view_manual`, `entry`, `questions` for Pim,
  `hints`), `words.py` (shape names), `invite.py` (link and code reader), `achievements.py`, `info.py` (About). Page: `index.html`, `app-1-core.js`
  (shared object `window.KeepTalkingApp`, `send()`, `ENGINE_MODULES`), `app-2-draw.js` (all SVG), `app-3-bench.js`, `app-4-kit.js`, `app.js` (boot,
  invite link, difficulty), `settings.js`, `style.css`; Desktop: `pc-config.json`, `pc.css`, `pc.js`, `pc.html` (generated; rebuild with
  `build("keep-talking", cfg)` from `scripts/generate-pc-pages.py`).
- Actions of `handle()`: `open`; `job {id}` ("c1j1".."c6j6" or "e:CODE"); `step {by}`; `next`; `module {i}`; `seat {mode, seat}`; `join {code, role}`;
  `practice`; `code {code}`; `ask {q}`; `answer {value}`; `hint`; `dismiss_intro`; `reset`. A refused request returns a view with `"ok": false`.
- `get_state()` keys (non-default only, plus `schema`; a fresh game is `{}`): `current module mode seat solved asked rungs tries pim_questions
  next_code intro_seen achievements_earned` (the last is written, never read back). Add a key only if `Game.load` checks it.
- Answers are strings: lines "3"; keys "bell,anchor,eye,comet"; dials "3,0,5"; lamps "472"; cross "UURRU".
- A new module kind needs the functions above, an entry in `jobs.KINDS`, a pattern in `game._ANSWER_OK`, a drawing in `app-2-draw.js` and its name in
  `ENGINE_MODULES`.
- Tests: `tests/test_engine.py` (every module has one answer that needs both halves), `test_game.py`, `test_achievements.py`, `test_shell.py`,
  `test_desktop_boot.py`, `test_register.py`, and the browser tests `test_browser.py`, `test_kit_browser.py`, `test_example_browser.py`.
- Do not: change what a seed generates (two players' halves and saved progress depend on it; bump `jobs.VERSION` if you must); send a seat the other
  half or the answer; let difficulty change a puzzle; add a clock, `random`, a timer, chat or any network call for play.

## Design notes (as built)
- The puzzle is a pure function of the job code, so no server is needed: each device makes both halves and shows only its own.
- **The information split is proved** by swapping halves across thousands of seeds (`test_engine.py`): neither the panel nor the manual alone settles
  the answer. Plate Crossing also requires that another rule sheet would give the same floor a different single route.
- **Friend achievements** ("Together", "Five Together") count jobs opened from a two-player seat, which one person can do with two screens, so 100%
  never needs a partner.
- Module kinds differ from the plan's table only in detail: "Wires" became Tie Lines (clues, not an ordered rule list), "Symbol Pad" Stamp Keys,
  "Maze" Plate Crossing (safe marks, not hidden walls).
