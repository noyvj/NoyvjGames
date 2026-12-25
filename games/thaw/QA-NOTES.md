# Thaw quality passes (2026-12-25)

## LZ-4 load on demand
More to do (engine, rules, panel, tabs, styles, ice cores) is now six lazy packs in `modules.json`, loaded on the
first press. Cold boot: 133 files / 1,528,867 bytes before, 130 files / 1,488,675 bytes after.

## QA-2 bug check
Fixed: five kinds of hand-edited save raised inside `load_state`; the Desktop page was crushed below 960 px wide;
More to do dialog buttons without a class were plain white.
Not a bug: the smoke test's "carbon_ledger is negative" (grants are negative by design). The exemption belongs in
`shared/tests/smoke_support.py`: add `"thaw": r"/carbon_ledger/[0-9]+/2$"` to `SIGNED_OK`.

## QA-1 code review
Fixed: a preset stopped after one unit when a ladder rule closed one of its categories; preset previews and the spend
confirmation ignored the unit cap and the round number; the forecast planner ignored loadout and Station dampening;
the replay measured round 1 from 0 on a warm start; a saved log's region name reached the page unescaped.
Read closely: model, handlers, mechanics, timeline, loading, events, presets. The drawing modules and page scripts
were only skimmed.

Owner questions (left as they are):
1. After a run is over, the focus view's Invest buttons are disabled but the main and Region B/C ones are not.
2. Supply crates give units even past a ladder's unit cap, and give a Monitor unit when Monitoring is closed.

## QA-3 bloat cleanup
Removed two unused survey functions, one unused CSS class, a duplicated `[hidden]` rule, three copies each of two
helpers, and the longest comments. No behaviour change.

## QA-4 load time
`boot.js` fetched the shared helpers one after another and only after Pyodide had loaded; every file is now asked
for at once, alongside Pyodide.
- 150 ms latency, 12 Mbit/s, median of 5 cold loads to a playable page: 10,942 ms before LZ-4, 8,771 ms after.
- `scripts/measure-perf.py thaw` on localhost: first interactive 4,356 ms to 4,083 ms, own files 1517.9 KB to
  1471.0 KB, total 6962.6 KB to 6915.6 KB.

Deferred: the thaw entry in `scripts/perf-budget.json` is far below what `main` measures, so `--check` fails before
and after this work; it needs a rebaseline (not this folder's to edit). The Pyodide script tag in the head is still
synchronous.
