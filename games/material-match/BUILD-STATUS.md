# Material Match build status (handoff file)

Updated after every milestone. Read `planning/material-match-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `materials.py` + `materials.json` (30 materials, 153 sourced values, 12 flags), `rules.py`, `check.py`,
  `briefs.py` + `brief_kit.py` + `briefs_c1.py` (chapter 1, Tools), `tools/build_materials.py` + `tools/sheet.py` +
  `tools/sources_sheet.json`, `tools/solver.py`, tests (data guard, engine, fairness).

- M2 Shelf UI: `game.py` (handle / get_state / load_state), `views.py`, `shelf.py`, `render.py` (code-drawn swatches and
  parts), `index.html`, `style.css`, `app-1-core.js`, `app-2-brief.js`, `app-3-shelf.js`, `app.js`, favicon, save tests.
  Played in headless Chromium at 1280px and 320px: miss, clear, reload keeps the clear.

- M3: chapters 2 to 4 (32 briefs so far, all proved by `tools/solver.py`), points of view (`extras.py`, hidden until
  heard), hint ladder (`hints.py`), Materials Book, three goals.

- M4: chapter 5 (40 briefs in all, every one proved fair; stored answers use all 30 materials).

- M5 standard kit: opening screen, tutorial, `settings.js`, About (`info.py`: live summary read, "check the Wikipedia
  figures now" button, 45 of 45 found on 2026-12-24), What's New, keyboard help, light theme, `sources.json`,
  `changelog.json`, confirm dialogs, shell and browser tests. No difficulty setting (optional; left out).

- M6 achievements: `achievements.py` + `achievements.json` (14), panel and toast, reachability tests. "First check" means
  the first check since a brief was opened, so a miss never locks an achievement out.

## Next
- M7 Desktop boot, register.json, docs.

## Data notes
- No number is typed by hand: `tools/sheet.py` names the page, row and column; `build_materials.py` reads them. Refresh with
  `python3 tools/build_materials.py`; `--check` lists values that moved more than 10% without writing.
- A figure the sources do not give is left out ("not listed") and a brief asking for it is not met.
- Price words and shape codes are the game's own (the price word is labelled on screen as made up).

## Open problems / notes
- (none yet)
