# Continuum quality passes (2026-12-27)

QA-1 (code review) was done before these passes.

## LZ-4: lazy packs (`modules.json`)
- Fetched on first use: the real-world pages, the time-lapse and the lantern keeper.
- Boot, own files: `index.html` 2,120,764 -> 2,040,245 bytes (190 -> 184 files); `pc.html` 2,167,313 -> 2,086,794.
- Left in the core: watch mode (`shared/watch-mode.js` calls Python synchronously), the Hamlet view (tied to the
  renderer), and era, scenario and consulting data (`load_state` needs them at once).

## QA-2: bug check
- Fixed: a damaged or hand-edited save could crash the page (huge or non-finite numbers, non-text node ids, era
  names that are not text, odd snapshot rows). Regression tests: `tests/test_qa2_saves.py`.
- Checked, nothing to fix: random play on both pages at 1440 and 360 px in both themes and lite mode, value
  fuzzing of saves, junk in every `continuum-*` storage key, and fixed banners or toasts trapped by
  `backdrop-filter` (none).

## QA-3: bloat
- One `add_text()` helper replaces about 70 copies of the same four lines; unused CSS, constants and variables
  removed; the long module descriptions shortened.
- Code, styles, data and `index.html`: 1,519,110 -> 1,465,967 bytes.
- Kept: a few functions that only tests call.

## QA-4: load time
- Pyodide and Three.js moved from the head to the end of the page; `boot.js` asks for every source while Pyodide
  downloads instead of after it (the shared files were fetched one at a time).
- With a 1.5 s delay per CDN file and 0.1 s per local file: first paint 2,856 -> 376 ms, game ready
  10,567 -> 9,524 ms (median of 3).
- `scripts/measure-perf.py continuum --runs 5`: first interactive 8,013 -> 5,376 ms. The machine was very busy
  (load 9 to 12) both times, so the figure is noisy and `--check` is over budget before and after.
- Deferred: Three.js (603 KB) is still downloaded by phones that use the flat map, and the `pc-*.js` and
  `phone-*.js` files load on both layouts. Loading them on demand would change boot order for little gain.

## Not checked
A real phone, a real screen reader, and a person playing from start to the Relay Age.
