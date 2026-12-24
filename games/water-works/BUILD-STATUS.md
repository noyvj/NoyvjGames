# Water Works build status (handoff file)

All seven milestones are built. Read `planning/water-works-plan.md`, `CLAUDE.md` here, then this file.

## Done
- M1: `model.py`, `tools/plans.py`, `tools/design.py`, 36 valleys proved by `tests/test_valleys.py` (all five chapters' data came with M1).
- M2: engine (`game.py`, `state.py`, `view.py`), SVG map (`layout.py`, `render.py`), Works list, share sliders, Voices panel, save contract.
- M3: chapters 2-3 on the page, Valley Atlas.
- M4: chapters 4-5, Voices Book, suggestion ladder, goals strip, sourced chapter facts. First complete game.
- M5: opening screen, tutorial, settings, About with live Wikipedia reads, What's New, keyboard help, confirm dialogs, light theme, difficulty.
- M6: 14 achievements, panel and toast, manifest, reachability test.
- M7: Desktop boot (`pc.html`, built by calling `build("water-works", ...)` in `scripts/generate-pc-pages.py`), `register.json`, favicon, docs.

## Not done (outside this build)
- Hub registration (`scripts/register_game.py water-works`): hub card, share card and JSON-LD meta, save slug, service worker, smoke harness.

## Notes and deviations from the plan
- Chapter facts are a dated snapshot read from WHO/JMP, washdata.org, FAO AQUASTAT and USGS; only the About panel reads anything live (Wikipedia),
  because those four pages offer no feed a browser can read.
- Every valley has a dry year (milder than half before chapter 5), so Common ground means something in every chapter.
- "Both Years" counts only in the Dry Years chapter.
