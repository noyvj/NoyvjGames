# resident/

A small AI character, **Ohm** (the Optimizer: a careful, literal, slightly apologetic repair robot), who plays
Signal on a local copy of the game engine, remembers what happened, has moods and writes a plain-text diary.
It runs on the owner's Mac with the **fake model** (templates), which costs nothing and needs no network. A local
Ollama model or the paid Claude API can be chosen instead (see Models). The plan is `planning/resident-plan.md`.

Python 3.9+, standard library only (no `pip install`). Nothing in here is imported by the site; nothing here edits
`games/`, `shared/`, `app/` or any hub file.

## Commands (run from the repo root)

    /usr/bin/python3 resident/wake.py --fake                      # one wake: pick a mode, play one game, write a diary entry
    /usr/bin/python3 resident/wake.py --fake --mode daily_hard --date 2026-12-23 --seed 7 --state-dir /tmp/ohm
    /usr/bin/python3 -m resident.runner --mode daily_easy --date 2026-12-23 --seed 1   # just print a whole game, saves nothing
    /usr/bin/python3 -m pytest -q resident/tests -p no:cacheprovider                   # the tests
    /usr/bin/python3 -m flake8 --extend-ignore=E501 resident

`wake.py` options: `--fake` or `--provider fake|ollama|claude|settings` (one is required), `--ollama-host`, `--model`, `--mode daily_easy|daily_hard|practice` (otherwise the moods and the
style fit choose), `--date YYYY-MM-DD` (the puzzle day; default today, UTC), `--seed N` (default derived from the day
and the wake number, so a wake is reproducible), `--state-dir DIR` (default `resident/data/`), `--quiet`.
Exit codes: 0 done, 2 bad arguments (or a provider that may not be used), 3 the 2-wakes-a-day cap is reached,
4 the model did not answer (nothing changed, no wake used up).

## Models

One interface (`model.py`), three providers. The model only suggests: moves are checked against the legal list, and
any prose must pass the voice guard (`prompts.voice_ok`: no guilt, no "you were away", no streaks) or the template is used.

| Provider | Cost | Turn it on |
|----------|------|------------|
| `fake` | free | `--fake` |
| `ollama` | free | `--provider ollama --ollama-host http://<laptop>:11434 --model <name>` |
| `claude` | **paid** | off by default: set `RESIDENT_CLAUDE_ENABLED=1` and `ANTHROPIC_API_KEY`, then `--provider claude` |

Lasting settings go in `<state-dir>/settings.json` (keys `provider`, `ollama_host`, `ollama_model`, `claude_model`,
`claude_enabled`, `timeout`); use it with `--provider settings`. `claude_model` defaults to `claude-opus-5-6`
(`claude-haiku-5-5` is far cheaper). The API key is only read from the environment. The calls are plain HTTP because this
folder installs nothing. No live model has been called yet: the tests use stub servers.

## Where things are saved

`--state-dir` (default `resident/data/`, ignored by git through `resident/.gitignore`) holds these local files:

| File | What | Notes |
|------|------|-------|
| `state.json` | moods, biases, memories, history | versioned (`schema`), written atomically; a corrupt file is copied to `state.json.corrupt` and the defaults are used, never a crash |
| `diary.md` | one entry per wake, newest at the bottom | plain markdown |
| `diary.jsonl` | the same diary entries as structured records (id, date, wake, text, mood numbers); what the sync reads | one JSON line per wake, written next to `diary.md` |
| `dreams.json` | the dream journal (the newest 200); every dream cites the memory ids it used | a model dream without two real citations is rejected, retried once, then dropped |
| `wishes.json` | every wish, one `active` at most | see Wishes below |
| `signal-save.json` | its own copy of the Signal save | see Its own account below |
| `requests.json` | every request and its answer | see Requests below |
| `owner.json` | the owner's button answers, fetched by `--sync` | never written by the resident itself |
| `usage.jsonl` | one JSON line per wake: provider, calls, each call's seconds, moves, mode, seed | also what the wakes-per-day cap reads |

## Game catalogue

`resident/catalog.json` holds every current and planned game (name, pitch, how it plays, built or not, door or not),
made from the root `CLAUDE.md` table, `planning/*-plan.md` and each game's page:
`python3 scripts/generate-resident-catalog.py` (a test fails when it is stale). The page shows it, and wishes pick
games from it.

## Wishes

Ohm keeps **one wish at a time**: a new Signal mode or a door into a game that has no adapter. The wish names what to
look for, so code can tell when it exists (`games/registry.py`). On `resident.html` press "I built it" or "Set it
aside"; the next wake with `--sync` reads the answer. When a wished Signal mode is really there the wake plays it and
reacts. "I built it" for something the code cannot find is said honestly, and it keeps looking. A dismissed wish is
never asked again. A wish only asks: nothing changes code or the site. (Playing a second *game*, not just a new Signal
mode, would also need wake and diary support for that game.)

## Requests

Ohm may ask for **access to a game**, for **something new**, or for **anything else**: at most three waiting, one per
wake, two wakes apart. Approve or dismiss them on `resident.html`; the next wake with `--sync` reads the answer, says
so in the diary and remembers it. Approved access to a game with no door means the adapter is yours to build. A request
never changes code.

## Its own account and saves

Ohm keeps its Signal save with the normal save system, so a daily it has finished stays finished. A copy is always in
`resident/data/signal-save.json`; with an account it is also in that account's slot 1.

To turn the account on (your steps, the code does none of them):

1. Create a separate account on the site with a name starting **`aitest`** (the server marks those as test data, so its
   saves stay out of community statistics). Any other name needs flagging in `admin.html` first.
