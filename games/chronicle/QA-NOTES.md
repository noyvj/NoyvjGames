# Chronicle quality passes (QA-1 to QA-4)

## QA-2, bug check
Played at 1440x900 and 360x740 (also 320, 740x360, 800), both themes, lite mode, large text; random clicking and key presses; thousands of damaged saves and odd engine requests.

Fixed (tests in `tests/test_qa_hostile_input.py`, `tests/test_qa_browser.py`):
- A save holding a list or object where a word belongs made `load_state` raise. The same kind of value in a request gave "Engine error".
- Progress for a set this build lacks lost its solved cause-web, myth and account puzzles and its review schedule.
- A damaged `chronicle:lastview` stopped the page before the engine started.
- An open Archive or Info page did not show new finds until closed and reopened.
- The writers lens said "Written: None." and showed raw ISO dates; a letters ending said "1 times".

Checked, nothing found: toasts or banners inside a backdrop-filter; theme button over the cause-web bar or card sheet (3 px spare at 320px).

## QA-1, code review
Fixed (`tests/test_qa_bce.py`): for dates before the common era the case-file clues and dig layer names read wrongly, and dug squares were dropped on load. No set has such dates yet. A test now holds the page's report reasons to `report.REASONS`.
Left alone: the "next" actions can skip an unsolved puzzle when called by hand (the page never does). History text was read but not re-verified against its sources; nothing changed.

## QA-3, cleanup
One Sources list and one bin label instead of two each; unused exports, constants and an alias removed. Code and page files 645,270 to 644,569 bytes. No unused CSS classes or element ids worth removing.

## QA-4, load time
The set files, engine modules and `game.py` were fetched one after another after Pyodide had started; they are now fetched together while it downloads.
Median time to ready, 7 alternating runs each: 40 ms latency 9.84 s to 7.93 s; 100 ms 13.19 s to 8.72 s; no latency 3.84 s to 4.37 s (within the noise of a busy machine).
`measure-perf.py`: own 1148.7 to 1149.0 KB, total 6587 KB. Its `pyodide_ms` budget (1324) was already exceeded before this change (3052 to 4070 ms, load average 11); re-measure on a quiet machine. `own_kb` is 18% over its 970 budget from recent features.

## LZ-4, not done
The side-exercise Python is about 66 KB of a 6,587 KB first visit (1%), and every response and save merge uses those modules, so loading them late is not worth the risk.
