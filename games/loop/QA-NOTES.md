# Loop quality passes (LZ-4, QA-1 to QA-4)

## LZ-4 load on demand
"More to do" (robot crew, scrap station, strategies, city, welcome back note) is six lazy packs in `modules.json`. It loads on a device that has used it, on the first change to the chain, or on its button. Bytes to a playable page: 1,490,288 (145 files) to 1,473,411 (142); a settled page with no play: 1,513,542 to 1,473,411. No measurable change in time. Tests: `test_lazy_packs.py`, `test_lazy_packs_browser.py`.

## QA-2 bug check
Fixed:
- A hand-edited or damaged save could load half way and crash the redraw, or hang the page (a huge cycle number). The six core values are checked before anything changes; damaged counts load as defaults; a damaged past-chain record is dropped.
- Number keys and T bought things behind the level select and the "More to do" panel after a click on their plain text.

Tests: `test_save_system.py`, `test_lazy_packs_browser.py`.

Second round (2026-12-27): seeded random clicking (ten runs of 700 steps, Classic 1440x900 and 360x740, Desktop 1440x900, both themes, one in lite mode) with a save round trip every 100 steps; no page or console errors and no sideways overflow. Fixed:
- A relabel (cosmetic) counted as a goods category tried after a save and load, so it could unlock Goods Explorer. `test_save_system.py`.
- The unlock toast and "Loop closed" banner were pinned to the game panel, not the window (`#game`'s backdrop filter): off screen once scrolled, and on a phone the toast stretched over the whole page. Both now sit outside `#game`. `test_dock_browser.py`.
- The other chain slots stayed pressable during a puzzle or daily and did nothing. `test_chain_slots.py`.

Seen, not fixed (outside this folder):
- `pc.html` opened directly in a 360px window is unreadable (same before these passes). The Desktop page is not offered below 960px.

## QA-1 code review
Fixed: the audit line, the near miss, Assist, the text map and "funds/unit" each worked out a purchase's supply their own way. They now share `ChainState.purchase_units` / `purchase_gain` (multipliers, struck partner, puzzle's allowed kinds, Bottleneck cap). Test: `test_assist.py`.

## QA-3 bloat
Seven element helpers became one; removed five unused names and the unused `.more-list` rules. Runtime files: 917,651 to 915,843 bytes. The other "unused" CSS names are built at run time.

## QA-4 load time
Changed: `pyodide.js` moved from the head (render blocking) to just before `boot.js`, with a preload; `boot.js` asks for every source and data file at once while Pyodide downloads. Test: `test_load_order.py`.

Measured on a 100 ms link, the two builds taken in turn, median of 7 cold loads on a very busy machine (read the differences, not the absolute times):

| | before QA-4 | after |
|---|---|---|
| Engine ready | 7.6 s | 5.9 s |
| First paint, CDN answering after 3 s | 3.8 s | 0.2 s |
| First paint, normal CDN | 1.1 s | 1.1 s |

Own files at engine-ready are unchanged (about 1.47 MB, 142 files). `measure-perf.py --check` reports Loop over budget both before these passes (interactive 4.7 s) and after (4.2 s) against a 1.4 s budget, on a busy machine.

Checked again on 2026-12-27 (the last files of this pass were left unfinished): all Loop tests pass; `measure-perf.py --check` on a busy machine gave interactive 5.0 s, own files 1,467 KB, service-worker repeat visit 1.7 s with nothing from the CDN.

Deferred:
- The shared scripts are not this folder's.
- The Python modules are all needed before the first render; splitting more panels into packs means breaking import chains.
- The phone and Desktop page scripts load on both layouts. They are small and run after the body, so they were left.
- The Pyodide download is most of the wait.