2. In the repo folder make `.resident-account` (git-ignored):

       username=aitest-ohm
       password=<its password>

   For another name, add `test_account=yes` after you have flagged it.

The code only signs in, lists its own saves and writes its own slot 1 of a game it can play. It never creates an account,
writes no password or token anywhere, and never touches leaderboards, ratings or pools. It refuses the account named
`noyvj`. If signing in or reading fails it writes nothing to the site, says so in one line and plays anyway. Without the
file nothing changes and no network library is loaded.

## Sync to the owner page (RES-4)

    /usr/bin/python3 -m resident.wake --fake --sync         # wake, then publish
    /usr/bin/python3 -m resident.wake --fake --sync --sync-url http://127.0.0.1:8000   # another server (settings: NOYVJ_API_BASE)

`--sync` is OFF by default; with the fake model and no `.resident-account` a plain wake does no network I/O, and tests never
leave this machine. (Only `sync.py`, `model_http.py` and `account.py` import `urllib`; a test pins that.) With `--sync`
the wake first fetches your answers; after a successful wake it pulls, merges and pushes the
private notes in the owner notes store (`GET/PUT /owner/notes/<key>`, 1 MB each; this module keeps each under 600 KB):

| Note | Holds |
|------|-------|
| `resident-state` | moods, biases, memories, history, counters, `wish` (a null placeholder until RES-7) |
| `resident-diary` | newest diary entries (id, date, wake, text, mood snapshot); oldest dropped first when too big; each text cut at 4,000 chars |
| `resident-usage` | the newest 200 usage records |
| `resident-dreams` | the dream journal |
| `resident-wish` | the wishes |
| `resident-requests` | the requests |
| `resident-owner` | the answers, written only by `resident.html`; the resident reads it before a wake and never writes it |

Merge, so a second machine does not wipe the first: diary and usage are unions by id/record; state takes the scalars from
the side with the newer `updated`, unions the memories and never overwrites `wish`/`wishes` (the owner page's keys). The
local files are never changed by a sync. A failure (no token, offline, refused, too big) is ONE line on stderr and never
fails the wake. The page that shows the notes is `resident.html` (owner-gated, linked from the owner-only menu as "Resident (Ohm)").

**Tokens (never printed, logged or put in a URL; a plain-http address is refused unless it is localhost).** Reading or
writing a `resident-*` note works with the AI admin token (env `NOYVJ_ADMIN_TOKEN`, else the repo's `.ai-admin-token`);
the backend lets that token write no other note. The owner's session token (env `NOYVJ_OWNER_TOKEN`, or the file
`<state-dir>/owner-token`, git-ignored) also works and is not needed.

**What is private:** everything in `resident/data/`, the notes, the tokens and `.resident-account`. The repo holds code only.

## The caps (enforced in code, tested)

| Cap | Limit | What counts |
|-----|-------|-------------|
| Moves per game | 40 | every pick the player submits, legal or not; at the cap the puzzle is ended as lost and the diary says so |
| Model calls per wake | 80 | picks, dream, wish, request and diary (5 are kept back from the game); real or fake |
| Wakes per day | 2 | counted from `usage.jsonl` by the real UTC day the wake happens; a refused wake changes nothing |

The caps are counts, not money: the fake model is free and the later local model is free too. There is deliberately no
command-line switch to raise them.

## Schedule

`resident/schedule/` holds a launchd template, a Windows script and a how-to. Nothing is installed or loaded.

## How it fits together

- `games/signal_adapter.py`: starts a Signal puzzle on a throw-away engine (`daily_easy`, `daily_hard` for a fixed UTC
  date, or `practice` from a code), shows a text view of **only what a player can see**, lists legal moves as short ids
  (`ping:E5`, `mark:C4`, `unmark:C4`, `clear`, `commit`, `giveup`), applies a pick through the real engine and checks
  the engine did it, rejects illegal picks, and reports the outcome and the measurable signals of the session.
  `games/engine.py` loads `games/signal/game.py` the way that game's own tests do.
- `players.py`: the seeded fake player. `runner.py`: plays a game under the caps and prints a transcript.
- `styles.py`: playstyles as data (six weights) and the character Ohm. `state.py`: the state file, three moods
  (boredom, curiosity, attachment; each 0..1), lasting biases (a favourite, one grudge, and dislikes it has LEARNED: none are
  built in; it becomes wary of a row only after usually losing when it tries it, and lets go when results improve;
  moving by at most 0.05 a session), the memory store, and the mood and bias rules (documented in the module).
- `affordances.py`: the authored table of how much each Signal mode rewards each style. `fit.py`: the style fit, its
  effect on moods, and mode choice (mood plus fit, seeded tie-break).
- `memory.py`, `dreams.py`, `wishes.py`, `asks.py`, `catalog.py`, `account.py`: what their names say (each documented).
- `diary.py`: Ohm's diary voice. `usage.py`: the usage log. `caps.py`: the numbers above.

Memory pruning: at most 200 memories; when full the oldest unpinned one goes first (pinned ones go last).

## Rules the code keeps

- The game is a local copy of the engine. No leaderboard, rating or community pool is ever touched; the only things sent
  are the private notes (`--sync`) and its own save slot (only with `.resident-account`). A test checks that a plain wake
  imports no network module.
- The player never sees the hidden answer before the puzzle ends (a test pins the exact set of view keys).
- The diary never mentions the owner being away or streaks, and moods have no input for time away (tested).
- No secrets are stored or printed: this folder holds no keys or tokens; they are read from the environment or git-ignored files only, and kept out of every message.
