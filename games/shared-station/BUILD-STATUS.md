# Shared Station build status (handoff file)

Updated after every milestone. Read `planning/shared-station-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 Engine: `deeds.json` (60 rooms; table order is fixed because it is the card bit mask), `deeds.py`, `reader.py`, `station.py`, `render.py`.
- M2 Station UI: `index.html`, `style.css`, `app-1-core.js` (read-only save reading), `app-2-station.js`, save contract.
- M3 All 60 rooms: nearest lights, next lights, percentage bar, hint ladder.
- M4 Visitor mode: `card.py`, `crews.py`, waves, guest shelf.

## Next
- M5 Standard kit (opening screen, tutorial, settings, About, What's New, keyboard help, light theme are wired; browser checks and accessibility pass).

## Open problems / notes
- Deeds are read only from `achievements_earned`. Twelve older games keep no local save, so their rooms need a sign-in or a save code.
