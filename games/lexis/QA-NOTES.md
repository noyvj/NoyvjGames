# Lexis quality passes (QA-1 to QA-4)

## QA-1 review
Done on 2026-10-11 (see git log).

## QA-2 bugs fixed (tests in `tests/test_qa_regressions.py` and `tests/test_qa_browser.py`)
- A hand-edited save could stop loading; loading a save replaced discovered stars and Reset kept them.
- The number bench never said "Correct", said "Not quite" before anything was tried and lost keyboard focus; star dots could not be used from the keyboard.
- The museum showed internal letter codes instead of signs; "Resume last visit" did nothing.
- Desktop: planet panels spilled under the hint bar, the hint card sat below the frame and a narrow window was unusable. Two empty phone pads showed on wide screens.

## QA-3 bloat
- Removed Desktop extras that did nothing useful: a right-click menu that only logged (and hid the browser's own), dragging notebook text into the transmit line, and Ctrl+Z/Ctrl+Y that could never fire.
- Fixed three that looked at the wrong thing: notebook search, scene double-click (now goes to a sign in that scene) and the printed glossary.
- Runtime bytes (`*.py *.js *.css *.html *.json`): 517,101 before, 510,727 after; 511,565 with the QA-4 change.

## QA-4 load time
- About fifty engine files were fetched one after another, after a script tag that held up the page. They are now fetched together, alongside Pyodide.
- Cold load to a working engine, 100 ms latency and 20 Mbit/s, 5 alternating runs, busy machine: median 11.4 s before, 5.9 s after.
- `measure-perf.py --check` (local server, no added latency): first interactive 3,861 ms before, 3,810 ms after. Over the 1,237 ms budget both times; the machine's load average was about 10.
- Deferred: loading the later planets and side rooms only when first opened (the engine imports them all at start).

## Open question
The Glyph Museum marks which notebook guesses are right, but `CLAUDE.md` says the notebook never marks an entry. Tests pin the museum's behaviour, so it was left.

## Not checked
A real phone or touch screen; the signed-in save round trip (the backend was blocked).
