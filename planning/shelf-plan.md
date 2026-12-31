# Movie shelf (working title): plan

Owner-only page. The user answered these on 2027-01-01 (question numbers from that chat).

## Decided
- Only the owner uses it (1a). Phone first (2a). Lives in this repo, self-contained, so it can be moved out later (22a).
- Movies first, TV later (3c). Books and comics later but the data is designed for them now (20a); comics as single issues and collected volumes (21c).
- Swipes (4b with up and left swapped): **right = seen, left = want to watch, up = hide**. "Not sure" button (7b). Buttons for every swipe too.
- Optional stars when marking seen (5b). Rewatches ignored (15a).
- Hiding gets longer each time and is never forever (6c): 30, 90, 180, then 365 days each time after.
- Filters: ready-made presets and your own saved filters (8c). Availability in the US and Australia (9c).
- History: swiping, search, and import from Letterboxd (movies) and Serializd (TV, with the TV step) (10c).
- Art: real posters first (11a); AI art may be tried later.
- Shelf: spines, tap to pull one out and flip it (12c). Holds everything watched (13a). Automatic sorting plus hand-arranged custom shelves (14c).
- 3D room after the flat shelf works (16a): cozy den (17a), free walking (18a; tap to glide would be acceptable), decorations partly available and partly earned (19c).

## Rules
- Data from TMDB (non-commercial use, credit TMDB; watch providers credit JustWatch). No ad bar on this page.
- The TMDB key stays on the backend (`TMDB_API_KEY`), never in the repo. No poster images committed.
- The repo is public: the owner gate only hides the page, so every backend route must require the owner account.

## Steps
| # | Step | Status |
|---|------|--------|
| 1 | Flat version: backend, search, swipe feed with filters, to-watch list, shelf, Letterboxd import | Built; not yet tried against real TMDB |
| 2 | Custom shelves by hand, decorations, more presets | |
| 3 | TV, with Serializd import (no official export found; check the account settings) | |
| 4 | 3D cozy den | |
| 5 | Books and comics | |

## Kept for later features
Asked for on 2027-01-01, not built yet: suggestions from watch history, "finish this collection" lists (film series and universes such as the MCU) and spine art that connects across a set. Step 1 already stores, for every film on a list, its TMDB collection, genres, keywords, director, top cast, production companies, release date, runtime, poster and backdrop (all in the JSON export).

## Files
`shelf/` (page), `app/shelf_*.py` and `app/routes_shelf.py` (backend), `app/tests/test_shelf.py`, `shared/tests/test_shelf_browser.py` with `shared/tests/shelf_fake_backend.py`.
