# Binary Bakery

Seed: `planning/binary-bakery-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (G4), owner-approved: "a calm game where you build numbers from binary switches to fill orders." Checked against `PLAYER-PROFILE.md`: calm "routine you know by heart" feel, collecting every item (one of each bake), coding and maths interest, Unpacking-style calm, short wins building one bigger picture, three goals, easy to 100%, no timers, orders that never expire. Personal project, no BCM tag, working title. One-line pitch: a night bakery run by switches, where every order is a number and every number is a row of trays turned on or off.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Bit rows, order kinds, exhaustive solver, chapters 1-2 (14 slips) with proofs | Done |
| 2 | Counter UI | SVG counter, trays and switches, order spike, bell, save contract. Playable slice | Done |
| 3 | Chapters 3-5, Bake Book, hints | 21 more slips, Bake Book, shop front, hint ladder, three-goals strip | Done |
| 4 | Chapter 6 and Practice Counter | 7 more slips (42 in all), letter cakes and hex icing, seeded practice. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with live-read sources, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag binary-bakery-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/binary-bakery/register.json`, then `scripts/register_game.py binary-bakery`).

## For the local AI (exact names; checked against the code)
- File map: `game.py` (entry: `handle(json) -> json`, `get_state()`, `load_state(d)`); engine modules in `ENGINE_MODULES` (top of `app-1-core.js`, dependencies first): `bits slips orders_1..orders_6 orders solver customers render render_bakes hints achievements ../../shared/seed practice info bakebook state view`; page scripts `app-1-core.js app-2-counter.js app-3-panels.js app-4-kit.js app.js`, `index.html`, `style.css`, `settings.js`, `pc-config.json` + `pc.js` + `pc.css` (`pc.html` is generated).
- Actions of `handle()`: `open`, `reset`, `slip {id}`, `chapter {number}`, `flip {row, i}`, `clear`, `ring`, `next`, `hint`, `set_answer`, `practice_start {seed, trays}`, `practice_stop`. A refused request comes back as a normal view with `"ok": false` and a `message`; an unknown action returns `{"error": ...}`.
- View keys: `ok message counter spike totals tally hint book goals practice info achievements achievements_summary` (and `rang` after a right ring).
- `get_state()` keys (only non-default ones; a fresh game is `{}`): `schema current chapter work served first_ring best tally rungs practice seeds practice_full_hint achievements_earned` (`achievements_earned` is written, never read back).
- Slip ids `a1`-`a7` (4 trays), `b1`-`b7` (6), `c1`-`c7` (8), `d1`-`d7` (two bags and top-ups), `e1`-`e7` (broken trays), `f1`-`f7` (letter cakes, hex icing). A setting is a tuple of 0/1, biggest tray first. Right or wrong is decided only by `orders.filled()`.
- Bakes: `bakebook._BAKES` in order; slip n gives the next bake, and the last slip of each chapter gives two. Adding a slip changes that mapping, so add bakes with it.
- After editing any slip run the tests: the solver tries every setting and demands exactly one answer (at most two for two-bag slips).
- Browser keys: `binary-bakery:state` (local save), `binary-bakery:state-backup`, `binary-bakery:before-new`, `binary-bakery-helper-{sum,binary,sizes}`. Desktop changes: edit `pc-config.json`, `pc.css` or `pc.js`, then rebuild `pc.html` with `build("binary-bakery", cfg)` from `scripts/generate-pc-pages.py`.
- Do not: invent a view key or action, edit `pc.html` by hand, add a clock, randomness or timer, or tell anything by colour alone.
