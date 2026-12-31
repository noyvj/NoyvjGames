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

## Added 2027-01-01
- Suggestions worked out from what has been watched and the stars given, each saying why it was picked. No AI service needed.
- "Finish this collection": every series or universe with at least one seen, closest to complete first, with the missing films addable to the to-watch list.
- Stacked shelves: movies are the base shelf, shows sit under them, everything else under that. A universe like the MCU uses all three; the movie count is the headline and the others have their own.
- Sets are in release order (2a).
- Connected spine art, like Hachette's DC Heroes and Villains books: one mural runs across the set, and the top of each spine shows that film's main character so it is recognisable. Use official images from TMDB (mural: one wide still sliced across the spines; top: a crop of that film's own poster or still, which the owner can swap and reposition; title: TMDB's title logo where there is one). Unseen films are faded gaps. Do not draw copyrighted characters by hand.
- Other big series get the same treatment, but hand-made lists and tuned spine art are only done after the history is imported, for series the owner actually watches. Plain film series work automatically from TMDB, with default art; do not hand-build sets in advance.

- Feedback 2027-01-01, done: "For you" is a filter chip in the swipe feed, not its own page; collections are shelves with greyed gaps; the MCU set is on top and other series are tagged In, Partly in, or Marvel but not MCU; smaller spine top with the title at the foot.

## Rules
- Data from TMDB (non-commercial use, credit TMDB; watch providers credit JustWatch). No ad bar on this page.
- The TMDB key stays on the backend (`TMDB_API_KEY`), never in the repo. No poster images committed.
- The repo is public: the owner gate only hides the page, so every backend route must require the owner account.

## Steps
| # | Step | Status |
|---|------|--------|
| 1 | Flat version: backend, search, swipe feed with filters, to-watch list, shelf, Letterboxd import | Live. Owner confirmed search and the Netflix filter 2027-01-01; Letterboxd import not yet tried |
| 2 | Suggestions from watch history, finish-this-collection lists, connected spine art (below) | Built 2027-01-01, tested only against a pretend TMDB; not yet tried with the real key |
| 2b | Custom shelves by hand, decorations, more presets | |
| 3 | TV, with Serializd import (no official export found; check the account settings) | |
| 4 | 3D cozy den | |
| 5 | Books and comics | |

## Stored for step 2
Step 1 already keeps, for every film on a list (imports included), its TMDB collection, genres, keywords, director, top cast, production companies, release date, runtime, poster and backdrop; all are in the JSON export. Title logos and alternative stills are fetched and stored (in `shelf_art`) the first time a seen film's set shelf is opened.

## How step 2 works
- Collections (Shelf tab, "Collections"): every TMDB series with a film seen, plus each universe in `app/shelf_universes.py` (the MCU: TMDB keyword 180547, made by Marvel Studios, at least 60 minutes, no documentaries or TV movies). Released films only; series with one released film are left out. Film lists are stored in `shelf_sets` and asked for again after a week.
- Set shelf: films in release order, one wide picture sliced across the spines (swappable, movable up or down), each seen spine's top a crop of the poster or a still (swap, drag, zoom; saved in `shelf_art`), TMDB's title logo or plain letters, unseen films as faded gaps. Shows will be a second entry in `shelves` under the films.
- For you: TMDB recommendations for the best-rated films, next films of series, the directors, actors, keywords and genres that keep coming up; the service filter is checked film by film where TMDB cannot filter itself. About 20 cached TMDB calls, more with a service filter (at most 40 checks).

## Files
`shelf/` (page), `app/shelf_*.py` and `app/routes_shelf*.py` (backend), `app/tests/test_shelf.py` and `test_shelf_sets.py`, `shared/tests/test_shelf_browser.py` and `test_shelf_sets_browser.py` with `shared/tests/shelf_fake_backend.py`.

## To check
- TMDB's terms are believed to limit how long data may be cached (about six months, not checked). Stored film details refresh only when a film is opened, so a periodic refresh may be needed.
