# Saboteur Puzzle build status (handoff file)

Updated after every milestone. Read `planning/saboteur-puzzle-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 engine: statement forms, roles, solver, generator, chapter 1 proofs.
- M2 case desk page: sheet, deck plan, notebook marks, scratch grid, naming, result card, save contract.
- M3 chapters 2-4, crew files, Pallas log, contradiction check, hint ladder, three goals.
- M4 chapter 5 (40 cases) and Endless with seed codes (2,000 seeds tested).
- M5 standard kit (opening screen, tutorial, first-time card, settings, About, What's New, keyboard help, confirm dialogs, light theme, Easy/Normal/Hard).
- M6 14 achievements with a reachability test.
- M7 Desktop boot (`pc.html`, built with `scripts/generate-pc-pages.py`'s `build()`), register.json, changelog, sources.

## Run the tests
`/usr/bin/python3 -m pytest -q games/saboteur-puzzle/tests` (test_gen.py takes a few minutes).

## Open / not done
- Not registered on the hub (no share card, JSON-LD, sitemap or service-worker entry): `register.json` is ready for `scripts/register_game.py saboteur-puzzle`.
- Not played by a person yet: difficulty curve and wording are unproven with a real player.
