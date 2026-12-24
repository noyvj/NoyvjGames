# Rule Finder (working title)

Seed: `planning/rule-finder-plan.md` (Quick ideas round A5, TODO QI-5). Personal project, no BCM tag. Built 2026-10-11 by a background agent.

## One-line pitch
A signal-room sorting game: an old relay lets some items through its gate and stops others, and you work out and name the rule behind it by building your own test items.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. `game.py` is the single engine entry point (`handle(json) -> json`, `get_state()` / `load_state()` for the shared save widget); `app.js` is glue only. Python 3.9 locally (Pyodide 3.12): no 3.10+ syntax in engine code.
- Runs from any static server. No audio files; the only sound is the optional shared chimes (AU-3: shared/sfx.js + shared/sfx-cues.js, off by default, no game code).

## Core constraints (do not violate without asking)
1. The engine is pure and deterministic: no clock, no randomness (a test scans every engine module). `tools/author.py` uses a seeded `random.Random` only to FIND starting examples; the result is frozen into `cases_*.py`.
2. No timers, energy, grinding or progress loss; no roguelike, deck or card mechanics; no mandatory leaderboard. Testing is free and unlimited; a wrong name only shows a counter-example; a fail always lets the player retry.
3. Every case is open from the start (owner taste: objectives with no strict order). The plan's "drawer n+1 opens at 5 of 8 cleared" is NOT built; the drawer order is a suggestion only.
4. Every authored case is proved fair by `tools/finder.py` and re-checked in `tests/test_cases.py` (see "How fairness is proved").
5. No colour-only encoding: shapes have their own glyph and a name, answers are words and marks as well as colour.

