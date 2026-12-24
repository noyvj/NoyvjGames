# Material Match build status (handoff file)

All seven milestones are done. Read `planning/material-match-plan.md`, `CLAUDE.md` here, then this file.
Hub registration was deliberately left for the session that registers games (`register.json` is ready).

## What is here
- Engine (plain Python, no DOM): `materials.py` + `materials.json` (30 materials, 153 sourced values, 12 flags),
  `rules.py`, `check.py`, `briefs.py` + `brief_kit.py` + `briefs_c1.py` to `briefs_c5.py` (40 briefs), `hints.py`,
  `extras.py` (points of view, Materials Book, three goals), `achievements.py`, `info.py` (About), `shelf.py`,
  `render.py` (code-drawn SVG), `views.py`, `game.py` (handle / get_state / load_state).
- Page: `index.html`, `style.css`, `app-1-core.js` to `app-5-kit.js`, `app.js`, `settings.js`.
- Desktop boot: `pc-config.json`, `pc.css`, `pc.js`, `pc.html`. Regenerate only this game's page with
  `scripts/generate-pc-pages.py` (its `build("material-match", cfg)`), never edit `pc.html` by hand.
- Data tools: `tools/sheet.py` names the page, row and column of every figure; `tools/build_materials.py` reads them
  (`--check` lists values that moved more than 10% without writing). `tools/solver.py` proves every brief.

## Data notes
- No number is typed by hand. A figure the sources do not give is left out ("not listed") and is never promised.
- Price words and family shapes are the game's own; the price word is labelled on screen as made up and no brief uses it.
- Some strength figures are for single fibres (cotton, wool, bamboo); the About page says so.
- The About page's "Check the Wikipedia figures now" button found all 45 Wikipedia figures on 2026-12-24.
  Engineering ToolBox does not allow cross-site reads, so those are shown with their read date.
- "First check" for the achievements means the first check since a brief was opened, so a miss never locks one out.

## Not done
- Hub registration, `sw.js` precache, root dev log, TODO tick (not this build's job).
- No difficulty setting (optional in the standard kit) and no share-card meta (the generator script does that).
