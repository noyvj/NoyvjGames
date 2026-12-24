# Shared Station build status (handoff file)

All seven milestones are built. Read `planning/shared-station-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 to M4: engine, station UI, 60 rooms with suggestions, visitor mode (cards, sample crews, waves, guest shelf).
- M5 standard kit, M6 the 14 achievements, M7 Desktop boot.

## Not done (registration step)
- `scripts/register_game.py shared-station` (hub card, manifest, service worker, share card and page metadata, `site-settings.js` GAME_KEYS).

## Open problems / notes
- Twelve older games (Aftermath, Canopy, Le Champ de Mots, Continuum, Drift, Grid, Herd, Loop, SOL, Thaw, Tide, Trade Empire) keep no local save, so
  their rooms need a sign-in or a Save pressed in that game. The page says so.
- Signed-in account reading is tested against a faked backend only, not the live one.
