# resident/

A small AI character, **Ohm** (the Optimizer: a careful, literal, slightly apologetic repair robot), who plays
Signal on a local copy of the game engine, remembers what happened, has moods and writes a plain-text diary.
This folder is steps RES-1 to RES-3 of `planning/resident-plan.md`: everything here runs on the owner's Mac with the
**fake model** (templates), costs nothing and needs no network. Real model providers, the owner page and the
schedule come in later steps.

Python 3.9+, standard library only (no `pip install`). Nothing in here is imported by the site; nothing here edits
`games/`, `shared/`, `app/` or any hub file.

## Commands (run from the repo root)

    /usr/bin/python3 resident/wake.py --fake                      # one wake: pick a mode, play one game, write a diary entry
    /usr/bin/python3 resident/wake.py --fake --mode daily_hard --date 2026-12-23 --seed 7 --state-dir /tmp/ohm
    /usr/bin/python3 -m resident.runner --mode daily_easy --date 2026-12-23 --seed 1   # just print a whole game, saves nothing
    /usr/bin/python3 -m pytest -q resident/tests -p no:cacheprovider                   # the tests
    /usr/bin/python3 -m flake8 --extend-ignore=E501 resident

`wake.py` options: `--fake` (required for now), `--mode daily_easy|daily_hard|practice` (otherwise the moods and the
style fit choose), `--date YYYY-MM-DD` (the puzzle day; default today, UTC), `--seed N` (default derived from the day
and the wake number, so a wake is reproducible), `--state-dir DIR` (default `resident/data/`), `--quiet`.
Exit codes: 0 done, 2 bad arguments, 3 the 2-wakes-a-day cap is reached.

## Where things are saved

`--state-dir` (default `resident/data/`, ignored by git through `resident/.gitignore`) holds three local files:

| File | What | Notes |
|------|------|-------|
| `state.json` | moods, biases, memories, history | versioned (`schema`), written atomically; a corrupt file is copied to `state.json.corrupt` and the defaults are used, never a crash |
| `diary.md` | one entry per wake, newest at the bottom | plain markdown |
| `usage.jsonl` | one JSON line per wake: calls, moves, seconds, mode, seed | also what the wakes-per-day cap reads |

## The caps (enforced in code, tested)

| Cap | Limit | What counts |
|-----|-------|-------------|
| Moves per game | 40 | every pick the player submits, legal or not; at the cap the puzzle is ended as lost and the diary says so |
| Model calls per wake | 80 | every player pick plus the diary writer (1 call is reserved for the diary); real or fake |
| Wakes per day | 2 | counted from `usage.jsonl` by the real UTC day the wake happens; a refused wake changes nothing |

The caps are counts, not money: the fake model is free and the later local model is free too. There is deliberately no
command-line switch to raise them.

## How it fits together

- `games/signal_adapter.py`: starts a Signal puzzle on a throw-away engine (`daily_easy`, `daily_hard` for a fixed UTC
  date, or `practice` from a code), shows a text view of **only what a player can see**, lists legal moves as short ids
  (`ping:E5`, `mark:C4`, `unmark:C4`, `clear`, `commit`, `giveup`), applies a pick through the real engine and checks
  the engine did it, rejects illegal picks, and reports the outcome and the measurable signals of the session.
  `games/engine.py` loads `games/signal/game.py` the way that game's own tests do.
- `players.py`: the seeded fake player. `runner.py`: plays a game under the caps and prints a transcript.
- `styles.py`: playstyles as data (six weights) and the character Ohm. `state.py`: the state file, three moods
  (boredom, curiosity, attachment; each 0..1), lasting biases (a favourite, one grudge, a few irrational dislikes, moving
  by at most 0.05 a session), the memory store, and the mood and bias rules (documented in the module).
- `affordances.py`: the authored table of how much each Signal mode rewards each style. `fit.py`: the style fit, its
  effect on moods, and mode choice (mood plus fit, seeded tie-break).
- `diary.py`: Ohm's templated diary voice. `usage.py`: the usage log. `caps.py`: the numbers above.

Memory pruning: at most 200 memories; when full the oldest unpinned one goes first (pinned ones go last).

## Rules the code keeps

- Nothing is posted: the game is a local copy of the engine, so no backend, leaderboard, rating or community pool is
  touched (a test checks that no network module is imported, in a real wake).
- The player never sees the hidden answer before the puzzle ends (a test pins the exact set of view keys).
- The diary never mentions the owner being away or streaks, and moods have no input for time away (tested).
- No secrets are read or printed: this folder has no keys and no tokens.
