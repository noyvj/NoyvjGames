# Overclock build status (handoff file)

Updated after every milestone. Read `planning/overclock-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Reactor Ring engine: engine.py, content.py, content/{modules,ships,enemies}.json, 26 tests.
- M2 Sectors, runs and score: content/sectors.json, run.py, game.py, view.py, words.py, progress.py, search.py, tools/solve.py + plans.json (all 36 medals proved on Hard with the starting kit).
- M3 Skill tree and save: content/tree.json (10 nodes, 22 cores; 36 medals available), presets, get_state/load_state with field-by-field checks.
- M4 Playable page (first complete game): index.html, style.css, ring.css, app-1..4 + app.js, goals.py, favicon; browser tests play a sector, buy an unlock, save and load.
- M5 Settings (text size, animation, glow, shake, reduced motion, contrast, list view, theme), difficulty, confirm dialogs, Start over, story off by default, sound switch; content JSON validation was done in M1/M3.
- M6 15 achievements (all proved earnable by play), Collection page with percent, What's New and changelog.json.
- M7 Opening screen, 11 step tutorial, About panel, keyboard play with a ? help card, suggestions only on request (a nudge, then a move), sources.json.
- M8 320px phone layout with the forecast and Fire docked above the ad bar, list view, screen-reader turn reports, keyboard focus kept on the next button, 8 slot ship checked; actions take under 5 ms.

- M10 Opt-in leaderboard (`overclock/total_score`; reaches players once the backend redeploys). Desktop boot (`pc.html`, part of M11).

- Desktop extras (R4-OCPC-1 to 10) and phone layout (R4-OCMO-1 to 10), 2026-12-25. Saves are unchanged except an optional `swapped`
  list in an open fight (old saves load; a swap already made in one cannot be taken back).

## Next
- Separate steps: hub registration (register.json is ready) and the rest of Pass 2 (more sectors and modules, challenge sectors, training and watch modes).
- At registration: add `pc.html`, `pc.css`, `pc.js` to the service worker list if the script does not, and "overclock" to the game names in `leaderboards.html`.

## Open problems / notes
- Until the game is registered, `shared/tests/test_smoke_everything.py::test_every_game_folder_is_covered` fails for it; `scripts/register_game.py overclock` adds it (register.json has the fuzzer requests).
- Medals are proved earnable with the starting ship (Wren) only. Skiff and Heron are extra ways to play, not needed for any medal.
- Balance: firing with no swaps loses; a player who looks one turn ahead clears most sectors, so it sits on the easy side.
- Difficulty changes hull and enemy hit strength only, so the Hard reference plans work on every difficulty.
