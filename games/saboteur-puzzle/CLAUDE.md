# Saboteur Puzzle

Seed: `planning/saboteur-puzzle-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (E3), owner-approved: "a solo logic puzzle where you work out who among the crew is sabotaging the ship from their statements." Checked against `PLAYER-PROFILE.md`: Among Us is the best gaming memory, logic and deduction puzzles, Phasmophobia-style learn-more-get-easier, clever over fast, quiet dry humour, no all-good hero, no timers, nothing lost, a hint ladder, easy to 100%. Personal project, no BCM tag, working title. One-line pitch: six crew, one lie that matters; read their statements, mark who could be telling the truth, and name the saboteur.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Engine | Statement forms, role rules, constraint solver, chapter 1 (8 cases) with uniqueness proofs | Done |
| 2 | Case UI | Deck plan, statement sheet, notebook grid, naming and result card, save contract. Playable slice | Done |
| 3 | Chapters 2-4, crew files, hints | 24 more cases, crew files, Pallas log, contradiction check, hint ladder, three-goals strip | Done |
| 4 | Chapter 5 and Endless | 8 more cases (40 in all), seeded generator with solver gate, seed codes. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, settings, About, What's New, keyboard help, confirm dialogs, light theme, accessibility pass | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag saboteur-puzzle-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/saboteur-puzzle/register.json`, then `scripts/register_game.py saboteur-puzzle`).

## Design notes (as built)
- **Rules** are printed per case by `rules.py`; `solver.py` is the only judge. Roles: Engineer (named, truthful), Joker (unnamed, every statement untrue),
  Fainter (named, one unknown room may be wrong), Pair (named; if one is a saboteur the other covers). None of Engineer or Fainter is ever a saboteur.
- **The contradiction check judges only what the player has marked** (`Case.marks_fit`): unmarked statements are not assumed, so accusing someone can
  never be used to fish for the answer (a test pins this).
- **Cases are frozen** in `cases_1..5.py` by `tools/make_cases.py` (deterministic); edit the specs there and re-run, then fix `casetext.py` for any case
  whose failure or saboteur changed. The tests re-prove every case (one answer, no one-statement shortcut, no idle statement, brute force on small ones).
- **Seals** (difficulty changes only help and this bar): Normal Clean = first name; Easy = within two names; Hard = first name and no conflict hint.
- **Endless codes** are `SABOTEURPUZZ-XXXXX` (the shared seed prefix is capped at 12 letters); `gen.py` also accepts `SABOTEURPUZZLE-...` or the bare
  five characters. 6 crew with a Joker is limited to one shift (the two-shift shape was slow to generate).
