# Housing Board

Seed: `planning/housing-board-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
You are the clerk of the allocation board in the invented town of Linden Reach: give households the homes that come free, then hear five members of the
board (need, access, cost, fair waiting, local ties) judge the plan by rules shown on screen. Owner-approved Quick idea B8. Invented people and places.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM: `game.py` is the entry point (`handle(json) -> json`,
  plus `get_state()` / `load_state()` for the shared save widget); the `app*.js` files are glue only.
- No audio files (only `shared/sfx.js` cues, off by default). Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Rules and judges | Homes, households, five voices, verdict engine, brute-force solver, round data with proofs | Done |
| 2 | Board UI | Home cards, household cards, choose or drag to place, voices panel with reasons, save contract. Playable slice | Done |
| 3 | Chapters 2-3 | Waiting Lists and Access First, Case Book | Done |
| 4 | Chapters 4-5, hints, goals | Money Is Tight and The Whole Estate (30 rounds), town map, suggestion ladder, three goals, sourced facts. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, About with Sources, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit per milestone: `git commit -m "Milestone N: <name>"`. (No tags were made in the first build; the branch was built by an agent and merged.)
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/housing-board/register.json`, then `scripts/register_game.py housing-board`).

## Rules as built (read before changing anything)
- An assignment is `{home id: household id}`; a home not listed stays empty. A household "fits" a home with enough bedrooms (and no stairs if they need
  step-free) and "can take" it if the rent band is also within their limit. A home in a round's `held` may stand empty.
- Verdicts: 0 Concerned, 1 Mixed, 2 Pleased. Stamps (nested): Settlement = nobody Concerned; Good Fit = also at least three Pleased; Common Ground = all
  five. Every reason ends with "Rule: ...". The exact rules are in `rules.py` and, in words, `voices.rule_text`; keep the two in step.
- Waiting: months and need are per round, everything else about a household is fixed. "Tonight" may jump the queue; a gap of 12 months or more is
  Concerned, less is Mixed. From chapter 4 an empty home is Concerned for Finance and each round has a `spare` bedroom limit.
- Chapter n+1 opens at 4 settled in chapter n. The suggestion ladder aims at the round's stored `best`. Hard has no answer step; Easy opens two at once.
- With a household chosen, a sticky bar (`#place-bar`) offers the home letters, so a narrow screen never needs scrolling back.
- Fair Hearing: all five rules opened on a round while nobody is placed in it (the page sends `hear`).

## For the local AI (exact names; checked against the code)
- File map: `game.py` (entry); engine modules in `ENGINE_MODULES` (top of `app-1-core.js`, dependencies first): `people homes voices rules
  rounds_1..rounds_5 rounds art hints achievements goals info state view`. Page scripts `app-1-core.js` (send, helpers) `app-2-board.js` (tabs, homes,
  list, placing) `app-3-panels.js` (voices, stats, goals, ladder, Case Book, difficulty) `app-4-kit.js` (About, facts, achievements, What's New,
  tutorial) `app.js` (boot, keys), plus `index.html`, `style.css`, `settings.js`, `pc-config.json`, `pc.js`, `pc.css` (`pc.html` is generated).
  Dev tools (never loaded by the page): `tools/assign.py` (try every plan), `tools/make_rounds.py` (rewrites all of `rounds_1..5.py`; several minutes).
- Actions of `handle()`: `open`, `reset`, `round {id}`, `step {by}`, `next`, `place {household, home}`, `remove {home}`, `undo`, `restart`,
  `hear {voice}`, `hint`, `use`, `again`, `difficulty {level}`. A refused request is a normal view with `"ok": false` and a `message`; an unknown
  action returns `{"error": ...}`.
- View keys: `ok message round hint chapters totals casebook goals info achievements achievements_summary`.
- `get_state()` keys (only non-default ones; a fresh game is `{}`): `schema current drafts records tally resets heard fair rungs achievements_earned`
  (`achievements_earned` is written, never read back). `records[round]` is a list of accepted PLANS, judged again on load.
- Ids: rounds `r01`..`r30`; homes in `homes.HOMES`; households in `people.PEOPLE`; voices `tenants access finance landlords neighbour`.
- Changing a round, home or household: run the tests; they try every plan of every round and will fail if a round lost its accepted plan or stopped
  being a puzzle. A household or home edit can change many rounds; rerun `tools/make_rounds.py` if so.
- Browser keys: `housing-board:state`, `-state-backup`, `:before-new`, `housing-board-{text-scale,reduced-motion,high-contrast,glow,arrive}`,
  `difficulty:housing-board`. Desktop changes: edit `pc-config.json`, `pc.css` or `pc.js`, then rebuild `pc.html` with
  `build("housing-board", cfg)` from `scripts/generate-pc-pages.py`.
- Do not: invent a view key or action, edit `pc.html` by hand, add a clock, randomness or timer, tell anything by colour alone, write any household
  as a problem, or add a real-world claim without a source in `sources.json` and `info.py`.
