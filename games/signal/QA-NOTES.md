# Signal quality passes (QA-1 to QA-4)

## QA-1 review
Done on 2026-10-11 (see git log).

## QA-2 bugs fixed (tests in `tests/test_qa_regressions.py` and `tests/test_qa_browser.py`)
- A reload, or a save loaded mid-play, could move the player off the open puzzle; damaged or huge saved values could stop the state being written.
- A half-played practice puzzle was dropped without asking by a new puzzle, a typed code or the other seat of the same code.
- A long press on a phone could also ping or mark the held tile; the menu could open off screen.
- A damaged cached view stopped the page; a first visit was offered "resume"; a narrow `pc.html` hid the board; dated puzzles left the practice tools open.

## QA-3 bloat
- Removed an unused CSS property and two unused rules, `signal_share.result_label`, a one-use table in `pc.js` and two zoom setters nothing called.
- Runtime bytes (`*.py *.js *.css *.html *.json`): 339,919 before, 339,335 after; 339,737 with the QA-4 change.

## QA-4 load time
- The engine files are now asked for while Pyodide downloads instead of after it.
- Cold load to a working engine, 100 ms latency and 20 Mbit/s, 5 alternating runs, busy machine: median 7.5 s before, 6.2 s after.
- `measure-perf.py --check` (local server): first interactive 5,020 ms before, 3,874 ms after. Still over the 1,260 ms budget, which was also true before this change; the machine's load average was about 10, so re-check on a quiet one.

## Not checked
A real phone or touch screen; the signed-in save round trip (the backend was blocked).
