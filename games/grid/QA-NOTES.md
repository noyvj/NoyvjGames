# Grid QA notes (LZ-4, QA-1 to QA-4)

## LZ-4: lazy panels
Solar curve, haunted substation, rule tiles, storm scripts, two operators and terminal load when first opened
(`grid_packs.py`, `modules.json`). The live solar CSV is read only once its panel loads.
- Python at boot: 119 files / 781 KB before, 111 files / 748 KB after (36 KB deferred).
- Total first-visit bytes: 1900 KB before, 1903 KB after. `shared/lazy-packs.js` offsets the saving.

## QA-2: bugs fixed (tests in `tests/test_savecheck.py` unless named)
- Wrong-typed, infinite or unhashable values in a save or career crashed the redraw and every later load.
- A load kept the previous run's supply history; two recap money lines were lost on save.
- Leaving a campaign level inside the sandbox put a real grid there; a zero revenue slider stopped the redraw.
- Plant cards widened a 360px page (`test_phone_width_browser.py`).
- The phone gauge sheet raised an error before the engine loaded (`test_loading_taps_browser.py`).

## QA-1: review
- Fixed: replacing an occupied slot did not warn that the unsaved run on screen went too.
- Deferred (owner's call): a save made without the regional grid leaves it connected when loaded (the code says this
  is intended).

## QA-3: cleanup
Source (py, js, css, index.html): 1,110,537 to 1,108,761 bytes. Removed two unused functions/constants, three
unused imports, dead `.career-unlocks` CSS, a duplicate storage helper, two history comments.
- Kept: `tile_solutions`, `custom_code`, `career_perk_progress_text`, `default_shadow_scenario` (only tests use them).

## QA-4: load time
Files are now fetched while Pyodide downloads. Ready time (median of 5, two alternating rounds, local server):
| Network | Before | After |
|---|---|---|
| No added delay | 5.2, 6.1 s | 4.7, 4.6 s |
| 100 ms, 20 Mbit/s | 10.3, 11.4 s | 6.8, 7.0 s |

`scripts/perf-budget.json` (1,283 ms Pyodide, 342 KB own files) was already far exceeded before this change.

## Not checked
Real phones, Safari, Firefox, offline through the service worker, the live save backend.
