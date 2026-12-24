# Orbit Maths

Seed: `planning/orbit-maths-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (G5), owner-approved: "short maths puzzles in a rocket-launch frame (ratios, speeds, fuel)." Checked against `PLAYER-PROFILE.md`: maths, physics and space are named interests, short wins building into a bigger picture, working it out themselves, "more game than teaching", easy-to-medium base difficulty, hint ladder, no timers (a launch has no countdown to beat), nothing lost. Personal project, no BCM tag, working title. One-line pitch: a small launch team has one rocket to get right, and every number on the checklist is a short puzzle you can solve with a pencil and a calm head.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Sheet format, exact checker, units checker, sufficiency lint, stage 1 (8 sheets) with proofs | Done |
| 2 | Sheet UI | Sheet layout, number pad and dial, calculator panel, method reveal, pad view, save contract. Playable slice | Done |
| 3 | Stages 2-4, notebook, hints | 24 more sheets, Notebook, hint ladder, three-goals strip | Done |
| 4 | Stage 5 and the launch | 8 more sheets (40 in all), Practice Pad, launch reveal. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with live-read sources, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test; Real figures sheets | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag orbit-maths-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/orbit-maths/register.json`, then `scripts/register_game.py orbit-maths`).

## For the local AI (exact names; checked against the code)
- File map: `game.py` (entry: `handle(json) -> json`, `get_state()`, `load_state(d)`); engine modules in `ENGINE_MODULES` (top of `app-1-core.js`, dependencies first): `units check calc facts sheets_base sheets_s1..s5 sheets_real catalog gen practice render rocket sheet_view notebook hints achievements info` (plus `seed.py` from `shared/`, listed in `SHARED_MODULES`). Page scripts `app-1-core.js app-2-sheet.js app-3-panels.js app-4-kit.js app.js`, `index.html`, `style.css`, `settings.js`; Desktop `pc-config.json` + `pc.js` + `pc.css` (`pc.html` is generated).
- Sheet ids: `p1`-`p8` (Pad), `l1`-`l8` (Liftoff), `b1`-`b8` (Burn), `o1`-`o8` (Orbit), `t1`-`t8` (Transfer), `r1`-`r12` (Real figures), `x:<stage 0-4>:<n>` (practice).
- Actions of `handle()`: `open`, `reset`, `sheet {id}`, `next`, `answer {text | option}`, `peek`, `hint`, `calc {text}`, `practice {stage 1-5}`, `practice_next {stage}`, `practice_seed {text}`, `practice_new`, `launch`, `difficulty {level}`. A refused request comes back as a normal view with `"ok": false`; an unknown action returns `{"error": ...}`.
- View keys (the whole reply): `ok message sheet stages totals pad practice launch real calc goals notebook pages difficulty hint hints_used achievements achievements_summary info`.
- `get_state()` keys (only non-default ones; a fresh game is `{}`): `schema current ticked first tries peeked rungs hints_used practice practice_first launched answers_seen achievements_earned` (`achievements_earned` is written, never read back).
- A sheet: see `sheets_base.py`. The `answer` literal is worked by hand and the tests hold `expr` to it; the last `method` line must contain it; mixed units need a `reminders` line; unused givens must be listed in `decoys`. A new figure goes in `facts.py` with its source and date, and in `sources.json`.
- Browser keys: `orbit-maths:state`, `orbit-maths:state-backup`, `orbit-maths:before-new`. Desktop changes: edit `pc-config.json`, `pc.css` or `pc.js`, then rebuild `pc.html` with `build("orbit-maths", cfg)` from `scripts/generate-pc-pages.py`.
- Do not: invent a view key or action, edit `pc.html` by hand, add a clock, randomness or timer (the Practice Pad uses `shared/seed.py`), or tell anything by colour alone.
