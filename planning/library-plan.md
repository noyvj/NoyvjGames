# Library and records puzzles (TODO-NEXT DP-LI-1 to DP-LI-6)

The dream game's library puzzles (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first, the same way as the builder's
workshop and sawmill puzzles (`planning/workshop-plan.md`, `planning/sawmill-plan.md`). Not on the hub yet: the owner checks the feel first.
The theme follows the chosen story (the Ledger of the Cabin): papers left by the people who lived here before. All names and text are invented.

| TODO | Folder | Working title | Puzzle | Levels | What a solved level gives |
|---|---|---|---|---|---|
| DP-LI-1 | `games/library-catalogue/` | Catalogue Sort | Shelve books by records about title, author, colour and subject | 20 | a catalogued shelf |
| DP-LI-2 | `games/library-torn/` | Torn Page | Rejoin torn scraps by their edges and what is written on them | 20 | a mended page |
| DP-LI-3 | `games/library-cipher/` | Margin Cipher | Decode a margin note with a key hidden on another book's page | 20 | a margin note |
| DP-LI-4 | `games/library-order/` | Reading Order | Put undated letters and journals in the order written | 20 | a sorted bundle |
| DP-LI-5 | `games/library-family/` | Family Tree | Fill a tree from scattered records (BIG) | 30 | that family's quest |
| DP-LI-6 | `games/library-map/` | Map Restoration | Fit map fragments so coastlines and roads carry on | 20 | a map sheet |

Every level has exactly one answer, proved by each game's tests. Margin Cipher also records a best result (the first key tried reads it).

## Shared with the workshop and sawmill
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py`, unchanged.
- `shared/library_core.py` and `shared/library-words.js` are the only library additions: the reset message, done and locked wording, and little
  bound books in place of the little buildings.

## Before putting them on the hub
`python3 scripts/register_game.py library-<name>` per game, then add to `sw.js` the shared files the script does not list: `workshop_core.py`,
`library_core.py`, `workshop-kit.js`, `library-words.js`, `workshop-settings.js`, `workshop.css`. The smoke harness, server catalogue name, size
budgets and save fixtures are already in place.

## Feel questions for the owner
- Torn Page's first chapter is solved by straight edges alone (a tutorial); words only matter from the second. Is that the right ramp?
- Margin Cipher's page words are all buttons, so trying every word works. Is the "first key you try" best result enough to make reading worthwhile?
- Reading Order and Family Tree are the most text-heavy. Is that right for the librarian?
- Family Tree has no genders (parent, child, older sibling). Keep it that way?
