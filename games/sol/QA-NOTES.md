# SOL QA notes (QA-2, QA-1, QA-3, QA-4; 2026-12-25)

## QA-2 bug check
Played both pages in a browser at 360x740 and 1440x900 (both themes), the Mars and Venus starts, resets, rapid
clicks, a hidden tab and lite mode; fuzzed every save key with wrong values.

Fixed (tests in `tests/test_qa_loading.py`):
- Damaged or hand-edited saves could stop the game (61 kinds of crash). Values are checked on load; numbers are pulled
  into range (at most 100,000 of a building on one world); unknown keys inside a world are dropped.
- A non-object save is refused. A stats code can no longer leave a fraction in a counter.
- Thousands of buildings (sandbox) overflowed the price formula; huge counts froze the price panels.
- Mars and Venus starts showed the Earth summary before Earth was open, and said research costs Iron.
- Nine-digit counts overflowed a 360px screen. The Governor's remark moved the Travel buttons every second.
- The Desktop difficulty picker was unreadable at 360px. The budget label said "of Iron".

## QA-1 code review
Fixed (tests in `tests/test_qa_review.py`): the cheapest-fix line used its own trade price formula (overflow, ignored
sandbox); a research chain in a Mars or Venus start paid the closed Earth; a prestige question left open over a loaded
save still prestiged; the Sky City Mars share is now one helper.

Not changed:
- On the Desktop page, with nine-digit counts the resource chips can wrap to a second row and back, shifting the page.
- `shared/confirm-dialog.js` does not close on Escape (seen on Reset; it needs an Escape = Cancel key handler).
- In a Mars or Venus start a capsule still counts Earth, and trade routes can point at a locked world (as in a normal
  start).
- `research_fund_cost`, `UNDEVELOPED_BODIES`, `scarcity_leaderboard_entry` are used only by tests.

## QA-3 bloat
Runtime files (all `.py .js .css .html .json` except `pc.html`): 973,189 to 950,157 bytes. Removed four unused names,
a repeated CSS rule and build-history comments. No unused ids or classes (the ones that look unused are built by name).

## QA-4 load time
Phone size, 150 ms added per request, median of 7 loads: game ready 8.5 s to 6.4 s (Python files are now asked for
together, while Pyodide downloads). With `pyodide.js` answered 4 s late, first paint 5.2 s to 0.2 s (its tag moved to
the end of the page). Same 159 local requests, about 1.4 MB uncompressed.

Deferred: `scripts/measure-perf.py --check sol` is over budget (the budget is from before the round-4 features; its
own-bytes figure also swung from 888 KB to 1470 KB between runs with the same requests). Getting under it means loading
the More-dialog views only when opened, which needs a list of their titles up front.
