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

## Next
- M8 mobile, accessibility and performance.

## Open problems / notes
- (none yet)
