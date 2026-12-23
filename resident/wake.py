"""The manual "wake up now" command: one wake of the resident, with the fake model.

    /usr/bin/python3 resident/wake.py --fake
    /usr/bin/python3 resident/wake.py --fake --mode daily_hard --date 2026-12-23 --seed 7 --state-dir /tmp/ohm

One wake: load the state, pick a mode from the moods and the style fit (or take --mode), play ONE game with the fake
player under the caps, fold the session into the state (moods, biases, history, one memory), save it, append one
templated diary entry and one usage record. Everything is a local file in --state-dir (default resident/data/, git-ignored):
state.json, diary.md, usage.jsonl. Nothing is posted anywhere: the game is a local copy of the engine.

Caps (resident/caps.py), all enforced here:
  40 moves per game (every pick counts, legal or not)
  80 model calls per wake (every player pick and the diary writer; 1 call is reserved for the diary)
  2 wakes per day (counted from usage.jsonl by the real UTC day the wake happens)

Exit codes: 0 done, 2 bad arguments (or a mode that is not available), 3 the daily wake cap is reached.

--sync (off by default; run_wake() never syncs, so tests and plain wakes do no network I/O) publishes the state, diary and
usage to the owner notes store after a successful wake, see resident/sync.py. A failed sync prints one line and does not
change the exit code.
"""

import argparse
import datetime
import os
import shutil
import sys
import time
import zlib

if __package__ in (None, ""):  # run as a script: make `import resident` work
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from resident import diary, fit, state as st  # noqa: E402
from resident.caps import CallBudget, Caps  # noqa: E402
from resident.games.signal_adapter import MODES, SignalGame  # noqa: E402
from resident.players import FakePlayer  # noqa: E402
from resident.runner import play_game  # noqa: E402
from resident.styles import style_weights  # noqa: E402
from resident.usage import UsageLog  # noqa: E402

DEFAULT_STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
STATE_FILE = "state.json"
DAILY_MODES = ("daily_easy", "daily_hard")
DIARY_CALLS = 1  # model calls reserved for writing the diary entry
GAME = "signal"


class WakeRefused(Exception):
    """The wake did not start (a cap or a bad argument); ``code`` is the exit code."""

    def __init__(self, message, code):
        Exception.__init__(self, message)
        self.code = code


def _utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def _derive_seed(day, wake_of_day):
    return zlib.crc32(("%s:%d" % (day, wake_of_day)).encode("utf-8")) & 0x7FFFFFFF


def _pick_reason(state, scores, mode, chosen_by_user):
    if chosen_by_user:
        return "It was the one asked for."
    moods = state["moods"]
    hist = state["history"]
    if hist["last_mode"] == mode:
        return "It was the best score, even though I played it last time."
    if hist["last_mode"] and moods["boredom"] >= 0.5:
        return "I was bored of the last one. I wanted a change."
    if mode in hist["mode_fit"] and hist["mode_fit"][mode] >= fit.FLOW_FIT:
        return "It suited me before."
    if moods["curiosity"] >= 0.6 and mode not in hist["recent_modes"]:
        return "I was curious about it."
    return "It had the most room for careful play."


def _memory_text(signals, label_by_key, triggers):
    """One templated specific moment from the session."""
    mode = signals["mode"]
    log = signals["ping_log"]
    if signals["par_beaten"]:
        return "Beat par on %s: %d pings against par %d." % (mode, signals["pings_used"], signals["par"])
    if triggers and log:
        key = triggers[0]
        return "Met %s while playing %s. Still do not like it." % (label_by_key.get(key, key), mode)
    if signals["finished"] and not signals["won"]:
        return "Lost %s after %d pings. %d percent of the markers were right." % (
            mode, signals["pings_used"], int(round(signals["fraction_solved"] * 100)))
    if log:
        return "Opened %s with %s, which read %d, and finished in %d pings." % (mode, log[0][0], log[0][1], signals["pings_used"])
    return "Played %s and used %d pings." % (mode, signals["pings_used"])


