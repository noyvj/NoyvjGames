# Airlock Sorter

Seed: `planning/airlock-sorter-plan.md` (TODO FY-54). Personal project, no BCM tag, working title.

## One-line pitch
Read a short rule card and send each parcel on a space-station dock to the Stores, the Lab or out of the Airlock, with a quick clock, a slower one or none.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM; `game.py` is the entry point
  (`handle(json) -> json`, plus `get_state()` / `load_state()` for the shared save widget). `app*.js` is glue only.
- No audio files (shared generated cues only, off by default).

## The one exception to "nothing timed"
This is the site's optional fast reaction game. The clock lives only in the page (`app-2-dock.js`), never in the engine. It must stay optional
(Practice has none), stop for hints, pauses, open panels, overlays and hidden tabs, restart only when the player says so, and never be needed for a
patch, a star or any achievement except "On the Clock" (which the Slower speed counts for). A miss costs nothing.

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Parcels, rule cards, 12 proved shifts, queue, speeds, scoring, save contract | Done |
| 2 | Dock UI | Doors, keys, clock with pause, gentle miss, shift board | Done |
| 3 | Patches and achievements | Patch wall, 14 achievements, goals strip | Done |
| 4 | Standard kit | Opening screen, tutorial, settings, About, What's New, keyboard help, light theme, accessibility | Done |
| 5 | Desktop boot and wrap-up | `pc.html`, docs, `register.json`, browser checks | Done |

## For the local AI (exact names)
- File map: `game.py` (entry); engine modules in `ENGINE_MODULES` (top of `app-1-core.js`, dependencies first): `parcels shifts ../../shared/seed belt
  achievements art info state view`; page scripts `app-1-core.js app-2-dock.js app-3-panels.js app.js`, `settings.js`, `pc-config.json` + `pc.js` + `pc.css`
  (`pc.html` is generated: never edit it).
- Actions of `handle()`: `open`, `reset`, `speed {level}`, `start {shift}`, `sort {bin, parcel}`, `timeout {parcel}`, `next`, `hint`, `leave`. A refused
  request is a normal view with `"ok": false`; an unknown action returns `{"error": ...}`.
- View keys: `ok message speed dock summary board speeds bins stats goals info achievements achievements_summary` (and `feedback`, `finished` after a send).
- `get_state()` keys (only non-default ones; a fresh game is `{}`): `schema patches tally streak best_streak missed_last attempts run achievements_earned`.
  The chosen speed is never saved (browser key `airlock-sorter-speed`).
- Shift ids `e1`-`e4`, `m1`-`m4`, `n1`-`n4`. A card is a tuple of `(condition, bin)`, read from the top; the last condition is `{}`. Condition keys:
  `kind`, `mark` (or `"any"`), `stamp`, `over`, `under`. Bins: `stores lab airlock`.
- After editing a card run the tests: every line must be reachable and must change some answer. A queue is seeded by shift id and attempt number.
- Browser keys: `airlock-sorter:state`, `airlock-sorter:state-backup`, `airlock-sorter:before-new`, `airlock-sorter-speed`, `airlock-sorter-fx-{slide,glow,shake,pop}`.
- Do not: read a clock in Python, add randomness outside `shared/seed.py`, let a clock restart by itself, or tell anything by colour alone.
