# Zero-G Shift

Seed: `planning/zero-g-shift-plan.md` (Quick ideas round A9, TODO QI-9). Personal project, no BCM tag, working title. Built 2026-10-11 by a background agent.

## One-line pitch
In a weightless cargo bay every thrust sends you or a crate gliding until something stops it, so you plan each slide to dock every crate. Forty-eight bays on six decks of the freight hauler Marrow.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. `game.py` is the single engine entry point (`handle(json) -> json`, `get_state()` / `load_state()` for the shared save widget); the page is four glue-only scripts (`app-1-core.js` helpers, engine list and `send()`; `app-2-bay.js` the bay, swipe, keys, slide animation; `app-3-panels.js` stats and the Bays panel; `app-4-kit.js` About, What's New, difficulty picker, tutorial steps; `app.js` wire and boot). The bay, the pieces and the ship are SVG strings built in Python (`render.py`) so their markup is unit-tested.
- Runs from any static server. No audio files, and no sound at all in this build. Python 3.9 locally (Pyodide 3.12): no 3.10+ syntax in engine code.

## Core constraints (do not violate without asking)
1. Rules, search and hints are pure and deterministic: no clock, no randomness in the engine (a test scans it). `tools/gen.py` uses a seeded `random` to FIND bays; its output is frozen in `bays_*.py`.
2. No timers, energy, grinding or progress loss; no roguelike, deck or card mechanics; no mandatory leaderboard; no all-good hero.
3. A wrong thrust is never a dead end for the player: Step back and Restart are free and unlimited (Step back straight after a Restart brings the set-aside attempt back), hints are free, "Can I still win?" never changes the position; states only go up.
4. Every bay is proved by the solver in tests: solvable, par stored and equal to the shortest solution, par at least 4, at most 3 shortest solutions (so a stored hint line is fair), and the deck's new part really needed.
5. No colour-only encoding: crates and pads carry a shape and a letter.
6. Every deck and every bay is open from the start (the plan's "deck n+1 opens at 5 of 8" was dropped: the owner's profile wants objectives with no strict order).

## Rules as built (`rules.py`)
- Cells: `#` wall, `o` post (works like a wall, drawn as a pillar), `.` floor, `h` hatch (a crate slides through, you cannot), `b` bumper (stops you on it, crates roll over), `=` airlock door (shut until every pad of the bay's `door` letter holds a crate), `A-D` dock pad, `1-4` crate of kind A-D, `@` you.
- One move = one thrust U/D/L/R. You slide until blocked. If the next cell holds a loose crate, you stop where you are and the crate slides until blocked (a "push"; a crate never pushes a crate; a pad of its own kind stops it and it docks for good; another kind's pad is slid over). A move that changes nothing is refused. A bay is clear when every crate is docked. The player does not recoil.
- A state is `(player cell, sorted tuple of crates)`, crate = `kind << 7 | cell`; identical-kind crates are interchangeable so the search space stays small.

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine and solver | `rules.py`, `solver.py` (full-graph BFS: par, shortest lines, dead states), `tools/gen.py` + `tools/build_bays.py`, deck 1 (8 bays) with proofs | Done |
| 2 | Bay UI | SVG bay, swipe/keys/buttons, slide animation (toggleable), step back and restart, Can I still win?, save contract. Playable slice | Done |
| 3 | Decks 2-4 | 24 more bays, posts, pads, hatches, manifest panel; every bay open from the start | Done |
| 4 | Decks 5-6, hints, goals | 16 more bays (48), bumpers and doors, hint ladder, three-goals strip, par medals. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, difficulty picker, About, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Pending |

## Working conventions
- Commit only this folder with a pathspec commit, then tag `zero-g-shift-milestone-0N`. Hub registration is a separate later job.
- Tests: `python3 -m pytest -q games/zero-g-shift`; lint: `python3 -m flake8 --extend-ignore=E501 games/zero-g-shift`.
- Finding bays: `python3 tools/build_bays.py [deck ...]` rewrites `bays_<deck>.py` from the search settings in `tools/texts.py` (deterministic).

## Milestone 1 notes
- `solver.Analysis(bay)` walks the whole position graph from the start (the largest authored bay has well under 40,000 positions; a test caps it), then searches backwards from every cleared position, so one table answers par, the number of shortest solutions, "can this position still be won", the best next move and one stored shortest line. `solver.analysis(bay)` caches it per bay. `first_broken_move(bay, line)` binary-searches a played line for the move after which the bay could no longer be cleared (winnable prefixes stay winnable going backwards).
- Plan deviation: deck 1 ("Cargo Floor") is one crate on open floor with a few wall segments, deck 2 ("Crates") has two or three crates with their own shapes and letters, deck 3 adds posts and duplicate kinds. The plan's "Crates (one crate)" would have made decks 1 and 2 the same.

## Milestone 2 notes (Bay UI)
- `game.py` actions: `open`, `pick {bay}`, `next`, `thrust {d}` (U D L R), `back`, `restart`, `check`, `reset`. The reply is the whole view: `ok message bay verdict move decks totals tally`. `bay` has `id name number of deck deck_name deck_new rows w h cell pad svg label words moves line par best medal docked crates clear_now status can_back can_restart undo_restart next door door_open`; `move` is the last thrust for the slide animation (`d`, `player [[x,y],[x,y]]`, `push` or null) and is never saved.
- An attempt is the string of moves played in a bay (`lines[bay]`, replayed through `rules.replay`, at most 400 moves). Step back drops the last move; Restart empties the line and sets it aside (`aside[bay]`), and Step back with an empty line brings the aside back; any new thrust forgets the aside. "Can I still win?" (`check`) uses the full-graph solver table (`solver.analysis`, the four most recent bays kept) and names the move that broke the bay via `first_broken_move`; it never changes the position. A clear bay takes no more thrusts (Step back or Restart to try for fewer moves).
- Clearing records the fewest moves in `cleared[bay]`; medals (`progress.medal`): Par (at par), Par + 3 (within 3 of par), Done. States only go up.
- Save (`get_state`, only non-default keys, a fresh game is `{}`): `schema cur cleared lines aside tally rungs facts`. `facts` = `long` (longest slide seen, cells), `hatch`, `back_out` (a Step back from a position that could no longer be cleared) and `pure` (bays cleared in exactly par with no hint). `load` validates each field: cleared values must be whole numbers from the bay's par to 400, lines are cut back to the moves that really play.
- Page: swipe on the bay, arrow keys or WASD, the four thrust buttons, Z/B/Backspace step back, R restart, C check. Slide animation is a CSS transition of the player and pushed crate (`glide()` in `app-2-bay.js`), switchable in Settings (`zero-g-shift-animate`) and off when reduced motion is on.
- Files the page fetches at load (for the later service-worker precache): `index.html`, `style.css`, `settings.js`, `app-1-core.js`, `app-2-bay.js`, `app-3-panels.js`, `app.js`, `icons/favicon-zero-g-shift.svg`, `game.py` and the engine modules `rules.py solver.py bays_cargo.py bays.py progress.py render.py`. `tools/` is never loaded.

## Milestone 3 notes (decks 2-4, manifest)
- Decks 2 Crates (`bays_crates.py`), 3 Posts and Pads (`bays_posts.py`), 4 Hatches (`bays_hatches.py`), 8 bays each, found by `tools/build_bays.py` (deterministic seeds, frozen files, never edited by hand). Deck 3's search keeps only bays where taking the posts away changes the par AND swapping two pad letters does (`feature: "post+pads"`); deck 4's keeps bays where removing the hatches changes the par. `tests/test_decks.py` re-proves those facts for every bay of decks 2-4 (deck 2: at least two kinds and the pad letters really matter; deck 3: posts needed; deck 4: hatches needed; deck 3 has a bay with two crates of one kind).
- Plan deviation (owner's profile): no deck gating, every deck and bay is open from the start, in any order; the Bays panel is the Cargo Manifest.
- `manifest.py`: a ship cutaway SVG (hull, one row per deck, one cell per bay: a tick when delivered, a gold ring and the letter P at par, a `+` stamp for the Par + 3 medal, a heavy outline for the bay you are in), plus a words label on every cell ("Deck 2, bay 3, Sorting Floor: delivered in 8 moves, Par medal") and the line "N of 48 bays delivered, M par medals." Cells are real buttons (`tabindex`, Enter or Space picks the bay). The view carries `manifest {svg rows delivered par of text}`.
- Typical bay sizes: 400 to 6,000 positions, so the full-graph solver answers "Can I still win?" at once even in Pyodide.

## Milestone 4 notes (decks 5-6, hints, goals, medals)
- Decks 5 Bumpers and Doors (`bays_doors.py`: two bumper-only bays, then six with an airlock door) and 6 The Long Hold (`bays_hold.py`: 9x9 to 10x10, hatches, bumpers, posts and often a door together, pars 12 to 22, up to about 6,000 positions), found by `tools/build_bays.py 5 6` (about 15 minutes) and frozen. `tests/test_decks.py` proves: deck 5 needs its bumpers or its door, deck 6 is big and mixes at least three parts, and a deck-6 slide of 8 cells exists (for the Long Slide achievement).
- Hint ladder (`hints.py`, actions `hint` and `play_answer`): rung 1 Nudge (the first crate the shortest way from the CURRENT position sends gliding, with an area of the bay, never a cell), rung 2 Hint (the first move of that way as an arrow on you), rung 3 Answer (the whole way as a dotted path with numbered stops plus a numbered list in words, and a "Play it" button that plays the moves as real counted thrusts after a ConfirmDialog, except on Easy). The first button says "Would you like a suggestion?". Everything comes from `solver.analysis(bay).line_from(position)`, so a hint stays useful after wandering; in a position that can no longer be cleared the ladder says so and offers no path. Rungs are saved per bay (`rungs`), `hints` is in the tally, hints never change a clear, a record or a medal. Bays cleared after any hint are not "Nothing Wasted" candidates.
- Difficulty (engine global `difficulty`, never saved, set by the action `difficulty {level}`; the shared picker is mounted in milestone 5): Normal as above; Easy = the first press opens nudge and hint together and Play it needs no question; Hard = no rung 3 and no Play it. Bays, rules, clears, medals and goals are identical on all three.
- Goals (`goals.py`): the next 3 not-done of a fixed list of 14 (first delivery, finish each deck, 10/24/48 bays, 5/20/48 par medals, a perfect hold), bars plus text, any order. `notes.py`: 48 one-line loadmaster notes shown as story text when a bay is cleared (`verdict.line`; the shared Story toggle hides them).
- Medals: Par / Par + 3 / Done from `progress.medal`, shown in the clear card, the Bays panel and the Cargo Manifest; the stats strip is Bays cleared, Par medals, Moves, Decks done.
- New engine modules in `ENGINE_MODULES` (dependencies first): `bays_doors bays_hold manifest notes hints goals`. View gained `goals goals_summary difficulty` and `bay.hint`.

## Milestone 5 notes (standard kit)
- Opening screen (`shared/opening-screen.js`, New Game offers the tutorial), skippable 10-step tutorial (`shared/tutorial.js`, the Tutorial button reopens it; steps in `app-4-kit.js`, with a hook `window.zeroGShiftTutorialSteps` for the Desktop boot), difficulty picker (`shared/difficulty.js`, mounted in `#difficulty-slot`, never saved, sent to the engine as `difficulty {level}`), About panel (`info.py`: framing that says plainly the game is fiction and a simplification, how it works, inspiration named only, a pledge), `sources.json` kept in step with `info.py` by a test, What's New (`changelog.json`, panel plus `shared/whats-new-banner.js`), keyboard help (`shared/keyboard-shortcuts.js`, press `?`), ConfirmDialog before the reset and before Play it (not on Easy), light theme (every colour variable has a light value, tested), text size, reduced motion, slide animation switch, high contrast, skip link, a polite announcer line for every move, 44 px targets, a visible focus ring.
- Plan deviation: the plan's "real-world facts" are none (fiction). The About page names Sokoban and ice-sliding puzzles as inspiration only (`sources.json` group `inspiration`) and no fact needs a read date, so no source was invented.
- Deliberately NOT included yet: `shared/last-played.js` and service-worker registration (hub registration, QI-9-R).

## Achievements (milestone 6)
- `achievements.py` holds the table `(id, label, description, fact, need)`, `facts(cleared, extra, pure)`, `earned`, `view`, `summary`; `achievements.json` is the hub manifest (a test keeps them equal). Fourteen, in manifest order: First Delivery, Ten Bays, Twenty-Four Bays, All Forty-Eight, Deck Done (a whole deck delivered), Four Decks, At Par (5 par medals), Par Hand (20), Perfect Hold (every bay of one deck at par), Long Slide (one slide of 8 cells or more, yours or a crate's), Doorkeeper (clear a bay that has an airlock door), Hatch Runner (a crate slid through a hatch), Back Out (a Step back from a position that could no longer be cleared), Nothing Wasted (a bay cleared in exactly par with no hint asked on that bay).
- Derived from the cleared bays plus the saved `facts` (`long`, `hatch`, `back_out`, `pure`); `get_state()` writes `achievements_earned` only when something is earned (a fresh game still saves as `{}`) and `load()` never reads it back. The view carries `achievements` (id, label, description, earned, have, need) and `achievements_summary`.
- Reachability: `tests/test_achievements.py` plays all 48 stored lines through the real actions on Easy, Normal and Hard, then a real slide of 8 cells, a dead end and a Step back, and checks all 14 are earned; each threshold is also tested one short. A bay cleared after Play it or any hint is never "Nothing Wasted".
- Page: Achievements button (with the count), panel (`#achievements-panel`, list with `data-achievement-id` / `data-achievement-label` hooks and the shared Share button via `shared/achievement-share.js`), a toast and an announcer line when a clear earns one (never when a save is loaded or the ship is reset: `knownEarned` is reset to null first).