def run_wake(state_dir, fake=True, mode=None, date=None, seed=None, caps=None, clock=None, timer=None, quiet=True, out=None):
    """One wake. Returns a dict (mode, date, seed, signals, fit, calls, moves, seconds, diary_entry, transcript, paths).
    Raises WakeRefused if a cap or an argument stops it before anything is written."""
    caps = caps or Caps()
    clock = clock or _utcnow
    timer = timer or time.monotonic
    if not fake:
        raise WakeRefused("Only --fake exists so far: the real model providers come in a later step.", 2)
    if mode is not None and mode not in MODES:
        raise WakeRefused("Unknown mode %r. Use one of: %s." % (mode, ", ".join(MODES)), 2)
    now = clock()
    day = now.date().isoformat()
    puzzle_date = date or day
    try:
        datetime.date.fromisoformat(puzzle_date)
    except ValueError:
        raise WakeRefused("--date must be YYYY-MM-DD, got %r." % (puzzle_date,), 2)

    log = UsageLog(state_dir)
    done_today = log.wakes_on(day)
    if done_today >= caps.max_wakes_per_day:
        log.append({"kind": "refused", "at": now.isoformat(), "day": day,
                    "reason": "wake cap (%d per day)" % caps.max_wakes_per_day})
        raise WakeRefused("Already woke %d time%s today (the cap is %d a day). Nothing was changed." % (
            done_today, "" if done_today == 1 else "s", caps.max_wakes_per_day), 3)
    wake_of_day = done_today + 1
    seed = _derive_seed(day, wake_of_day) if seed is None else int(seed)

    started = timer()
    state_path = os.path.join(state_dir, STATE_FILE)
    state, notes = st.load_state(state_path)
    if notes and os.path.exists(state_path):
        shutil.copyfile(state_path, state_path + ".corrupt")  # keep what was unreadable before it is replaced
    weights = style_weights(state["style"])

    chosen_by_user = mode is not None
    scores = {}
    if mode is None:
        played_today = set(state["history"]["days_played"].get(puzzle_date, []))
        mode, scores = fit.pick_mode(state, weights, GAME, list(MODES), seed=seed,
                                     exclude=[m for m in DAILY_MODES if m in played_today])
    reason = _pick_reason(state, scores, mode, chosen_by_user)

    game = SignalGame(mode, date=puzzle_date, seed=seed)
    budget = CallBudget(max(0, caps.max_calls - DIARY_CALLS))
    transcript, info = play_game(game, FakePlayer(seed=seed), max_moves=caps.max_moves, budget=budget)
    signals = game.signals()

    facts = st.session_facts(signals, state)
    result = fit.session_fit(weights, GAME, signals, new_mode=facts["new_mode"])
    st.apply_session(state, signals, puzzle_date, now=now.isoformat())
    state["moods"] = fit.apply_fit(state["moods"], result)
    fit.record_fit(state, mode, result["fit"])
    label_by_key = dict((d["key"], d["label"]) for d in state["biases"]["dislikes"])
    grudge_key = None
    if state["biases"]["grudge"]:
        grudge_key = state["biases"]["grudge"]["key"]
        label_by_key[grudge_key] = state["biases"]["grudge"]["label"]
    memory = st.add_memory(state, _memory_text(signals, label_by_key, facts["triggers"]), GAME,
                           [mode, result["verdict"]] + facts["triggers"], now=now.isoformat())

    diary_budget_ok = budget.max_calls + DIARY_CALLS <= caps.max_calls
    calls = budget.used + (DIARY_CALLS if diary_budget_ok else 0)
    entry = diary.build_entry({
        "day": day, "wake_of_day": wake_of_day, "max_wakes": caps.max_wakes_per_day, "mode": mode,
        "pick_reason": reason, "signals": signals, "fit": result,
        "triggers": [(label_by_key[k], "grudge" if grudge_key == k else "dislike") for k in facts["triggers"] if k in label_by_key],
        "moods": state["moods"], "history": state["history"], "memory_text": memory["text"],
        "mistakes_today": st.mistakes_in(signals), "moves": info["moves"],
    }, seed=seed)

    diary_path = diary.append_entry(state_dir, entry)
    diary.append_record(state_dir, day, wake_of_day, entry, state["moods"], mode=mode)
    st.save_state(state_path, state)
    seconds = round(max(0.0, timer() - started), 3)
    log.append({"kind": "wake", "at": now.isoformat(), "day": day, "date": puzzle_date, "mode": mode, "seed": seed,
                "wake_of_day": wake_of_day, "calls": calls, "moves": info["moves"], "seconds": seconds,
                "provider": "fake", "won": signals["won"], "capped": info["capped"]})
    return {
        "mode": mode, "date": puzzle_date, "seed": seed, "signals": signals, "fit": result, "calls": calls,
        "moves": info["moves"], "seconds": seconds, "capped": info["capped"], "diary_entry": entry,
        "transcript": transcript.render(), "state": state, "notes": notes, "wake_of_day": wake_of_day,
        "paths": {"state": state_path, "diary": diary_path, "usage": log.path},
    }


