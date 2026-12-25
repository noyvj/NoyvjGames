# Drift quality passes (LZ-4, QA-1 to QA-4)

## LZ-4 load on demand
- District Planner is a content pack (`modules.json`); the phone view (`phone.js`) loads only at 600px and under.
- Boot bytes (uncompressed, measured in the browser): Classic wide 1,421,070 -> 1,386,871; Desktop 1,540,517 -> 1,506,318; phone width 1,421,070 -> 1,414,035.
- Left in the boot: Side by side, Scenario Builder and Region of the Week are each under 5 KB or tied to saves; the loader itself is 32 KB, so it is only fetched when a pack is asked for.

## QA-2 bugs fixed (tests in `tests/test_qa_regressions.py`)
- Region and mentor names (the mentor's can come from a shared save) went into HTML unescaped.
- A hand-edited save could crash loading (milestone card, streaks, sub-scores, calendar kind, grant ids and others), hold numbers that broke saving, or freeze the page with a huge round number. Numbers over 1e15 are now ignored and rounds stop at 5,000.
- What-if named partner, volunteer and festival decisions "brace", and replayed unknown council picks.
- A modular-homes run's saved build order undercounted homes.
- The unmanaged comparison region was replayed from round 1 two or three times a render; now cached.

## QA-1 review
- Fixed: Reset this round dropped a council pick from the What-if record, so the run could no longer be replayed; three copies of an HTML escaper became `html.escape`.
- Deferred: `load_state` is still one long function without a single "apply or nothing" step.

## QA-3 bloat
- Removed an unused glossary helper, an unused import, a duplicate number check and two duplicate escapers. No unused CSS selectors or ids found.
- Runtime bytes in `games/drift`: 982,151 before, 986,732 after (the fixes outweigh the removals).

## QA-4 load time
- `boot.js` now fetches every Python and data file alongside Pyodide instead of one after another. With 100 ms latency and 20 Mbit/s (5 runs, busy machine): median 7.4 s -> 6.1 s to a playable game.
- `measure-perf.py --check drift` was over budget before these passes and still is (own files about 1.4 MB against a 339 KB budget); the budget predates the newer features.

## Not checked
- A real phone or slow computer; the signed-in save round trip (the backend was blocked).
