# Trade Empire quality passes (2026-12)

## LZ-4: fetch each layout's tools only where they run
`pc-tools.js` and `pc-files.js` are fetched by the Desktop page only, `phone-tools.js` only up to 640px (or once, when a
wider window is narrowed). Boot bytes, wide Classic on localhost: 1,460,357 (129 requests) before, 53 KB less after;
phone about 31 KB less; Desktop unchanged.
Deferred: the Chain Builder is not a lazy pack. It is about 40 to 60 KB, but the save loaders, achievements, setup, the
renderer, the Modes screen and the weekly challenge all use it, and the shared pack loader costs 32 KB, so little is
left to gain. `galaxy3d.js` (11 KB) stays in the boot path.

## QA-2: bug check
Fixed, each with a test:
- A damaged or hand-edited save could stop ticks or redraws (unknown cargo, odd ship, table or number values), and a
  non-save left the sandbox before being refused.
- Loading an earlier save, or renewing the charter, kept the previous game's trend lines.
- Wrong-shaped route or priority choices stored in the browser broke the chart tools; damaged Desktop save files showed
  as "undefined".
- On a phone the floating theme and story buttons covered the order sheet's Close button (the sheet now sits above them).
Not fixed: `pc.html` at 360px wide stacks the fleet column over the map. The layout switch only offers Desktop from 960px
with a mouse, so only a direct link or a very narrow window gets there.

## QA-1: code review
One HTML escaper, one toast routine and one rule for which colonies exist (research and loading had a copy each);
trade-post income worked out once a tick; the records docstring and notes wrongly said records are not saved.
Left alone: `te_do()` trusts the page for ship ids.

## QA-3: bloat cleanup
Unused constants and imports and long history comments removed. Code and markup: 846,102 to 841,440 bytes. No unused
CSS selectors found.

## QA-4: load time
`boot.js` now asks for the game's files while Pyodide loads. Time to a playable game with 150 ms added per request
(median of 7): 9.3 s before, 7.3 s after. `measure-perf.py --check` on localhost: first paint after Pyodide went from
about 300 ms to about 60 ms; own files 1,394 KB (budget 1,449). Its two time budgets failed both before and after
because Pyodide itself took about 4.8 s to arrive that day (budget 1.7 s).

## Not checked
Real phones and touch hardware, Safari and Firefox, a live account or save code, and balance.
