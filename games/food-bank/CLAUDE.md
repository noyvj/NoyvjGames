# Food Bank

Seed: `planning/food-bank-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first, then `BUILD-STATUS.md` here.

## One-line pitch
Stock the shelves, pack the boxes and plan the deliveries for one week so that every household gets what it needs, on a budget that never quite
stretches. Invented pantry (Larch Street), invented people, real diet categories, no timers, nothing lost.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM: `game.py` is the entry point (`handle(json) -> json`,
  plus `get_state()` / `load_state()` for the shared save widget); the `app*.js` files are glue only.
- No audio files (only `shared/sfx.js` cues, off by default). Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Rules and planner | Items, needs, spoilage, packing and delivery rules, plan search, season 1 with proofs | Done |
| 2 | Pantry UI | Day view, shelf and box panels, household cards, delivery planner, clear from a day, save contract | Done |
| 3 | Seasons 2-4 | 18 more weeks, new needs, Pantry Wall and Neighbours Book | Done |
| 4 | Seasons 5-6, hints, goals | 36 weeks, summer gap and big week, hint ladder, three-goals strip, facts, live read | Done |
| 5 | Standard kit | Opening screen, tutorial, About with sources, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit per milestone: `git commit -m "Milestone N: <name>"`. (No tags were made in the first build; the branch was built by an agent and merged.)
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/food-bank/register.json`, then `scripts/register_game.py food-bank`).

## Rules as built (read before changing anything)
- A plan is `{household id: {"day": 1..7, "items": [food ids]}}`: one box per household per week, at most `BOX_LIMIT` (12) things.
- Packing uses a donated unit if a lot of that food is in date on the box's day (soonest "good until" first, boxes in day order); else it is bought.
- `income[day]` arrives that day; unused money carries over; spending may never pass what has arrived. `van` is deliveries per day; "collect" days
  use no van.
- A food is refused when a diet rules out its marks, or it needs a fridge / cooker the home lacks (`foods.blocked`). Only diet refusals set the
  "tried" flag (used by Allergy Safe); Restart week clears it.
- Per household: Short (a core need missing), Mostly (core met, a wish missing), Met. Stamps: Covered (nobody Short), Full (all Met), Par (Full and
  cost <= `par`). Stamps only go up. Season n+1 opens at 4 covered weeks of season n.
- The ladder aims at the week's stored `plan` (the planner's cheapest). Easy opens two steps at once; Hard has no answer step.

## For the local AI (exact names; checked against the code)
- File map. Engine modules, listed in `ENGINE_MODULES` at the top of `app-1-core.js` in this order: `foods households weeks_1..weeks_6 weeks model
  state achievements goals hints voices info render view`, then `game`. Page scripts: `app-1-core.js` (send, helpers), `app-2-week.js` (seasons,
  days, storeroom, households, box, shelf), `app-3-panels.js` (stats, goals, reviews, ladder, Wall, Book, difficulty), `app-4-kit.js` (About,
  achievements, What's New, tutorial), `app.js` (boot, keys). Also `index.html`, `style.css`, `settings.js`, `pc-config.json`, `pc.js`, `pc.css`
  (`pc.html` is generated). Dev tools, never loaded by the page: `tools/plan.py` (planner), `tools/design.py` (writes all `weeks_N.py`).
- Actions of `handle()`: `open`, `reset`, `week {id}`, `step {by}`, `next`, `day {day}`, `select {family}`, `schedule {family, day}`,
  `add {family, item}`, `take {family, item}`, `clear {family}`, `clearfrom {day}`, `restart`, `undo`, `hint`, `use`, `again`,
  `difficulty {level}`. A refused request is a normal view with `"ok": false` and a `message`; an unknown action returns `{"error": ...}`.
- View keys: `ok message week families selected shelf review room hint seasons totals wall book goals info achievements achievements_summary
  difficulty`.
- `get_state()` keys (only non-default ones; a fresh game is `{}`): `schema current drafts records served tried tally rungs achievements_earned`
  (`achievements_earned` is written, never read back). `records[week]` holds witness plans (`best thrift clean`) and `served[week]` the box that fed
  each household; both are judged again on load.
- Ids: weeks `w01`..`w36`; households and volunteers in `households.py`; foods in `foods.FOODS`.
- Changing week numbers: change `tools/design.py` and run it (it rewrites all six files, a few minutes), then run the tests: they re-solve every
  week, check `par` is the cheapest and that the cheapest-first plan leaves somebody Short in starred weeks.
- Browser keys: `food-bank:state`, `food-bank:state-backup`, `food-bank:before-new`,
  `food-bank-{text-scale,reduced-motion,high-contrast,glow,pop}`, `difficulty:food-bank`. Desktop changes: edit `pc-config.json`, `pc.css` or
  `pc.js`, then rebuild `pc.html` with `build("food-bank", cfg)` from `scripts/generate-pc-pages.py`.
- Do not: invent a view key or action, edit `pc.html` or `weeks_N.py` by hand, add a clock, randomness or timer to the game, tell anything by
  colour alone, pity or stereotype a household (tests keep a banned-word list), or add a real-world claim without a source in `sources.json` and
  `info.py`.
