# Tide QA notes (LZ-4, QA-1 to QA-4, 2026-12-27)

## LZ-4: lazy packs (`modules.json`)
The puzzle shed (now with harbour mysteries and chart reading), the boatyard, two harbour views, the specimen jar facts
and the phone layout are fetched when first needed. Rescue boats and wreck sites stay at boot (they save a value).
Boot bytes from the site, against main:

| Page | Before | After |
|---|---|---|
| Classic, desktop | 1,803 KB, 75 Python files | 1,708 KB, 64 Python files |
| Classic, 360px | 1,803 KB | 1,740 KB (phone layout loads here) |
| Desktop page | 1,859 KB | 1,763 KB |

## QA-2: bugs fixed (tests in `tests/test_qa_saves.py`)
- A hand-edited save could stop the game: text or infinity in a number or history, a list or object where an id belongs.
  Bad values now keep the running value or are dropped.
- Names, chronicle lines and ticker messages were put into the page as HTML, so markup in a name or a save ran.
- Rewind after loading a save brought back the run the save had replaced. After a planner commit it went back two
  seasons. A five-season batch that could not start used up the last rewind. A checkpoint replay gave the charge back.
- The smoke test's "crew wages goes negative" is the money-flow record listing wages as a minus. Funds never go below 0;
  `shared/tests/smoke_support.py` already allows it.

Played in headless Chromium (both pages, 1440x900 and 360x740, both themes, lite mode, 500 random actions each with
every harbour group open): no page errors, no horizontal overflow.

## QA-1: review
- Fixed: a town-meeting wall that completed the top tier gave no message and made "fortified in time" unreachable.
- Deferred (owner's call): storm surge stops growing after the 20th storm, because it counts the 20 storms kept in the log.

## QA-3: cleanup
Source (py, js, css, index.html): 1,018,368 to 1,012,462 bytes. Unused constants, functions and imports removed, the two
money-flow name tables joined, stale comments trimmed. No unused CSS or ids (the ones built from parts are used).

## QA-4: load time
Files are now asked for while Pyodide downloads. Seconds to a ready button, median of 5, alternating, on a busy machine:

| Network | Before | After |
|---|---|---|
| Local server | 5.5 | 5.3 |
| 100 ms, 20 Mbit/s | 8.5 | 6.5 |

`scripts/perf-budget.json` (1.4 s Pyodide) is exceeded on this machine either way.

## Not checked
Real phones, Safari, Firefox, offline through the service worker, the live backend (friend's harbour, community figure).
