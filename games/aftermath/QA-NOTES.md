# Aftermath quality passes (LZ-4, QA-1 to QA-4)

## LZ-4 load on demand
`modules.json` holds the Desktop view, the phone view, Watch mode and "More to do"; `changelog.json` is read after the game starts. Game folder bytes at engine-ready, before and after: wide Classic 903,657 to 758,162; phone 903,657 to 771,330; Desktop 918,948 to 785,333. Tests: `tests/test_lazy_packs.py`.

## QA-2 bug check
Fixed:
- A damaged save could half-replace the running game before failing; a damaged stored record or progress code could break the page.
- Toasts took clicks, and an older toast's timer hid a newer one.
- A narrow Desktop page docked its side column as a phone page does.

Tests: `test_bad_saves.py`, `test_bad_storage.py`, `test_qa_browser.py`.

Seen, not fixed (outside this folder):
- At 360px the shared floating theme and story buttons overlap the docked turn buttons (same on main).
- Desktop page at 360px: the toolbar icons stack over the title. Probably the shared pc shell; not confirmed.

Not verified: a real phone, a screen reader, sign-in and cloud saves.

## QA-1 code review
Fixed: importing a progress code could leave an untouched run numbered so that it could never pay out; a full localStorage could raise during a marathon.

Needs a decision: loading a save whose run number is at or below this browser's highest paid-out run pays nothing and says nothing (the double-award guard). Should the page say so?

## QA-3 bloat
Removed unused functions and a constant, shared one skill lookup between the two views, shortened history comments. No unused CSS or ids found (the flagged ones are built at run time). Runtime files: 1,082,703 to 1,077,942 bytes.

## QA-4 load time
Changed:
- `pyodide.js` moved from the head (render blocking) to just before `boot.js`, with a preload.
- `boot.js` asks for every Python source and data file at once while Pyodide downloads, not one group after another.

Measured on a 100 ms link, builds taken in turn, median of 9 cold loads (the machine was busy, so read the differences, not the absolute times):

| | main | before QA-4 | after |
|---|---|---|---|
| Engine ready | 8.1 s | 8.3 s | 6.6 s |
| First paint when the CDN takes 3 s to answer | 3.9 s | 4.0 s | 0.6 s |
| Own files at engine-ready | 1,615 KB | 1,507 KB | 1,506 KB |

With a fast CDN, first paint is unchanged (about 1 s). Test: `tests/test_load_order.py`.

Deferred:
- `save-widget.js`, `run-code.js` and the other shared scripts are the largest files left in the boot; they are not this folder's.
- The Python parts (about 630 KB) are all needed before the first render. Splitting more panels into packs means breaking import chains; not done.
- The Pyodide download is most of the wait and is out of reach here.
- `scripts/measure-perf.py` reports Aftermath over budget on main as well; its `own_kb` disagreed with a direct count of the same build (922 against 1,507 KB), so the byte figures above are direct counts.
