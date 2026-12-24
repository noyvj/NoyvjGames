# Terminal Logs

Seed: `planning/terminal-logs-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (D6), owner-approved: "a choose-your-own-adventure told only through a computer terminal's logs and your commands." Checked against `PLAYER-PROFILE.md`: computers and science fiction, Lifeline-style branching story, a notebook that fills in, collecting and solving, quiet tragic-but-gentle characters (never an all-good hero), hint ladder, free rewinds, no timers, no visual novel, no on-screen death, coding and logic interest. Personal project, no BCM tag, working title. One-line pitch: you log in to the dead computer of a survey ship, read what the crew and the ship left behind, and choose which commands to run until you know what happened to the Anselm.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | File system, command rules, graph validator, first two directories (about 30 files) with tests | Done |
| 2 | Terminal UI | Terminal frame, command palette, file list, rewind, ship map, save contract. Playable slice | Done |
| 3 | The ship fills in | Remaining directories, scripts, forks, Archive Index, hint ladder, three-goals strip | Done |
| 4 | Endings | The five endings, par paths, final polish of the logs. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with live-read sources and fiction notice, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag terminal-logs-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/terminal-logs/register.json`, then `scripts/register_game.py terminal-logs`).

## For the local AI (exact names; every one was checked against the code)
- File map: `game.py` (actions, state, view), `shell.py` (the commands and `World`, the only judge), `fs.py` (directories, doors, the `f()` file
  record), `files_bin.py` `files_crew.py` `files_log.py` `files_mail.py` `files_tech.py` (the 140 files; `allfiles.py` loads them), `scripts.py`
  (14 scripts, 12 forks), `endings.py` (5 endings and the echo lines), `plan.py` (shortest way; par and hints), `hints.py`, `achievements.py`,
  `render.py` (ship map SVG), `info.py` (About), `validate.py` (proofs; tests only, the page does not load it). Page: `index.html`, `app-1-core.js`
  (shared object `window.TerminalLogsApp`, `send()`, `ENGINE_MODULES`), `app-2-term.js` (screen, buttons, keys, rewind), `app-3-panels.js` (stats,
  goals, map, hints, index, endings book), `app-4-kit.js` (About, achievements, What's New, tutorial), `app.js` (boot, difficulty), `settings.js`,
  `style.css`; Desktop: `pc-config.json`, `pc.css`, `pc.js`, `pc.html` (generated; rebuild with `build("terminal-logs", cfg)` from
  `scripts/generate-pc-pages.py` after any change to `index.html`).
- Actions of `handle()` (`{"action": ..., "level": "easy"|"normal"|"hard"}`): `open`; `command {text}`; `rewind {n}`; `hint`; `dismiss_intro`;
  `reset`. Commands: `list <dir>`, `read <path>`, `search <word>`, `unlock <door>`, `run <script> [choice]`, `send <ending>`, `help`.
- `get_state()` keys (non-default only, plus `schema`; a fresh game is `{}`): `history read ran endings rewinds hints intro_seen
  achievements_earned` (the last is written, never read back). Only commands that change the world go in `history`; it is replayed on load. Add a key
  only if `Game.load` checks it.
- Add a file: one `f(path, text, tags, door=..., made="script:choice")` call; paths are lower case. The count (140) is pinned in
  `tests/test_engine.py`; change the card blurb in `register.json` and the intro text too. An ending's `know` file must contain the words `send <id>`.
- A new script needs: an entry in `scripts.SCRIPTS`, a `bin/<name>.sh` file, and a file for each choice. A new door needs `fs.DOORS` and a key file
  that is readable without that door.
- Terms used everywhere: `("read", path)`, `("door", id)`, `("ran", script)`, `("fork", script, choice)`.
- Tests: `tests/test_engine.py` (reachability, endings, tone), `test_game.py`, `test_save.py`, `test_achievements.py`, `test_shell.py`,
  `test_desktop_boot.py`, `test_register.py`, `test_kit_browser.py`; browser tests copy `tests/test_example_browser.py`.
- Do not: add a clock, randomness or a timer; let the page judge a command; add words of gore or death in the present (a test bans them); put
  anything needed to play in a `tendd:` daemon line of `game.DAEMON` (the Story toggle hides those).

## Design notes (as built)
- History holds only first reads, unlocks, runs and sends, so it stays short (under 200) and "rewind to any step" is a list the player can see.
- Records (`read`, `ran`, `endings`) only grow, so rewinding never removes an achievement or an index tick.
- A sent ending closes the run (no more `run` or `send`; reading still works). "Quiet Archive" needs only the core door, so no run can be stuck.
- Par from a fresh game: seal 6, Relief Crew 8, Kept Safe 11, Long Return 13, Last Message 14.
- The hint ladder points at the next command toward the first unseen ending (`hints.ORDER`), then unread files; if a fork blocks it, at a rewind.
- Forks that no ending needs (purge-copies, incident, survey-data, heat, and nav-recal's choice) change the echo lines under an ending.