## The rule language (lang.py)
- Three domains, each a fixed ordered list of items: `num` (integers 0 to 99), `shape` (strings of 3 to 6 tiles from circle `c`, square `s`, triangle `t`, diamond `d`; sizes run c < s < t < d), `grid` (3 by 3 patterns, nine `#`/`.` marks row by row).
- A clause is one named property ("is even", "starts with a circle", ...); the libraries have 33 number, 36 shape and 24 pattern clauses, each with a family, a "yes" phrase and a "no" phrase. A rule is one to three clauses, each optionally negated, joined by and / or and read left to right: ((a OP b) OP c). Negating one clause is enough for every use of NOT.
- A rule's TABLE is an int with bit i set when item i of the domain is let through. Two rules agree when their tables are equal (extensional equality, exhaustive over the domain). Encoded form: `even&~ge:50|has:7` (`~` negates, `&` and `|` join).
- No two clauses (or a clause and another's complement) share a table, so the menu has no twins (tested).

## How fairness is proved (tools/finder.py)
- Rule size = number of clauses. The hidden rule's table must have no shorter formula (`min_size`).
- COMPETITORS: every other table of size <= the hidden size that still agrees with the starting examples (enumerated with pruning on the example masks). A case needs at least one, otherwise the examples already give the answer.
- PAR TEST SET (`shortest` in the case, the codex's "shortest path"): a smallest list of items whose answers separate the hidden rule from every competitor. It is a hitting set over the competitors' difference masks, reduced to the minimal differences and distinct item columns, found greedy then exact (`exact_cover`). Tests re-verify: sufficient, no redundant item, and no smaller set (search finished).
- MEDAL TARGET: `par` = shortest path + `PAR_ALLOWANCE` (2). This is a deliberate deviation from the plan, which says "at par"; a minimal separating set is what an oracle needs, not a person. Gold is within par, silver within 4 more, bronze otherwise.

## Authoring
`tools/specs.py` holds one entry per case (rule, example counts, operator log line). `python3 tools/build_cases.py [drawer]` draws examples, runs the proof and rewrites `cases_<drawer>.py` (frozen data; do not edit by hand). Then run the tests.

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Rule language and prover | `lang.py`, `tools/finder.py`, drawer 1 (8 cases) with proofs and tests | Done |
| 2 | Sorter UI | Item builder, Send, gate animation, Rule Builder, near-miss counter-example, save contract. Playable slice | Done |
| 3 | Drawers 2-4 | 24 more cases, shape and Not clauses, Rule Codex | Done |
| 4 | Drawers 5-6, hints, goals | 16 more cases (48 in all), patterns, odd gate, hint ladder, goals strip, medals | Done |
| 5 | Standard kit | Opening screen, tutorial, About with Sources, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Engine and page notes (milestone 2)
- `game.handle(json)` returns the whole view; the clause `menu` is sent only when the case changes (`menu_due`). Actions: `open`, `pick`, `next`, `test {item}`, `preview {rule}`, `name {rule}`, `restart`, `reset`. A rule is `{"lits": [[clause id, negated], ...], "ops": ["and"|"or", ...]}`.
- A TEST is a new item sent to the gate: it counts once per case attempt; an item already seen (starting examples, earlier tests, free counter-examples) answers again for free. Starting examples are shown in the log as "given".
- NAMING: first the draft is checked against everything already seen; a rule that contradicts a seen item is a "conflict" (told, never counted). Otherwise equal on every domain item (`lang.agree`) names the case; else a NEAR MISS: the first item (domain order) where the draft and the hidden rule differ is added to the log as a free counter-example (`f`), the near-miss tally goes up, and the hidden rule is never shown. The Rule Builder is capped at the drawer's `max_clauses`.
- Naming a case again only ever improves the best test count (`restart` clears the test log of a named case so a better count can be tried); `m` remembers a near miss before naming (for the Counter-Example achievement).
- Save (`get_state`): `cur`, `named {case: {t: best tests, r: rule, m}}` (each rule re-judged against the hidden one on every load), `log {case: {t: [...], f: [...]}}` (items re-normalised, deduplicated, never an example), `tally {tests, near, hints}`; only non-default keys; the gate's last answer and the verdict are not saved.
- Items are drawn by `app.js` (`itemSvg`: a number tile, a string of sized tiles, a 3x3 grid) from the engine's item keys; the view never decides an answer (a test checks it).
- The page uses the `ConfirmDialog` for the full reset; all other buttons act at once and nothing is lost by any of them.

## Milestone 3 notes
- Drawers: Number Gates (1 clause, numbers), Shape Strings (1, shapes), Two Clauses (2, four numbers and four shapes, and/or), Not (up to 3, every case needs a NOT: a test shows no positive-only rule of the same size or shorter has its table). Builder cap per drawer is `max_clauses` (1, 1, 2, 3, 3, 3). Names are relay parts that never hint at the rule; each case has one dry operator log line.
- NO DRAWER GATING (deviation from plan section 3): every drawer and case is open from the start; progress.drawer_open/case_open exist so there is one place to ask.
- Rule Codex (`codex.py`): one page per case, filled when named, READ when opened (`page {case}`); `read` is saved (only named cases) and is what the Full Codex achievement will count, so "All Forty-Eight" (named) and "Full Codex" (read) differ. A page shows the rule in words, the family labels, the shortest path (the par set with each answer) and the player's best, par and medal.
- Wall map (`render.wall_svg`): six rows of eight cubbies drawn in Python; empty = dashed outline, named = solid with a tick and 3/2/1 pips for gold/silver/bronze, current = heavy outline; each cubby is a keyboard-reachable button.

## Milestone 4 notes
- Drawers 5 (Patterns, 3x3 grids, sizes 1 to 3) and 6 (The Odd Gate: eight size-2 rules whose table differs from the first clause by exactly ONE item; a test checks that item is on the shortest path and never among the starting examples). 48 cases, six drawers of eight.
- Hint ladder (`hints.py`, action `hint`): rung 1 nudge = the kind of property (family phrase), never the clause or the joins; rung 2 hint = the first shortest-path item not yet seen, shown as a ghost tile with a button that loads it into the item builder (the player still presses Send); rung 3 answer = the rule in words with a button that loads it into the Rule Builder (the player still presses Name it). Free, on request only, saved per case in `rungs`, counted in the `hints` tally. FY-63 (owner, 2026-10): a case named while the Answer rung is showing (`named[cid]["a"] = 1`) holds at bronze and counts for neither Quick Eye nor At Par; a record earned without the answer is never changed by a later run that had it, and an older save keeps its medals. The nudge and hint never touch a medal.
- Goals strip (`achievements.goals`): the next three unearned achievements in manifest order with counts and bars. `achievements.py` already holds all 14 (the manifest, panel and toast arrive in milestone 6).
- Medals: gold within par (shortest path + 2), silver within 4 more, bronze otherwise; the wall map shows 3, 2, 1 pips.

## Milestone 5 notes
- Standard kit as in Hull Repair: opening screen (`shared/opening-screen.js`), 10-step tutorial (`TUTORIAL_STEPS`, replaceable on the Desktop boot through `window.RULE_FINDER_PC_TUTORIAL_STEPS`), About from `info.py` (fiction, no real-world facts, so nothing to date; it links the shared Sources page), `sources.json` (only Wason's 2-4-6 task and Eleusis, as the plan records, plus Pyodide), What's New + banner, keyboard help (`?`, with the builders' number keys), reset confirm dialog, story toggle on `.story-text` (operator log lines in the verdict card and Codex), light theme (contrast tested for both themes), `tests/test_pledge.py`.
- Builder keys (`onBuilderKey`): 1 to 4 add a tile in the shape builder, Backspace takes one back, 1 to 9 toggle squares in the pattern builder, Enter sends.

## Milestone 6 notes
- `achievements.py` holds the table and facts (named, drawers closed, quick = named with 3 or fewer tests, clean = within par, counter = named after a near miss, both = rule used Not, tests sent, drawer counts, pages read); `achievements.json` is the hub manifest (a test keeps them equal). `achievements_earned` is written to the save and never read back. Panel and toast in `app.js` use the hub hooks (`data-achievement-id`, `data-achievement-label`); the share button is `shared/achievement-share.js`. `tests/test_achievements.py` plays a perfect player (shortest-path tests only, one near miss, no hints) and checks all 14 are earned.
- The page's only network read beyond its own files is the shared script's stats GET, which 404s until the hub registers the game (QI-5-R).

## Milestone 7 notes and pre-release checklist
- Desktop boot: the case panel (gate, log, Rule Builder, hints, verdict) is the stage; the tally is the side column; the stats strip and the three goals sit above the stage; Drawers, Rule Codex, Achievements, What's New, Settings and About open as windows. `pc.html` is generated for this game only (`importlib` on `scripts/generate-pc-pages.py`, `build("rule-finder", cfg)` written to `pc.html`); `python3 scripts/generate-pc-pages.py --check` and `python3 -m pytest -q shared/tests -k rule` pass. The Classic page carries `shared/layout-pref.js`.
- Files the page fetches at load (for the service worker precache): `index.html`, `pc.html`, `style.css`, `pc.css`, `settings.js`, `app.js`, `pc.js`, `changelog.json`, `icons/favicon-rule-finder.svg`, `game.py` and the engine modules `lang.py`, `cases_numbers.py`, `cases_shapes.py`, `cases_two.py`, `cases_not.py`, `cases_patterns.py`, `cases_odd.py`, `cases.py`, `progress.py`, `hints.py`, `achievements.py`, `codex.py`, `render.py`, `info.py`; the hub also reads `achievements.json` and `sources.json`.
- Hub registration (QI-5-R: title card, `sw.js` precache, `game-*.json`, root CLAUDE.md row, share cards, perf budget, smoke tests) is NOT part of this folder. Until then the shared stats script's GET for this game 404s harmlessly.
- Manual checks worth a human pass: touch use of the pattern builder on a real phone, a screen-reader walk through the Rule Builder selects, and the Desktop opening-screen "Switch to Classic layout" button.
- Owner questions: see the plan's section 11 (defaults built: a wrong name never shows the hidden rule; no free "write your own rule" mode) and the deviations listed in this file (no drawer gating; par is shortest path + 2; the Answer rung loads the rule but does not name the case).

## Working conventions
- Commit only this folder with a pathspec commit, then tag `rule-finder-milestone-0N`. Hub registration (QI-5-R) is a separate later job.
- Tests: `python3 -m pytest -q games/rule-finder`; lint: `python3 -m flake8 --extend-ignore=E501 games/rule-finder`.

## For the local AI (exact names; every one was checked against the code)
- File map: `game.py` (entry: `handle(json) -> json`, `get_state()`, `load_state(d)`), engine modules `lang cases_numbers cases_shapes cases_two cases_not cases_patterns cases_odd cases progress hints achievements codex render info` (the `ENGINE_MODULES` list at the top of `app.js`, in load order; `cases_*.py` are GENERATED by `tools/build_cases.py` from `tools/specs.py`, never edit them by hand), `app.js` (glue only), `index.html`, `style.css`, `settings.js`, `pc-config.json` + `pc.js` + `pc.css` (Desktop layout; `pc.html` is generated). `BUILD-STATUS.md` is the original build handoff.
- Actions of `handle()` (request `{"action": ..., ...}`): `open` (also resends the clause `menu`); `pick {case}` (a case id such as "latch"; every case is open); `next`; `test {item}` (an item key: a number such as 7 for a number case, a tile string such as "tdt" for a shape case, nine `#`/`.` marks for a pattern case); `preview {rule}`; `name {rule}`; `hint`; `restart`; `page {case}` (only for a named case); `reset`. A rule is `{"lits": [[clause id, 0 or 1 for negated], ...], "ops": ["and" | "or", ...]}`, for example `{"lits": [["even", 0]], "ops": []}` (clause ids are in the `menu` of the view, such as "even" or "ge:50"). A refused request gives a normal view with `"ok": false` and a `message`; an unknown action gives `{"error": ...}`. There is no `difficulty` action.
- View keys: `ok message case last verdict cases map codex page about hint goals achievements totals tally draft`, plus `menu` only on `open` or when the case changes. `case` keys: `id name number of drawer blurb max_clauses kind subject status par tests free best medal log` (a log entry is `{item yes src label}`); `last` is null or `{item yes repeat label}`; `verdict` is null or has `kind` named / near / conflict; `cases` is a list of drawers `{id name blurb max_clauses named total cases}`; `hint` is `{rung nudge hint answer}`; `totals` `cases named clean drawers drawers_closed pages read`; `tally` `tests near hints`; `draft` is null or `{valid words conflict}`.
- `get_state()` keys (only non-default ones are written, a fresh game is `{}`; there is no `schema`): `cur named log tally read rungs achievements_earned` (the last is written, never read back).
- Page: `render()` in `app.js` redraws after each `send(request)`; `window.ruleFinderRefresh` redraws after a save loads. Main ids: `#num-input` and `#send-button` (number builder; shape builder `#shape-palette`, pattern builder `#grid-cells`), `#gate-svg`, `#gate-line`, `#through-list`, `#stopped-list`, `#rule-rows`, `#add-clause-button`, `#rule-words`, `#name-button`, `#hint-button`, `#verdict-card`, `#next-button`, `#restart-button`, `#page-button`, `#map-holder`, `#cases-body`, `#codex-list`, `#goals-list`, `#stats` (`#stat-named #stat-tests #stat-codex #stat-clean`), `#tally` (`#stat-near #stat-hints`), `#toast`, `#announce`; `#engine-status` empties when the engine is ready.
- New panel or window: add the `<section id="x-panel">` and a toggle button in `index.html`, fill it from a `renderX()` called by `render()`, add `["x-panel", "x-toggle-button", "Title"]` to `windows` in `pc-config.json`, run `python3 scripts/generate-pc-pages.py` for `pc.html`. A new engine module goes in `ENGINE_MODULES` (dependencies first). Do not edit `sw.js`.
- Tests that pin what a task is likely to change: `tests/test_game_handle.py` (actions and view), `tests/test_save.py` (save format), `tests/test_assets_and_shell.py` (module list, ids exist and are unique), `tests/test_desktop_boot.py` (windows, ids on both pages), `tests/test_cases.py` and `tests/test_lang.py` (every case is proved fair), `tests/test_hints_goals.py`, `tests/test_codex.py`, `tests/test_accessibility.py`, `tests/test_pledge.py`, `tests/test_achievements.py`.
- Browser tests: copy `tests/test_example_browser.py` for a new one (`from browser_helpers import open_game`; `base` comes from `tests/conftest.py`; `page.page_errors` lists script errors).
- Do not: invent a view key, clause id or action name (use only the lists above and the `menu`); let the page decide an answer (the view never does, a test checks); add a save key unless it is non-default and validated in `Game.load`; add a clock, randomness or timer to the engine; gate or lock a case (every case stays open); edit `cases_*.py` by hand.
