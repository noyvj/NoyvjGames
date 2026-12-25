# Undersleep build status (handoff file)

Read `planning/undersleep-plan.md` (the Decisions section wins), `CLAUDE.md` here, then this file.

## Done
Milestones 1-11 and the polish of 12: ring day planner, rhythm and body clock, 40+ events, shop and home, standard kit, 19 achievements,
sandbox and two challenges, six characters, story mode (4 threads, 3 endings each), Make it you, the optional check-in (hidden until turned on, on-device only), Desktop boot, `register.json`.

## Not done
- Check-in cloud sync: not planned.
- Hub registration: `scripts/register_game.py undersleep` (share card, JSON-LD, hub card, manifests, service worker).
- Not yet played by a person: economy (about three weeks of days buys everything), star bars and wording are unproven.

## Run the tests
`/usr/bin/python3 -m pytest -q games/undersleep/tests` (browser tests need the Pyodide CDN).
