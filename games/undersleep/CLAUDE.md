# Undersleep

Seed: `planning/undersleep-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Run one slightly overcommitted person's day (and, in story mode, the days of the people around them): slot work, food, friends and naps into a schedule while a gentle body clock keeps time, in a cozy home you make feel like yours.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Circadian sim core | Curve function, meters, day step, sleep debt; text-only harness playable in tests | Done |
| 2 | Schedule ring UI | 24-hour SVG ring, block placement (drag + keyboard), curve overlay, Run Day and debrief | Done |
| 3 | Rhythm + entrainment | Rhythm meter, phase shift, chronotypes, multiplier feedback and visible curve change | Done |
| 4 | Cozy events | ~40 events written in the cozy tone, soft margin-note voice, chained events, rough-day handling | Done |
| 5 | Progression + home scene | Currencies, unlocks, home objects placed in the room scene (environment storytelling), workplaces, seasons | Done |
| 6 | Standard kit | Save widget, `settings.js`, changelog, tutorial, mobile dock/HUD, info page, confirm dialogs, achievements v1 | Done |
| 7 | Single-character ship | Sandbox and challenge modes, copy lint (incl. the journal/tracker ban), colorblind audit, hub integration. **First complete, playable game** | Done |
| 8 | Roster | Schema 2 with per-character state and migration, character switching, 5 authored characters, per-character home scenes | Done |
| 9 | Story mode | Anchor preset choice (3 presets), roles, thread engine (invitation, ripple, shared object, both sides), 4 launch threads, hand-off rules, bond values, story achievements, story toggle wiring | Done |
| 10 | Make it you | Personal touches (name, portrait, home objects, favourites, pet, usual wake), preset customisation, "Personal Touch" achievements | Done |
| 11 | Check-in (optional, hidden by default) | Quick check-in, backfill, default tags only, export/delete, pause, not-medical footer, mirror mode and capped Rhythm import behind toggles, separability tests. No sync | Done (Rhythm extra is drawn only) |
| 12 | Polish + hub update | Thread balance, more threads, copy lint pass, colorblind and 375px audit, dev logs, tag | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag undersleep-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/undersleep/register.json`, then `scripts/register_game.py undersleep`).

## For the local AI (exact names; checked against the code)
- File map: `game.py` (entry point, merges each module's `ACTIONS`), `world.py` (state `S`, save/load; a module adds a key with
  `world.keep(key, default, loader)`), `runs.py` (one character's days), `day.py` (planning actions and Run the day; hook lists
  `fixed_sources`, `bonus_sources`, `before_run`, `after_run`, `char_sources`, `allowed_sources`), `sim.py` (one day), `curve.py`,
  `blocks.py`, `schedule.py`, `people.py` (cast, presets, starting days), `events.py` + `events_1.py` / `events_2.py`, `shop.py`,
  `modes.py`, `checkin.py` (see Check-in), `story.py` + `threads_1.py` / `threads_2.py`, `personal.py`, `achievements.py`, `hints.py`, `info.py`, `debrief.py`,
  `view.py` (the whole reply; modules append to `view.parts`), `render.py` (ring, strip and mini ring SVG), `art.py` (faces and room SVG).
  Desktop and phone extras: `cards.py` (hover card), `week.py` (weekly routine), `blockjobs.py` (duplicate, lock, split), `rooms.py`
  (moving things, notes), `compare.py` (everyone's days), `slots.py` (kept-game summaries), `receipts.py`, `undo.py`.
  Page: `index.html`, `app-1-core.js` (`window.UndersleepApp`, `send()`, `ENGINE_MODULES`), `app-2-plan.js` ... `app-6-you.js`, `app.js`,
  `settings.js`, `style.css`; Desktop: `pc-config.json`, `pc.css`, `pc.js`, `pc.html` (generated, rebuild with `build("undersleep", cfg)`
  from `scripts/generate-pc-pages.py`).
- Actions: `open`, `dismiss_intro`, `reset`; `add {kind,start?,length?}`, `move {i,start}`, `nudge {i,by}`, `resize {i,by}`,
  `remove {i}`, `clear_plan`, `template {id}`, `save_template`, `run`, `choose {i}`, `preset {id}`, `set_character {id}`;
  `buy {id}`, `place {id}`, `season {id}`, `workplace {id}`, `habit {id}`, `retire`; `set_mode {id}`, `restart`;
  `story_begin {anchor}`, `story_choose {i}`; `touch {field,value}`, `keepsake`; `hint`, `apply_hint`. A refusal is a normal view with
  `"ok": false`; an unknown action is `{"error": ...}`. Times are minutes, in steps of 15; `i` is an index into the editable plan.
- Also: `duplicate|lock|split {i}`, `week_paste {day,blocks}`, `week_remove {day,j}`, `week_off`, `move_item {id,col,row}`,
  `slot_cards {states}`, `undo`. A request's `want` list (`cards`, `week`, `room`, `compare`, `receipts`) asks for extra view parts.
- Page glue for those: `app-pc-*.js` run only when `window.NOYVJ_LAYOUT === "pc"` (styles in `pc.css`); `app-phone-*.js` act only when
  `A.isPhone()` (narrow Classic page; styles in `phone.css`, keyed on `html[data-phone="true"]`). `A.afterSend` hooks see each change.
  A new script needs a line in `index.html`, a rebuild of `pc.html` and a line in the service worker's list. Browser tests press Run the
  day with `run_day(page)` (two presses on a phone). Every gesture also has a button or key.
- A weekly routine (`run["week"]`, seven plans) exists only after Duplicate or a paste; then `run["plan"]` is today's and is filed
  and swapped as days finish. `run["locks"]` lists locked blocks; anything that moves or removes blocks must leave them alone.
- The reply carries `debrief` only when that request finished a day (it may belong to a different character than the next one).
- Add an event: a tuple in `events_2.py` (follow-ups need `when="chain"`). Add an achievement: `achievements.LIST` AND
  `achievements.json`. Add a thread beat: keep four beats per thread (`story.ORDER` assumes it).
- Rules: no clock, no randomness, nothing timed or lost; no medical words and never "journal" or "tracker" (`tests/test_copy.py`).
- Tests: `/usr/bin/python3 -m pytest -q games/undersleep/tests`. Browser tests copy `tests/test_example_browser.py`.

## Choices made while building (where the plan was open)
- A character can retire after 14 days (plan said 30), to keep every achievement easy to reach.
- Story mode leaves two days of your own between days spent as somebody else.
- "Data Owner" became "Keepsake". No achievement is tied to the check-in: an award would put its use into the save and the figures.

## Check-in (milestone 11): the privacy rule every change must keep
- Check-in data lives only in `localStorage["undersleep_checkin_v1"]` (entries and its four switches). It never goes into `S`,
  `get_state()`, a save, a share card, an achievement, a request or a console line. There is no sync.
- `checkin.py` (pure: `handle(store_text, request_text)`) is never imported by the engine and is not in `ENGINE_MODULES`;
  `app-checkin.js` loads it only once the player turns the check-in on. It only ever redraws, never calls `A.send` or `A.persist`.
- Mirror mode and the Rhythm extra are drawn on top (a ring mark, a portrait rim, a dashed stretch on the Rhythm meter) for "you"
  only. They change no number the engine uses, because anything derived would travel in the save. Pause rests both.
- No advice, streaks, reminders, charts or remarks about what was entered. `tests/test_checkin.py` and
  `tests/test_checkin_browser.py` hold the separability proofs.
