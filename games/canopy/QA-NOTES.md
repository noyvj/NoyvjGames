# Canopy quality passes (2026-12)

QA-1 was done earlier (tests/test_qa1_review.py).

## LZ-4: the Activities pack loads after the first screen
The six Activities modules and `data/tales.json` (79 KB) and the `grove*.js` files are fetched once the game is
playable (`modules.json`, shared pack loader). Events meanwhile are held and replayed; a failed download leaves the game
and save alone and the Activities button offers "Try again". The loader adds 37 KB, so the net saving before playable is
about 42 KB plus the compile of those modules.
Not done: biomes, challenge runs, scenarios, levels, Expedition and the Seed Vault are not lazy. Render, save and load
call them directly, so a split needs stubs in all three and a load that waits for a download (a risk to saves). They
cost about 7 ms (biomes and challenge) and 10 ms (levels, Expedition, vault) to compile on a desktop.

## QA-2: bug check (each with a test)
- The phone long-press plot sheet was pinned to the bottom of `#game` (its backdrop-filter), far off screen.
- The folded phone dock carried the Paint bar and Tree ages, leaving a sliver of forest.
- Reset Session, a setting change or loading a save kept Survey mode: time stayed frozen and the queued plots applied to
  the new forest.
- Hand-edited stored values (activity journal lists, mystery, farm plans, playstyle runs) broke a render or every tick.
- Changing grid size while naming a Desktop cursor spot threw.

## QA-3: bloat cleanup
Unused names and one CSS rule removed, long history comments cut. Code and markup: 1,225,860 to 1,209,762 bytes.
One browser test now waits for the Activities pack before hovering a plot (it was flaky after LZ-4).

## QA-4: load time
`boot.js` asks for every file while Pyodide downloads instead of about eight round trips after it. With 150 ms added per
request (median of 7, two runs): playable in about 7.7 s on main, 4.6 to 5.2 s now; Pyodide ready to playable 3.4 s to 0.34 s.
`measure-perf.py --check` on localhost: Pyodide to first paint 334 ms on main, 59 ms now. Its time budgets fail for both
because Pyodide itself took 3.5 to 4 s that day (budget 1.2 s). Its "own" download is 1906 KB against 1882 KB on main
(the pack loader is bigger than the comments removed).

## Not checked
Real phones and touch hardware, Safari and Firefox, a live account, save code or shared grove server, and balance.