def sync_after_wake(state_dir, url=None):
    """Publish the wake to the owner notes store (only ever called for --sync). One line out, never an exception, never an exit code."""
    try:
        from resident import sync  # imported here so a wake without --sync never loads a network library
        admin, owner = sync.load_tokens(state_dir)
        result = sync.sync_resident(state_dir, base_url=url, admin_token=admin, owner_token=owner)
        (sys.stdout if result.ok else sys.stderr).write(result.line + "\n")
    except Exception as exc:  # a sync problem must never crash a wake
        sys.stderr.write("sync failed: %s\n" % exc.__class__.__name__)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Wake Ohm once: play one Signal game, update its state, write one diary entry.")
    parser.add_argument("--fake", action="store_true", help="use the fake model (the only provider so far)")
    parser.add_argument("--mode", default=None, choices=MODES, help="force a mode instead of letting the moods pick")
    parser.add_argument("--date", default=None, help="UTC puzzle date YYYY-MM-DD (default: today)")
    parser.add_argument("--seed", type=int, default=None, help="seed for the fake player and tie-breaks (default: derived from the day and wake number)")
    parser.add_argument("--state-dir", default=DEFAULT_STATE_DIR, help="where state.json, diary.md and usage.jsonl live")
    parser.add_argument("--sync", action="store_true", help="after the wake, publish state, diary and usage to the owner notes store (off by default; needs tokens, see resident/README.md)")
    parser.add_argument("--sync-url", default=None, help="the notes server (default: NOYVJ_API_BASE or the live backend)")
    parser.add_argument("--quiet", action="store_true", help="print only the summary line, not the transcript and entry")
    args = parser.parse_args(argv)
    if not args.fake:
        sys.stderr.write("Only --fake exists so far. Run again with --fake.\n")
        return 2
    try:
        res = run_wake(args.state_dir, fake=True, mode=args.mode, date=args.date, seed=args.seed)
    except WakeRefused as exc:
        sys.stderr.write(str(exc) + "\n")
        return exc.code
    if not args.quiet:
        sys.stdout.write(res["transcript"])
        sys.stdout.write("\n--- diary entry ---\n")
        sys.stdout.write(res["diary_entry"])
    sys.stdout.write("\nwake %d: %s on %s, %s, %d calls, %d moves, %.3f s. state: %s\n" % (
        res["wake_of_day"], res["mode"], res["date"], "won" if res["signals"]["won"] else "lost", res["calls"], res["moves"],
        res["seconds"], res["paths"]["state"]))
    if args.sync:
        sync_after_wake(args.state_dir, args.sync_url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
