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

- Feedback 2027-01-01, done (with step 2b): two more universes on Collections after the MCU, **DC films** and **Marvel, outside the MCU** (theatrical Blade, Deadpool, X-Men, Sony Spider-Man and the like).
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
| 2b | Custom shelves by hand, decorations, more presets; DC and outside-the-MCU universes | Built 2027-01-01, tested only against a pretend TMDB; finger dragging tried only in Chromium, not on an iPhone |
| 3 | TV, with Serializd import (no official export found; check the account settings) | |
| 4 | 3D cozy den | Built 2027-01-01, tried only in headless Chromium (software WebGL) against a pretend TMDB; not yet on an iPhone |
| 5 | Books and comics | |

## Stored for step 2
Step 1 already keeps, for every film on a list (imports included), its TMDB collection, genres, keywords, director, top cast, production companies, release date, runtime, poster and backdrop; all are in the JSON export. Title logos and alternative stills are fetched and stored (in `shelf_art`) the first time a seen film's set shelf is opened.

## How step 2 works
- Collections (Shelf tab, "Collections"): every TMDB series with a film seen, plus each universe in `app/shelf_universes.py` (the MCU: TMDB keyword 180547, made by Marvel Studios, at least 60 minutes, no documentaries or TV movies). Released films only; series with one released film are left out. Film lists are stored in `shelf_sets` and asked for again after a week.
- Set shelf: films in release order, one wide picture sliced across the spines (swappable, movable up or down), each seen spine's top a crop of the poster or a still (swap, drag, zoom; saved in `shelf_art`), TMDB's title logo or plain letters, unseen films as faded gaps. Shows will be a second entry in `shelves` under the films.
- For you: TMDB recommendations for the best-rated films, next films of series, the directors, actors, keywords and genres that keep coming up; the service filter is checked film by film where TMDB cannot filter itself. About 20 cached TMDB calls, more with a service filter (at most 40 checks).

## How step 2b works
- Custom shelves (Shelf tab, "My shelves"): a shelf holds films (rows in `shelf_custom_entries` pointing at `shelf_items`, so any media type later) and decorations, in one order. A film is put on from its card, from search or from the shelf's "Add films"; a film from search that is on no list is stored without one and shows as an outline. "Remove" takes a film off every custom shelf; moving it between lists does not.
- Arrange: hold and drag (a mouse just drags), or tap and use the buttons; keys are the arrows, Home, End and Delete.
- Decorations: 17 simple drawings (`shelf/shelf-decor.js`), five from the start, the rest earned (`app/shelf_decor.py`); once earned they are kept in `shelf_unlocks`. "Finish a collection" counts only series lists already fetched by opening Collections.
- Presets: the new ones carry a `group` and sit behind the "More filters" chip.

## Adding a set or a genre at once
- A shelf's page has "Add a set or genre"; a set's page has "Add to a shelf" (a shelf already named after the set is picked, else a new one with that name).
- Sets: any series or universe Collections lists, in release order, all released films (unseen ones as outlines) or only the seen ones. Genres: seen films, optionally the to-watch list too, in release order.
- One `POST /shelf/custom/bulk` (with `dry_run` for the count shown first), no TMDB calls: a set is the list Collections stored. Films already on the shelf are skipped and stay put; what does not fit (600 to a shelf) is counted and reported. One Undo takes off exactly what was added, and removes a shelf the add made if nothing else is on it; it lasts until the page is reloaded.

## Pictures across a long set
- A set's shelf gives every 5 films in release order (or 10, saved per set, `shelf_set_blocks`) one picture of their own. By default a wide still from one of the block's films, a seen one first, no two blocks alike. "Edit spine art" changes or resets each block's picture and height.
- The first block's choice is `shelf_sets.mural_path` / `mural_y`, so a picture chosen before blocks existed stays there.

## How step 4 works (the den)
- "Walk into the den" on the Shelf tab (`#den`). `shelf-den-open.js` is the only den file the flat page loads; Three.js 0.128 (the copy Continuum uses), the other `shelf-den*` files and their styles are fetched on the first visit, listed as `<link rel="shelf-den-asset">` in `shelf/index.html`. No backend change: it reads `/shelf/custom`, `/shelf/items?list=seen` and `/shelf/sets`, and a set's own page for its art when you are near it.
- Order on the bookcases: hand-arranged shelves with their decorations, then "Everything else" (seen films on no hand shelf and in no started set, in the Shelf tab's sort), then each started or finished set. A film on a hand shelf also stands in its set. The room gets longer, with free-standing double bookcases, as the collection grows.
- A case's picture is only drawn when it is near and in view: 320 spines at most on two atlas pages (480 on three with a mouse), the rest plain instanced colour; shelf labels 40 at most. Everything is freed on leaving.
- Controls: drag to look; on touch an on-screen stick, and tap the floor to glide; W A S D and arrows on a keyboard. "Go to shelf" lists the shelves and finds a film. Tap a case to take it out, turn it over, open its card. Switches for gliding, case animation, lamp flicker and dust, all off under reduced motion.
- Without WebGL, or if the engine does not load, a message and the way back to the flat shelf.
- Tests: `shared/tests/test_shelf_den_browser.py` (Three.js comes from the CDN, or `SHELF_THREE_JS=path`; skipped without either).

## The universes (`app/shelf_universes.py`)
- Each is a discover rule (companies, minimum length, no documentaries or TV movies; the two new ones also cinema releases in the US and no animation) plus lists of film ids that are always or never in it. Ids and companies were checked on themoviedb.org's public pages on 2027-01-01; what discover itself returns has not been seen (no key), so every film named by the owner is also listed by id.
- DC leaves out other DC imprints' films (A History of Violence, Road to Perdition, V for Vendetta, Stardust, RED, The Losers, The Kitchen) and keeps the cinema cartoons by id. Outside the MCU leaves out The Punisher (1989, straight to video in the US), Man-Thing, the unreleased 1994 Fantastic Four and Once Upon a Deadpool.
- Only the MCU offers a "next film" in For you; the other two gather unrelated runs.

## Files
`shelf/` (page), `app/shelf_*.py` and `app/routes_shelf*.py` (backend), `app/tests/test_shelf.py`, `test_shelf_sets.py` and `test_shelf_custom.py`, `shared/tests/test_shelf_browser.py`, `test_shelf_sets_browser.py`, `test_shelf_custom_browser.py`, `test_shelf_bulk_browser.py` and `test_shelf_den_browser.py` with `shared/tests/shelf_fake_backend.py`.

## To check
- TMDB's terms are believed to limit how long data may be cached (about six months, not checked). Stored film details refresh only when a film is opened, so a periodic refresh may be needed.
