# Housing Board build status (handoff file)

All seven milestones are built. Read `planning/housing-board-plan.md`, `CLAUDE.md` here, then this file.

## Done
- M1: `rules.py`, `voices.py`, `people.py`, `homes.py`, `tools/assign.py`, `tools/make_rounds.py`, 30 rounds proved by `tests/test_rounds.py`
  (the data for all five chapters came with M1).
- M2: engine (`game.py`, `state.py`, `view.py`), drawings (`art.py`), page, board (click, keys, drag), voices panel, save contract.
- M3: chapters 2-3 on the page, Case Book.
- M4: chapters 4-5, town map, suggestion ladder, goals strip, sourced chapter facts (Eurostat figures read again live). First complete game.
- M5: opening screen, tutorial, settings, About with live Wikipedia reads, What's New, keyboard help, confirm dialogs, light theme, difficulty.
- M6: 14 achievements, panel and toast, manifest, reachability test.
- M7: Desktop boot (`pc.html`, built by calling `build("housing-board", ...)` in `scripts/generate-pc-pages.py`), `register.json`, favicon, docs.

## Not done (outside this build)
- Hub registration (`scripts/register_game.py housing-board`): hub card, share card and JSON-LD meta, save slug, service worker, smoke harness.

## Notes and deviations from the plan
- "Hear a voice's reason" (Fair Hearing) is opening the "Their rule" box of all five on a round while nobody is placed; reasons themselves are always shown.
- Waiting time and urgency belong to each round's file; a household's other needs are the same in every round.
- Homes are "held" (may stand empty) in some rounds of chapters 2 to 5. Money Is Tight adds a spare bedroom limit and makes an empty home Concerned
  for Finance. An empty home that could be filled is also Concerned for the Tenants' Advocate, so doing nothing is never accepted.
- Gov.uk and HUD figures are a dated snapshot; only Eurostat (chapter facts) and Wikipedia (About) are read live.
