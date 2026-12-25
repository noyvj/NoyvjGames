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
