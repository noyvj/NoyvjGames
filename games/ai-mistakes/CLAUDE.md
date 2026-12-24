# AI Mistakes

Seed: `planning/ai-mistakes-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (G7), owner-approved: "spot where a simple AI would go wrong in a series of small cases and say why." Checked against `PLAYER-PROFILE.md`: AI and coding named as new interests, finds broken-build cleverness satisfying, investigation and deduction feel, real-world issues shown with several points of view, "more game than teaching", hint ladder, no timers, nothing lost, dry dark humour, no harm on screen. Personal project, no BCM tag, working title. One-line pitch: a very small, very honest machine called Pip makes guesses; you check each one, decide whether it is a mistake, and say why, then change what it learned and watch it fix itself.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Tiny models, case format, counterfactual and rubric proofs, chapter 1 (6 cases) with tests | Done |
| 2 | Bench UI | Pip, training grid, verdict and kind pickers, Fix step, result card, save contract. Playable slice | Done |
| 3 | Chapters 2-4, field guide, hints | 18 more cases, Field Guide, hint ladder, three-goals strip | Done |
| 4 | Chapters 5-6 | 12 more cases (36 in all), all 12 failure kinds. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with live-read sources, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag ai-mistakes-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/ai-mistakes/register.json`, then `python3 scripts/register_game.py ai-mistakes`); it is not done yet.

## Design rules (keep these)
- A case is data (`cases_c1.py` to `cases_c6.py`, made with `casekit.case()`); Pip's answer always comes from running a model in `models.py`, never from a stored answer.
- Every case has to pass `tools/check_cases.py` (and `tests/test_engine.py`): the kind signatures in `rubric.py` match exactly the case's kind and no other, a fine case is stable when any one example is removed, and a mistake case has a stored one-change fix.
- Invented data only. Real-world notes live in `fieldguide.py` and `info.py`, each with a dated source that is also listed in `sources.json`; reword, never copy.
- No clock, no dice, no audio, nothing timed or lost. The view never says a case's truth or kind before it is solved (the suggestion rungs are the one exception, on request).

## For the local AI (exact names; every one was checked against the code)
- File map: `game.py` (entry: `handle(json) -> json`, `get_state()`, `load_state(d)`), engine modules `casekit models kinds rubric fix cases_c1..cases_c6 cases fieldguide achievements info progress render` (the `ENGINE_MODULES` list at the top of `app.js`, in load order), `app.js` (glue, keys, tutorial), `app-case.js` (draws the case), `app-panels.js` (wall, Field Guide, achievements, About, What's New), `settings.js`, `index.html`, `style.css`. `pc-config.json`, `pc.css`, `pc.js` and the generated `pc.html` are the Desktop boot; never edit `pc.html` by hand (regenerate it with the `build()` function in `scripts/generate-pc-pages.py`; `tests/test_desktop_boot.py` fails if it is stale).
- Actions of `handle()` (request `{"action": ..., ...}`): `open`; `pick {case}`; `next`; `prev`; `verdict {mistake: bool}`; `kind {kind}` (only after a right Mistake verdict); `change {op, id}` (op `remove`, `add`, `relabel` or `reset`); `retry`; `hint {rung}` (`nudge`, `hint`, `answer`, in order); `show_me` (after `answer`); `reset`. A refused request gives a normal view with `"ok": false` and a `message`; an unknown action gives `{"error": ...}`.
- View keys: `ok message say case totals wall info guide achievements goals`. `case` keys: `id title story question note number chapter position of model model_about text input labels answer working after train spares verdict_ok solved best best_name choices rung can_show hints result`. `totals`: `checked cases spotted mistakes kinds kinds_total fixes clean percent`.
- `get_state()` keys (non-default only, plus `schema`, so a fresh game is `{"schema": 1}`): `schema cur best sharp reason fixed rungs tally` (and `achievements_earned`, written, never read). The current attempt is never saved. The page also keeps the state in `localStorage["ai-mistakes:state"]`.
- Page: `send(request)` in `app.js` calls the engine then `render()`; `window.aiMistakesRefresh` redraws after a save loads. Main ids: `#fine-button #mistake-button #kind-list #result-card #result-next-button #retry-button #train-list #spare-list #working-details #after-box #reset-change-button #hints #show-me-button #prev-button #next-button #status-line #toast #goals #stats` (`#stat-checked #stat-spotted #stat-kinds #stat-fixes`), panels `#cases-panel #guide-panel #achievements-panel #changelog-panel #settings-panel #info-page-panel` each with a `...-toggle-button`; `#engine-status` empties when the engine is ready.
- Kinds (ids): `few unbalanced wrong_label spurious never_seen words overconfident ambiguous old_data leaked biased right_wrong` (`kinds.py`). Models: `closest copycat one_rule counting words` (`models.py`).
- Adding a case: add it to a `cases_cN.py` list, run `python3 tools/check_cases.py` until it prints 0 problems, and give it its own title, story, nudge and why. Note the counts "36 cases", "12 kinds" appear in text and tests.
- Adding an achievement: a row in `ACHIEVEMENTS` in `achievements.py` plus the same entry in `achievements.json` (a test compares them), and its id in `GOAL_ORDER`.
- Tests: `tests/test_engine.py` (proofs), `test_game.py` (actions, hidden truth), `test_save.py`, `test_guide_goals.py`, `test_achievements.py`, `test_assets_and_shell.py` (module list, ids, contrast, sources), `test_desktop_boot.py`, `test_standard_kit_browser.py`. Browser tests: copy `tests/test_example_browser.py` (`from browser_helpers import open_game`; `base` comes from `tests/conftest.py`; `page.page_errors` lists script errors).
- Do not: invent a view key or action name; read a Python variable from JS by name (go through `send()` and the view); add a save key without validating it in `Progress.load`; put rules in the JavaScript. Do not edit `sw.js`.
