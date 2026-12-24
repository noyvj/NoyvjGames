# Memory Archivist

Seed: `planning/memory-archivist-plan.md`. Personal project, no BCM tag, working title. Built 2026-12-24.
You are the archivist at Tern Station (invented). Its caretaker AI, HALCY, has forty memories in scraps; you put each one back in the one order that fits.

## Stack
Pyodide Python, plain HTML/CSS/JS, no build step, no audio files. Engine modules are plain Python with no DOM; `game.py` is the entry point
(`handle(json) -> json`, `get_state()` / `load_state()` for the save widget); the JS is glue only. Nothing timed, lost, random or lucky.

## Milestones
| # | Milestone | Status |
|---|-----------|--------|
| 1 | Constraint engine and prover, bank 1 | Done |
| 2 | Core UI: strip, loose scraps, drag and keys, Check, Notes, save | Done |
| 3 | Banks 2-3, corrupted scraps and Clean, the Archive drawers | Done |
| 4 | Banks 4-5 (40 memories), timeline, suggestion ladder, three goals | Done |
| 5 | Standard kit | Done |
| 6 | 14 achievements | Done |
| 7 | Desktop boot and wrap-up | Done |

Hub registration is a separate step (`register.json`, then `scripts/register_game.py memory-archivist`).

## Design facts that must stay true
- Every memory has exactly one order that obeys its clues, and `rules.propagate` reaches it with no guessing. `tests/test_memories.py` proves both.
- Check gives only a number (owner decision 2026-10-12). HALCY's mistake (the frost night, day 291) is small and forgivable, never a disaster (same date).
- No death, harm or mental-health jokes in any scrap or text (linted). The crew "left"; nobody is lost.
- Difficulty (easy, normal, hard) changes only the help: which clashes are flagged and whether "Clean all" exists. It is never saved.
- A bank opens when 5 of 8 of the one before are restored (the plan asks for this).
- A clean run is a restore with no Check and without opening the Answer. "No hints" is a restore with no suggestion rung open.

## Files
| File | What is in it |
|------|---------------|
| `rules.py` | the tag language, constraints, `count_orders` (exhaustive) and `propagate` (no-guess solver), the fixed scatter and corruption |
| `memories_1.py` to `memories_5.py`, `memories.py` | the content: eight memories per bank, scraps written in their TRUE order |
| `game.py` | state, actions, save |
| `view.py` | state to JSON for the page |
| `hints.py` | clash sentences and the nudge, hint and answer |
| `achievements.py`, `goals.py`, `info.py` | achievements (manifest `achievements.json`), three goals, About page |
| `app-1-core.js`, `app-2-strip.js`, `app-3-panels.js`, `app-4-kit.js`, `app.js` | page glue (strip; stats and Archive; kit; boot) |
| `settings.js`, `style.css`, `pc.css`, `pc.js`, `pc-config.json` | display settings and the Desktop page (`pc.html` is generated, never edit it) |

## For the local AI
- Change a memory: edit its `scraps` in the bank file. Tags: `@dawn` (pre dawn morn noon aft dusk eve night late), `name=value` for a track declared in
  `tracks` as `"cold>hot"` (direction known) or `"off|on"` (once, direction not recorded), `#name[label]` to name a scrap, `>name` comes after it,
  `+name` comes immediately after it. Then run `/usr/bin/python3 games/memory-archivist/tools/orders.py <id>`: it must report nothing wrong. If it shows
  two orders, the two neighbouring scraps that swap need a link (a time, a track value, `>` or `+`).
- Scraps are stored by their shuffled number (`rules.Memory` scatters them). Editing the number of scraps in a memory makes saved strips of that
  memory be dropped, which is safe.
- A new engine module must be listed in `ENGINE_MODULES` in `app-1-core.js`, before anything that imports it.
- A new action: add it to `_dispatch` in `game.py` and to `register.json`'s `smoke_actions`, with a test.
- After changing `index.html`, rebuild `pc.html` with `scripts/generate-pc-pages.py`'s `build("memory-archivist", cfg)`.
- Tests: `/usr/bin/python3 -m pytest games/memory-archivist/tests`, then `/usr/bin/python3 local-ai/static_check.py memory-archivist`. A browser test
  to copy: `tests/test_example_browser.py`.
