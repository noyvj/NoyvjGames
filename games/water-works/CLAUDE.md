# Water Works

Seed: `planning/water-works-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (B4), owner-approved: "route clean water to villages with trade-offs between town, farm and wild land, shown from several people's points of view." Checked against `PLAYER-PROFILE.md`: water named as a caring topic, real-world games show several points of view, helper role, planning three steps ahead with no randomness, "fun that happens to be accurate", three goals, no timers, nothing lost. Personal project, no BCM tag, working title.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files (only `shared/sfx.js` cues, off by default). Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Flow model and judges | Graph, flow rule, voices and verdicts, plan enumerator, chapter 1 (7 valleys) with proofs | Done |
| 2 | Map UI | SVG map, buying links and parts, share dials, Voices panel with reasons, save contract. Playable slice | Done |
| 3 | Chapters 2-3 | 15 more valleys, farm and wild voices, Valley Atlas | Done |
| 4 | Chapters 4-5, hints, goals | 14 more valleys (36), downstream and dry years, Voices Book, hint ladder, three-goals strip, live facts. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, About with Sources, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit per milestone: `git commit -m "Milestone N: <name>"`. (No tags were made in the first build; the branch was built by an agent and merged.)
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/water-works/register.json`, then `scripts/register_game.py water-works`).

## Rules as built (read before changing anything)
- A valley is a one-way graph: `order` (river points and side pools, upstream first), `next[node]` (where leftover water goes), `channels`
  `(id, from, to, capacity, cost)`, `parts` (`("filter","filter",cost)`, `(id,"well","town"|"farm",yield,drawdown,cost)`,
  `(id,"reservoir",node,hold,release,cost)`), `supply`, `dry`, `budget`, `needs`, and the stored `common` / `fair` plans.
- A channel takes `water * dial // 100`, never more than it holds; dials are 0..100 in steps of 10 and a fork never passes 100.
- Town counts river water only with the filter, plus town wells. Farm = water at `farm*` nodes plus farm wells. Wild = water at `marsh` minus every
  well's drawdown. Downstream = water at `end`. Wary begins at `need - max(1, need // 4)`. Clerk: Content with a tenth of the budget left, Wary up to
  the budget, Troubled above it (buying stops at `budget * 3 // 2`).
- Stamps (nested): Settled = nobody Troubled in a normal year; Common ground = also nobody Troubled in a dry year; Fair share = also all Content in a
  normal year. Every valley has a dry year (chapter 5 halves the spring; earlier chapters are milder, the plan only named the toggle for chapter 5).
- "Both Years" counts only in chapter 5 (otherwise the first valley would earn it). Chapter n+1 opens at 5 settled in chapter n.
- The ladder aims at `common`, and at `fair` once the valley holds Common ground. Hard has no answer step; Easy opens two steps at once.

## For the local AI (exact names; checked against the code)
- File map: `game.py` (entry: `handle(json) -> json`, `get_state()`, `load_state(d)`); engine modules in `ENGINE_MODULES` (top of `app-1-core.js`,
  dependencies first): `model valleys_1..valleys_5 valleys people voices layout render hints achievements goals info state view`. Page scripts
  `app-1-core.js` (send, helpers) `app-2-map.js` (table, map, Works list) `app-3-panels.js` (voices, stats, goals, ladder, Atlas, Book, difficulty)
  `app-4-kit.js` (About, achievements, What's New, tutorial) `app.js` (boot, keys), plus `index.html`, `style.css`, `settings.js`, `pc-config.json`,
  `pc.js`, `pc.css` (`pc.html` is generated). Dev tools (never loaded by the page): `tools/plans.py`, `tools/design.py`.
- Actions of `handle()`: `open`, `reset`, `valley {id}`, `step {by}`, `next`, `buy {item}`, `remove {item}`, `dial {channel, value | by}`, `undo`,
  `restart`, `year {year}`, `hint`, `use`, `again`, `difficulty {level}`. A refused request is a normal view with `"ok": false` and a `message`; an
  unknown action returns `{"error": ...}`.
- View keys: `ok message valley map spoken hint chapters totals atlas book goals info achievements achievements_summary difficulty`.
- `get_state()` keys (only non-default ones; a fresh game is `{}`): `schema current drafts records tally water rungs achievements_earned`
  (`achievements_earned` is written, never read back). `records[valley]` holds witness PLANS (`stamp met cheap both`), judged again on load.
- Ids: valleys `v01`..`v36`; channel ids `a b c d m`; part ids `filter wellt wellf res`. People: `people.PEOPLE`, one per valley in order.
- Changing a valley's numbers: edit `valleys_N.py` (or `tools/design.py` and rerun it, which rewrites all five), then run the tests: they try every
  plan, require 1 to 40 Fair share outcomes and check the stored `common` and `fair` plans are the cheapest.
- Browser keys: `water-works:state`, `water-works:state-backup`, `water-works:before-new`, `water-works-{text-scale,reduced-motion,high-contrast,glow,flow}`,
  `difficulty:water-works`. Desktop changes: edit `pc-config.json`, `pc.css` or `pc.js`, then rebuild `pc.html` with `build("water-works", cfg)` from
  `scripts/generate-pc-pages.py`.
- Do not: invent a view key or action, edit `pc.html` by hand, add a clock, randomness or timer, tell anything by colour alone, or add a real-world
  claim without a source in `sources.json` and `info.py`.

## Map of the folder
`model.py` rules; `valleys.py` + `valleys_1..5.py` data; `people.py`, `voices.py` words; `layout.py`, `render.py` SVG; `hints.py`, `goals.py`,
`achievements.py`, `info.py`; `state.py` records and save; `view.py` builds the reply; `game.py` entry point.
