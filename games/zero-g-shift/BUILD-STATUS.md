# Zero-G Shift build status (handoff file)

Updated after every milestone. Read `planning/zero-g-shift-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 Engine and solver: rules.py, solver.py, tools/gen.py + build_bays.py + texts.py, deck 1 (8 bays) with proofs.
- M2 Bay UI: game.py, render.py, progress.py, index.html, style.css, settings.js, app-1..3 + app.js, favicon, save contract, tests (engine, save, render, shell, pledge, one browser test).

- M3 Decks 2-4 (24 bays, posts, pads, hatches), manifest.py + Cargo Manifest panel, tests/test_decks.py, test_manifest*.py, test_play_all.py.

- M4 Decks 5-6 (48 bays), hints.py (ladder + Easy/Normal/Hard in the engine), goals.py, notes.py, medals in the UI. First complete game.

- M5 Standard kit: opening screen, tutorial, difficulty picker, About (info.py) + sources.json, What's New + changelog.json, keyboard help, app-4-kit.js.

- M6 14 achievements: achievements.py, achievements.json, panel + toast + share, reachability tests.

- M7 Desktop boot: pc-config.json, pc.css, pc.js, generated pc.html, register.json, tests/test_desktop_boot.py, final docs. Live pass at 1440x900 and 360x740 done.

## Next
- Nothing left in the folder. Hub registration (QI-9-R) is the main session's job: `python3 scripts/register_game.py zero-g-shift` (see "Hub registration" in CLAUDE.md).

## Open problems / notes
- Local Python is 3.9: engine code avoids 3.10+ syntax.
- To rework a deck: edit its profiles in `tools/texts.py`, run `python3 tools/build_bays.py N` (deck 6 takes about 15 minutes), run the tests.
