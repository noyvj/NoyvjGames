# Circuit Playground build status (handoff file)

Updated after every milestone. Read `planning/circuit-playground-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 Engine: `parts.py`, `board.py` (compact text), `solver.py` (exact nodal analysis, diode search, capacitor Step), `readings.py`; reference and Kirchhoff tests.

- M2 Bench UI (sandbox playable): `render.py`, `symbols.py`, `view.py`, `state.py`, `watch.py`, `game.py`, `app*.js`, save contract, browser tests.

- M3 Jobs and Discoveries: `jobs_1..3.py` (30 jobs with reference and near-miss boards), `checks.py`, `topology.py`, `discoveries.py` (20), `hints.py`, `goals.py`, `wall.py`, `app-4-jobs.js`.

- M4 Parts and polish (first complete game): `drawer.py` cards, warning marks on the board, push button held by finger or keyboard, dial and Step tests.

- M5 Standard kit: opening screen, tutorial, `settings.js`, `info.py` + `sources.json` (four sources read 2026-12-24), `changelog.json`, keyboard help, optional sounds (shared/sfx.js, off by default).

- M6 Achievements: 14 in `achievements.py` / `achievements.json`, panel and toast, reachability test through the page's actions.

- M7 Desktop boot and wrap-up: `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, `register.json`, docs.

## Next
- Nothing in this folder. Hub registration (QI-39-R) is a separate step.

## Open problems / notes
- Components are deliberately simple (ideal wires, lamp = fixed resistance, fixed LED drops); the About page says so.
- The stored capacitor charge is kept to a microvolt.
- Ideas not built: dragging a part to move it (the Move button does it).
