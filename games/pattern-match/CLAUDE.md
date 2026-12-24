# Pattern Match

Seed: `planning/pattern-match-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (G3), owner-approved: "learn regular expressions by filtering garbled transmissions." Checked against `PLAYER-PROFILE.md`: coding and logic puzzles (yes), space and computers, short wins, a notebook or shelf that fills, hint ladder, "more game than teaching", working it out themselves, no timers, nothing lost. Personal project, no BCM tag, working title. One-line pitch: signals arrive from the dark half-eaten by noise; write a short pattern that catches the real messages and lets the static fall through.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Matcher with step budget, conformance tests against `re`, tape checker, chapter 1 (6 tapes) with tempting-wrong proofs | Done |
| 2 | Receiver UI | Pattern field, live marking, status words, signal log, save contract. Playable slice | Done |
| 3 | Chapters 2-4, toolbox, hints | 18 more tapes, Toolbox, hint ladder, three-goals strip | Done |
| 4 | Chapters 5-6 and Practice Static | 12 more tapes (36 in all), extract tapes, seeded practice. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with live-read sources, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag pattern-match-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/pattern-match/register.json`, then `scripts/register_game.py pattern-match`).

## Map of the folder
- Rules: `matcher.py` (own regex subset, step budget), `check.py` (is a tape cleared), `tapes_1..6.py` + `tapes.py` (36 tapes), `gen.py` (Practice
  Static), `toolbox.py`, `achievements.py`, `goals.py`, `render.py` (sky SVG), `info.py` (About), `game.py` (entry point and save).
- Page: `index.html`, `app-1-core.js` .. `app-4-kit.js`, `app.js`, `style.css`, `settings.js`; Desktop: `pc-config.json`, `pc.css`, `pc.js`, `pc.html`
  (generated; never edit by hand).
- A tape dictionary: `keep`, `drop`, `hidden_keep`, `hidden_drop`, `ref` (the answer shown), optional `short` (shortest known pattern: it sets par),
  `wrong` (tempting patterns that must fail), texts, and for Pull It Out `labels` with keep lines as (line, value, ...).
- After changing a tape run `tools/shortest.py` and `tests/`: a shorter pattern it prints must be added as `short` or blocked with a new drop line.
