# Herd quality passes (2026-12-25)

## LZ-4 load on demand
- Ranch of the Week (`herd_week.py`) and More to do (`more-panel.js/.css`, `more.js`) are packs in `modules.json`.
- The Desktop views (`herd_desk.py`, `pc-desk.js`, `pc-compare.js`, `pc-tools.js`) are no longer fetched by Classic.
- More to do keeps its round bookkeeping and loads by itself once a robot or a new animal is there to show.
- Cold boot, Classic: 139 files / 1,433,773 bytes before, 134 files / 1,388,288 bytes after (the shared loader costs
  32 KB of what was saved). Desktop: 1,501,292 before, 1,502,739 after (it needs its views; it now pays the loader).

## QA-2 bug check
- Played: Classic and Desktop at 1440 and 360 wide, both themes, tutorial, lite mode, rapid clicks, undo, sandbox,
  watch mode with a hidden tab, junk codes and junk browser storage. No page errors or sideways overflow.
- Fixed: hand-edited saves with huge or wrong-typed values crashed or stalled the page (now refused or clamped);
  the real-world comparison chart cut its second bar in half; some light-theme text was too faint.
- Not verified: a real phone or screen reader, and live backend calls (blocked in the local run).

## QA-1 code review
- Fixed: loading a save (or undo) kept the last farm's event card, round chips and "better than last round" mark, so
  an event could be applied to the wrong farm; undo after buying a legacy perk lost the perk's head start on this farm;
  an earlier toast's timer hid a later toast; a same-round callout wrote over the streak and save message.
- Tidied: two copy-pasted toast functions are one; three repeated numbers now use their named constants.
- Deferred: the "buy 2 cows" event files one purchase line for two cows, so one of them counts as bought in round 1
  (ages and hall of fame only). `test_farm_events.py` pins the one-line form, so it was left alone.
- Deferred: barn-robot parts can be earned again by loading an old save and advancing (nothing on the farm changes).

## QA-3 bloat cleanup
- Removed a second, rougher herd-slider script in `settings.js` that Python always wrote over, and four unused
  constants. The five files touched went from 75,988 to 73,643 bytes (2,345 cut, all on the boot path).
- Checked: no unused CSS selectors or repeated rules (the apparent ones are built from parts at run time).
- Left alone: long explanatory comments, and `_lerp_color`, which is copied in Canopy (a shared helper would fix both).

## QA-4 load time
- `boot.js` now asks for all of Herd's Python and data files at once, while Pyodide is still downloading, instead of
  one group after another.
- Time until the game is ready with a 100 ms delay added to every file from the site (5 cold loads, median): Classic
  5.9 to 6.6 s before, 4.1 to 4.7 s after; Desktop 6.6 s before, 5.0 to 5.1 s after. The test machine was busy
  (load average 12 to 16), so treat the figures as rough.
- With no added delay `measure-perf.py` shows no difference beyond noise (4.2 to 4.3 s before, 4.3 to 5.5 s after).
- Not done: `scripts/perf-budget.json` still holds a much older Herd baseline, so `--check` fails before and after.

## FY-29 balance values
- Listed in `NOTES.md`, "Balance values chosen". One was broken: the poultry-only medals (0, 100, 200) were all won by
  one bird. Now 200, 320, 400; the numbers in `test_modes.py` moved with them and two play-through tests were added.
- Limit: this holds without the free extras. With golden cows, policy cash and feed blends one bird can still take gold,
  so fully tying the medal to the flock would need a rule change (owner question, not made).

## Final check (2026-12-27)
- After merging main: all Herd tests pass (929, browser ones included), shared Herd tests pass, and a sweep that pressed
  every visible button on both layouts at 360 and 1440 wide found no page errors or sideways overflow.
