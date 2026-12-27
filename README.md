# NoyvjGames — Game Demo Hub

A personal portfolio site collecting small AI-assisted game demos, all running client-side in the browser via Python/Pyodide — no build step. Live, public, and updated regularly.

One demo, **SOL**, is also a dual BCM114/BCM206 university digital artefact — the site's public availability and update history serve as the evidence for that coursework requirement.

## What's here

- **SOL** — a solar-system incremental clicker. The reference integration for the shared save widget.
- **Eight climate games** (Canopy, Grid, Tide, Aftermath, Herd, Thaw, Loop, Drift) — each a small, self-contained demo built around a distinct real-world climate mechanic, made for BCM114 Part 1. Every game includes an optional in-game "The Real Story" panel citing the real sources behind its mechanic.
- **Le Champ de Mots** — a French-vocabulary spaced-repetition study tool, built as a personal project (not tied to any coursework).
- **Trade Empire** and **Continuum** — larger-scope personal stretch projects, both linked from the hub. Continuum is the flagship BCM114 Round 2 artefact (a civilization sim built in eras, with a Three.js scene).
- **Dozens of smaller games** — puzzles, management and story games, each a few minutes to a few hours long. The hub lists every one; the table in `CLAUDE.md` gives each game's status.

Every game keeps its own `CLAUDE.md` documenting its concept, milestones, and design decisions in `games/<slug>/`.

## Where the docs live

- `CLAUDE.md` (root) — project rules, file map, current game status; the source of truth for how work is done here.
- `planning/TODO.md` — the one living task list; `planning/LATER.md` parked ideas; `planning/FOR-YOU.md` things only the owner can do.
- `planning/*-DESIGN.md`, `SAVE-BUTTON-INTEGRATION.md`, `pwa-and-ads-setup.md` — reference specs for the accounts, achievements, save and PWA systems.
- `planning/archive/` — resolved or superseded planning docs kept as process evidence.
- `BCM114-DEV-LOG.md` / `BCM206-DEV-LOG.md` — dated session logs (game content vs. site infrastructure).

## Stack

- Python via Pyodide (WebAssembly, runs in-browser) for game logic, plain HTML/CSS for structure and style — no build step anywhere.
- A small FastAPI + Postgres (Neon) backend (`app/`) for the star-rating/feedback widgets, username+password accounts, and the save-code system.
- `shared/save-widget.js` — one script, dropped unchanged into every game, handling save/load and (if signed in) autoloading the account's most recent save for that game. See `planning/SAVE-BUTTON-INTEGRATION.md`.
- Static hosting, a PWA shell (installable, works offline once visited), and a labeled ad bar.

Playing a game itself needs no backend; saving progress, accounts, and reviews do.

## Running locally

Any static file server works — for example:

```bash
python3 -m http.server 8073
```

Then open `http://localhost:8073`.

## Tests

Each game has its own pytest suite (engine modules under plain CPython, `game.py` against a fake DOM, and Playwright browser tests). Run them one folder at a time, not from the repo root: every game's `tests/conftest.py` shares the same module path, so a root-level `pytest` run fails to collect across games.

```bash
cd games/<slug> && python3 -m pytest
cd app && python3 -m pytest          # the backend
```

To run many suites at once, or all of them:

```bash
python3 scripts/run-tests.py                  # every game, shared, scripts and app, several at a time
python3 scripts/run-tests.py canopy shared    # only these
python3 scripts/run-tests.py --no-browser     # skip the files that open a browser (much quicker)
```

Browser tests need Playwright with Chromium, and network access for Pyodide; without them they are skipped. The browser set-up the games share is `shared/tests/game_browser.py`.
