# Binary Bakery build status (handoff file)

Updated after every milestone. Read `planning/binary-bakery-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `bits.py`, `slips.py` (slip builders), `orders_1.py`, `orders_2.py`, `orders.py`, `solver.py` (tries every setting), `customers.py`; 14 slips proved.

- M2 Counter UI: `state.py`, `view.py`, `render.py`, `game.py`, `index.html`, `style.css`, `settings.js`, `app-1-core.js`, `app-2-counter.js`, `app.js`, favicon. Real-browser test serves slips and reloads.

- M3: `orders_3.py` to `orders_5.py`, `bakebook.py`, `render_bakes.py` (bakes and shop front), `hints.py`, `achievements.py` (rules; the panel comes in M6), `app-3-panels.js`.

- M4: `orders_6.py` (42 slips in all), `practice.py` (uses `shared/seed.py`), Practice Counter panel.

- M5: `info.py`, `app-4-kit.js`, `sources.json`, `changelog.json`; opening screen, tutorial, About with live Wikipedia reads, keyboard help, light theme.

- M6: `achievements.json` (14), panel, unlock message, reachability test.

- M7: `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, `register.json`, docs, changelog. Desktop boot checked in headless Chromium at 1280x800.

## Next
- Nothing in this folder. Hub registration (QI-37-R) is a separate step: `python3 scripts/register_game.py binary-bakery` (`register.json` is ready; `shared/seed.py` and `seed.js` are already precached).

## Open problems / notes
- Not checked with a real screen reader or a real phone.
- Questions for the owner: the two open ones in the plan were answered (helpers on by default, no negative numbers).
