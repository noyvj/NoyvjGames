# Le Champ de Mots: quality passes (2026-12-27)

## LZ-4: load on demand
- The arcade games (9 `champ_minigames_*.py` files) are a lazy pack in `modules.json`, fetched on the first game button
  or Water options press. Boot: own files 2263 KB to 2186 KB (-77 KB). Saves are unchanged with or without the pack.
- Not done: splitting the catalog by semester. It is about 64 KB gzipped, the farm draws every plot of both semesters at
  boot, and `load_state` drops unknown plot ids, so a late semester could lose progress.

## QA-2: bug check
- Fixed: damaged or hand-edited saves could crash loading (nine kinds); odd digits (`²`, thousands of digits) in friend
  codes and saves; phone question card's Close button scrolled away in two visual styles; a first-opened game could
  open off screen on a phone; Nino read a two-form word with its slash; a malformed emoji in the grammar gates.
- Checked: Classic and Desktop at 1440 and 360, both themes, lite mode, hidden tab, random clicking, achievement toast,
  every minigame, random damage to the "Made for you" save entries. Every generated catalog question was checked by
  machine (no repeated or second right choice); the catalog's French was not proofread by hand.

## QA-1: code review
- Fixed: the one-second tick made Python proxies and never freed them; two browser tests that read "15:00" could lose
  a race with that tick (they now hold it while reading).
- Left for a decision: the five older minigames repeat the state and render code that the newer ones share in a class;
  forgiving a slip on the fourth miss still leaves the word on the "stubborn" list used by the jars; the module list is
  kept in `boot.js`, `minigames.py`, `sw.js` and `offline-manifest.json` (tests catch a mismatch).

## QA-3: cleanup
- Removed unused functions, constants, an import, a CSS state nothing set and a stale comment: -2182 bytes.
  `boot.js` 12,195 to 10,925 bytes.

## QA-4: load time
- `boot.js` now fetches the game's files while Pyodide starts (they arrive about 0.7 s in, instead of after Pyodide).
- `scripts/measure-perf.py` timings swung between 3.3 s and 7 s for both old and new code on a busy machine (the CDN
  download dominates), so no before/after figure for first-interactive is claimed. On localhost the gap between Pyodide
  ready and game start fell from about 100 ms to 25 ms; a real network should gain more, but that is not measured.
- Still over the budget in `scripts/perf-budget.json` for both times; the size of Pyodide and of the game's Python is
  what remains.
