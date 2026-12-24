# Query the Archive

Seed: `planning/query-the-archive-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (G2), owner-approved: "learn simple database queries by finding records in a space-station archive, no deletion allowed." Checked against `PLAYER-PROFILE.md`: coding and logic puzzles (yes), space stations and computers, a notebook that fills in, helper role, short wins, hint ladder, "more game than teaching", no timers, nothing lost. Personal project, no BCM tag, working title. One-line pitch: you are the new records clerk of Cinder Station; every request is a question for the Archive, and the answer is a query you write.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Seeded archive and twin, read-only guard, checker, chapter 1 (6 slips) with near-miss and safety proofs | Done |
| 2 | Clerk UI | Editor, clause chips, result table, slip stamp, save contract. Playable slice | Done |
| 3 | Chapters 2-4, drawer, hints | 18 more slips, Clause Drawer, hint ladder, three-goals strip | Done |
| 4 | Chapters 5-6 | 12 more slips (36 in all), grouping and joins. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with live-read sources, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag query-the-archive-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/query-the-archive/register.json`, then `scripts/register_game.py query-the-archive`).

## For the local AI (exact names; checked against the code)
- File map: `game.py` (entry: `handle(json) -> json`, `get_state()`, `load_state(d)`); engine modules in `ENGINE_MODULES` (top of `app-1-core.js`):
  `vocab archive sqltext explain guard slips_1..slips_6 slips check drawer hints achievements info record views`. Page: `index.html`, `style.css`
  (colours, kit), `style-archive.css` (slip, editor, result table, stacks), `settings.js`, `app-1-core.js app-2-desk.js app-3-panels.js
  app-4-kit.js app.js`, `pc-config.json` + `pc.js` + `pc.css` (`pc.html` is generated).
- The safety pieces: `guard.py` (text check, SQLite authorizer, step budget, row cap) and `archive.build` (`PRAGMA query_only`). Python's
  `sqlite3` is a separate Pyodide package: `app.js` calls `loadPackage("sqlite3")`. A new read function goes in `guard.FUNCTIONS`, never a write.
- Actions of `handle()`: `open`, `reset`, `slip {id}` (or `desk`), `next`, `draft {text}`, `search {text}`, `hint`, `use`, `fresh`. A refused request
  comes back as a normal view with `"ok": false`; an unknown action returns `{"error": ...}`.
- View keys (the whole reply): `ok message current slip editor result verdict stacks index drawer chips totals hint achievements
  achievements_summary goals info`.
- `get_state()` keys (only non-default ones; a fresh game is `{}`): `schema current filed drafts miss helped rungs clean unaided tidy clauses tables
  searches refused achievements_earned` (`achievements_earned` is written, never read back). A load never runs a saved query.
- A slip (`slips_N.py`): `id title tables ask wants ref hint near note` and `ordered: True` when `ref` has ORDER BY. After editing a slip or
  `vocab.py`, run the tests: they prove the reference passes, every `near` fails, both archives want different tables, and row order cannot change
  an answer. `near` queries must run without an error.
- Desktop changes: edit `pc-config.json`, `pc.css` or `pc.js`, then rebuild `pc.html` with `build("query-the-archive", cfg)` from
  `scripts/generate-pc-pages.py` (needed after every `index.html` change too).
- Do not: invent a view key or action, edit `pc.html` by hand, add a clock, randomness or timer, run a query on load, or tell anything by colour alone.
