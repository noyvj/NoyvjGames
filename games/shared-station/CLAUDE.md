# Shared Station

Seed: `planning/shared-station-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (E2), owner-approved: "friends' finished puzzles light up rooms in a shared space station you can visit." Checked against `PLAYER-PROFILE.md`: space stations over forests, collecting and completionist, a bigger picture that grows, optional friend ties, friends leaving gifts or short notes with no chat, no mandatory leaderboard, "hide my score" style privacy, nothing lost, no timers. Personal project, no BCM tag, working title. One-line pitch: a dark orbital station whose rooms light up as you finish things in the other games, with a visitor mode that lets a friend walk through yours from a link.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Deed table, reader, lit-set rules, validation against the repo, ring layout with tests | Done |
| 2 | Station UI | SVG station, camera moves between rooms, plaques, save contract. Playable slice | Done |
| 3 | All 60 rooms | Full deed table and plaques, Next lights, percentage bar, hint ladder, three-goals strip. First complete game | Done |
| 4 | Visitor mode | Station Card codec, sample crews, waves and guest shelf | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About with the privacy note, What's New, keyboard help, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag shared-station-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/shared-station/register.json`, then `scripts/register_game.py shared-station`).

## File map and decisions (read before changing anything)
- `deeds.json` is the whole content: 60 rooms, six rings of ten. **Never reorder or remove a row**: a room's position is its bit in every Station Card
  already sent. Deeds are only `achievement_id` and `achievements_count`, read from `achievements_earned`, so each is as reachable as the achievement
  behind it (the plan's `chapter_done` and `stat_at_least` types are covered by chapter achievements and were not built). Chronicle is left out because
  it is not on the hub.
- Engine: `deeds.py`, `reader.py`, `station.py`, `card.py`, `crews.py`, `hints.py`, `progress.py`, `achievements.py`, `render.py`, `info.py`, `game.py`.
- Page: `app-1-core.js` (reading saves), `app-2-station.js` (picture, camera, room card, hints), `app-3-kit.js` (card, visit, shelf, standard kit), `app.js`.
- Reading is read-only: `<slug>:state` in this browser, `GET /users/me/saves` when signed in, `GET /saves/{code}` for the twelve games in
  `account_games` (they keep no local save). No backend change. `tests/test_deeds.py` fails if a game starts or stops keeping a local save.
- The memory only grows: `load_state` merges, so an older save takes nothing away. "Clear the station's memory" is the one way to forget.
- After editing `index.html` or `pc-config.json`, rebuild only this game's `pc.html` (`build()` in `scripts/generate-pc-pages.py`).

## For the local AI (exact names; every one was checked against the code)
- File map: `game.py` (`handle(json)`, `get_state`, `load_state`), `station.py` (rooms and rings), `deeds.py` + `deeds.json` (which deed lights
  which room), `reader.py` (reads other games' saves, read-only), `progress.py`, `card.py` (Station Card link), `crews.py`, `hints.py`,
  `achievements.py`, `render.py` (SVG), `info.py`. Page: `index.html`, `app-1-core.js` (`ENGINE_MODULES`), `app-2-station.js`, `app-3-kit.js`,
  `app.js`, `settings.js`, `style.css`; Desktop: `pc-config.json`, `pc.css`, `pc.js`, `pc.html` (generated).
- New browser tests: copy `tests/test_example_browser.py` (`from browser_helpers import open_game`; `base` comes from `tests/conftest.py`).
- Do not: write to another game's save, dim a room that was lit, or add a clock, timer or luck.

