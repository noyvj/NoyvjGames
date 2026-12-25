# Notes: chronicle

## Owner decisions (answered 2026-12-23)

The owner answered these on the ideas sheet; "yes" means the recommended answer is accepted.

- **La10** Chronicle: the world mosaic (R4-CLP-8) gets one tile for every puzzle you solve in any set. Your note asked for several era maps and a one-location timeline map. May the first version be one world mosaic of simple coloured shapes (no borders, no country names), with era maps and the timeline map added later as separate items?
  Decision: yes. Say yes and the local AI can build the first mosaic; era maps and the location timeline then wait for your later answer.
- **La11** Chronicle: the branching "letters from a witness" story (R4-CLP-12) needs one real documented person. May it be Samuel Pepys during the Great Fire of London (2 to 6 September 1666): five short letters, a choice in each, then a reveal of what his diary says he actually did?
  Decision: yes (his diary is a primary source, the story is calm and a little funny). Say yes and the work moves to Claude to find three sources per claim; or name another person.
- **La12** Chronicle: the diplomat's seat (R4-CLP-22) needs one treaty with documented delegations. May it be the Treaty of Tordesillas (1494): you read the Spanish and then the Portuguese position before seeing what was signed, with a note on who was not in the room?
  Decision: yes (only two delegations, so it stays short). Say yes and the work moves to Claude to source it; or name another treaty.
- **La9** Chronicle: the archivist (R4-CLP-3) needs a look, with no generated images allowed. May it be a small lamp-like figure drawn in code (no face), who says one short line per shelf, and restoring a shelf means putting about five torn scraps back in place?
  Decision: yes. The lamp brightens as the shelf comes back, nothing is timed, and a wrong scrap simply slides back. Say yes and the local AI can build it; say "no" and describe the look you want.

## Moved from CLAUDE.md (2026-12-25)

- **Oct 8 wiring (Z-20, Z-27, Y-29):** `mountCopyResult()` in `app.js` (the last page part) mounts the shared `NoyvjCopyResult` button under the Archive (`#archive-copy-result`: percent of the set's archive found, found of total, achievements). Chronicle has no end screen, so the Archive is the nearest summary. Achievement rows carry `data-achievement-id` / `data-achievement-label` so `shared/achievement-share.js` can add Share to earned ones; a `#credits-link` anchor sits above the ad bar. NOT done: Open Graph / JSON-LD (Y-7, Y-8) because Chronicle is not hub-registered yet and has no `share/meta` or `share/jsonld` file, and the Desktop boot does not exist. Tests: `tests/test_wiring_oct8.py`.

- **Seed system (Z-1e, 2026-10-12).** Chronicle keeps its own seeding as the accepted seed system (not `shared/seed.py`): every puzzle is a pure function of its set id, version and round through a small splitmix64 (never `random`), pinned by the fixtures in `tests/fixtures/`; there is no player-typed seed because the sets are authored, and nothing in the game uses `random` at all.

## QI-54 (2026-12-24): timeline hint ladder
- `shared/hint-ladder.js` in `#hint-slot` of the timeline panel (`wireHints` in app.js). Rungs come from the top-level view key `ladder` (`views._ladder`): nudge (how many years the moments span), hint (where the first unlocked place's moment goes), answer (sends `show_answer`, so nothing is added to the archive). Cause web, Myth or record, Whose account? and Review have their own rungs (`views._mode_ladder`); `#hint-slot` moves under whichever board is up. Their answer rung sends that mode's Show action (Review has none: the rung only says the answer). Decision points have no ladder, since there is no right answer. No new save fields. Test: `tests/test_hint_ladder.py`.

## Desktop and phone extras (R4-CLPC and R4-CLMO, 2026-12-25)
No `pc.html`: `app-5-kit.js` sets `html[data-layout]` to `pc` (900px+ with a mouse), `phone` (640px or narrower, or touch) or `plain`; `A.kit.isPC()` / `isPhone()`. A part redraws by adding a function to `A.hooks` (run after every `render()` and `renderWeb()`). Ids used with `$()` must be static in `index.html`. No `Date.now` in page parts (`performance.now()`).
- Computer: `app-6-timeline` (Timeline so far lanes; on a phone a column with a century ruler), `-7-hover` (I key), `-8-canvas` (cause web pinboard, List view toggle), `-9-menu` (claim right-click, note box), `-10-compare` (also a sideways phone; H highlights), `-11-notes`, `-12-palette` (Ctrl+K), `-13-shelf`, `-14-poster` (Ctrl+P); arrow keys carry a card (`moveCard` in `app.js`).
- Phone: `-15-sheet` (bottom sheet, card tray; `A.openSheet`), `-16-link`, `-17-swipe` (fills a bin only; Check still decides), `-18-press` (long press; `A.onLongPress`), `-19-reading`, `-20-zoom` (double-tap, Z), `-21-offline` (fills the service worker's caches), `-22-pins` (long press or B).
- Engine: read-only `lanes`, `card`, `index`; `note_add`, `note_delete`, `mark_add`, `mark_remove`, `pin`. View keys `notes marks pins`; save keys the same, only when non-empty. **Never give out an unfound moment's date or source titles** (`study.card` gives publishers only).
- Tests: `tests/test_study.py`, `tests/test_extras_browser.py`.

## Made for you (R4-CLP, 2026-12-25)
- Later engine features live in modules listed in `EXTRAS` (game.py); each has `ACTIONS`, `READERS`, `view(cset)`, `saved()`, `merge(data)`. A save key appears only when non-empty. Page: `app-23-*.js` onward, styles in `made.css`; `A.panel(button, panel, draw)` opens a panel, `A.button(...)` makes a redraw-safe button.
- Every exercise counts: `progress.record(kind, id)` (the practice ledger) feeds the "things I understand" total (CLP-27).
- Modules: `progress` (ledger, checklist, goals), `shelf` (bookmarks, restore points), `classrun`, `play` (glitch hunt, logic grid), `puzzles` (shortest chain, case file, shared timeline code `CH2.`), `dig`, `tree` (Historian's Tree: one understood total point each; all node costs together stay far below the sample's total, and nothing already open is ever locked). The vault is page-only (`app-28-vault.js`) over the `archive` read.
- Exercises give out no date or source for a moment the player has not found. The shared timeline uses any card, labelled only by title, and adds nothing to the archive.
- R4-CLP-3, 8, 12, 22 (La9 to La12, built 2026-12-26): `scraps.py` (archivist), `app-31-mosaic.js` (one tile per solve, computed, nothing new saved), `letters.py` and `seat.py` (stand-alone sourced stories with their own SOURCES and CLAIMS; three sources each, read 2026-12-26; not part of any set and not yet reviewed by the owner). Left out for want of three sources: the King sending Pepys to the Lord Mayor, the gold he took to Woolwich, and the Tordesillas envoys' names.
