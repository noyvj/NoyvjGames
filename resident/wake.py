"""The manual "wake up now" command: one wake of the resident.

    /usr/bin/python3 resident/wake.py --fake
    /usr/bin/python3 resident/wake.py --provider ollama --ollama-host http://<laptop>:11434 --model llama3.2
    /usr/bin/python3 resident/wake.py --fake --mode daily_hard --date 2026-12-23 --seed 7 --state-dir /tmp/ohm

One wake: load the state, pick a mode from the moods and the style fit (or take --mode), play ONE game with the chosen
model (model.py: fake, ollama or claude) under the caps, fold the session into the state (moods, biases, history, one memory), save it, append one
diary entry and one usage record. Everything is a local file in --state-dir (default resident/data/, git-ignored):
state.json, diary.md, dreams.json, wishes.json, requests.json, signal-save.json, usage.jsonl. The game is a local copy
of the engine. The only things that ever leave the machine: the private notes (--sync) and, if the owner made
.resident-account, its own save slot (account.py).

Caps (resident/caps.py), all enforced here:
  40 moves per game (every pick counts, legal or not)
  80 model calls per wake (every pick, dream and diary; a few calls are reserved for what comes after the game)
  2 wakes per day (counted from usage.jsonl by the real UTC day the wake happens)

Exit codes: 0 done, 2 bad arguments (or a provider or mode that is not available), 3 the daily wake cap is reached,
4 the model did not answer during the game (nothing is changed; the failed calls are logged and no wake is used up).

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

from resident import account as accounts, asks, books, diary, dreams, fit, memory, prompts, state as st, wishes  # noqa: E402
from resident.caps import Caps  # noqa: E402
from resident.games.signal_adapter import MODES, SignalGame  # noqa: E402
from resident.model import PROVIDERS, Calls, ModelError, Request, load_settings, make_model  # noqa: E402
from resident.players import FakePlayer, ModelPlayer  # noqa: E402
from resident.runner import play_game  # noqa: E402
from resident.styles import style_weights  # noqa: E402
from resident.usage import UsageLog  # noqa: E402

DEFAULT_STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
STATE_FILE = "state.json"
DAILY_MODES = ("daily_easy", "daily_hard")
DIARY_CALLS = 1  # model calls reserved for writing the diary entry
DIARY_LIMIT = 1500  # characters of model prose kept in one entry
WISH_CALLS = 1
ASK_CALLS = 1
RESERVE = DIARY_CALLS + dreams.ATTEMPTS + WISH_CALLS + ASK_CALLS  # calls the game may not use: diary, dream, wish, request
GAME = "signal"
SAVE_FILE = "signal-save.json"   # its own copy of the game save, with or without an account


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


def _write_entry(calls, state, ctx, seed):
    """The diary entry: templated by the fake model, otherwise the model's prose if it is usable, else the template."""
    facts = {"fake": lambda: diary.build_entry(ctx, seed=seed)}
    request = Request("diary", "", "", facts)
    if calls.model.name != "fake":
        request.system, request.prompt = prompts.diary_request(state, diary.facts_lines(ctx))
    text = calls.ask(request)
    if calls.model.name == "fake" and text is not None:
        return text
    body = prompts.tidy(text or "", DIARY_LIMIT)
    if prompts.voice_ok(body):
        return diary.model_entry(ctx, body)
    return diary.build_entry(ctx, seed=seed)


def _open_save(account):
    """(account or None, its save or None, problem). If the save cannot be read the account is not used at all, so a
    bad read can never be followed by a write over a good save."""
    if account is None:
        return None, None, None
    try:
        account.login()
        return account, account.load(GAME), None
    except accounts.AccountError as exc:
        return None, None, str(exc)


def run_wake(state_dir, fake=True, mode=None, date=None, seed=None, caps=None, clock=None, timer=None, settings=None,
             account=None):
    """One wake. Returns a dict (mode, date, seed, signals, fit, calls, moves, seconds, diary_entry, transcript, paths).
    ``fake`` forces the fake model; otherwise ``settings`` (model.load_settings) names the provider. ``account``
    (account.AccountSaves) keeps its game save on the site too; without it the save is only the local file.
    Raises WakeRefused if a cap, an argument or a silent model stops it before anything is written."""
    caps = caps or Caps()
    clock = clock or _utcnow
    timer = timer or time.monotonic
    if not fake and not settings:
        raise WakeRefused("Say which model to use: fake=True, or settings with a provider.", 2)
    settings = dict(settings or {}, provider="fake") if fake else dict(settings)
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
    wish_list = wishes.load(state_dir)
    noticed = wishes.notice(wish_list, wishes.owner_answers(state_dir, "wishes"))
    request_list = asks.load(state_dir)
    waiting = set(r["id"] for r in request_list if r.get("status") == "open")
    answered = asks.notice(request_list, wishes.owner_answers(state_dir, "requests"))
    if mode is None and noticed["mode"]:
        mode = noticed["mode"]
    scores = {}
    if mode is None:
        played_today = set(state["history"]["days_played"].get(puzzle_date, []))
        mode, scores = fit.pick_mode(state, weights, GAME, list(MODES), seed=seed,
                                     exclude=[m for m in DAILY_MODES if m in played_today])
    reason = _pick_reason(state, scores, mode, chosen_by_user)
    if noticed["mode"] == mode:
        reason = "It is what I wished for."

    try:
        model = make_model(settings, seed=seed, player_factory=FakePlayer)
    except ModelError as exc:
        raise WakeRefused("Cannot use that model: %s." % exc, 2)
    calls = Calls(model, caps.max_calls, timer)

    account, remote_save, account_problem = _open_save(account)
    saves = [books.read_json(state_dir, SAVE_FILE), remote_save]
    game = SignalGame(mode, date=puzzle_date, seed=seed, saves=saves)
    if game.is_finished():   # the save says this daily is already played
        mode, reason = "practice", "I had already played that one, so I took a new one."
        game = SignalGame(mode, date=puzzle_date, seed=seed, saves=saves)
    game.wary_rows = tuple(st.wary_rows(state["biases"]))   # what past results have made it wary of
    try:
        transcript, info = play_game(game, ModelPlayer(calls, state), max_moves=caps.max_moves,
                                     budget=calls.reserved(RESERVE))
    except ModelError as exc:
        log.append({"kind": "failed", "at": now.isoformat(), "day": day, "provider": model.name, "reason": str(exc),
                    "calls": len(calls.log), "call_log": calls.log})
        raise WakeRefused("The model did not answer (%s). Nothing was changed." % exc, 4)
    signals = game.signals()

    before = st.session_facts(signals, state)
    result = fit.session_fit(weights, GAME, signals, new_mode=before["new_mode"])
    facts = st.apply_session(state, signals, puzzle_date, now=now.isoformat())
    state["moods"] = fit.apply_fit(state["moods"], result)
    fit.record_fit(state, mode, result["fit"])
    label_by_key = dict((d["key"], d["label"]) for d in state["biases"]["dislikes"])
    grudge_key = None
    if state["biases"]["grudge"]:
        grudge_key = state["biases"]["grudge"]["key"]
        label_by_key[grudge_key] = state["biases"]["grudge"]["label"]
    kept = [st.add_memory(state, text, GAME, [mode, result["verdict"]] + facts["triggers"], now=now.isoformat())
            for text in memory.moments(signals, label_by_key, facts["triggers"])]
    asks.remember(state, request_list, waiting, now.isoformat())
    news = ["I usually lose when I try %s. Now I am wary of %s." % (x, x) for x in facts["learned"]]
    news += ["I am not wary of %s any more." % x for x in facts["unlearned"]]
    news += noticed["news"] + answered
    if noticed["mode"] == mode:
        news.append(wishes.reaction(noticed["built"], signals, result["verdict"]))
    dream, dreams_rejected = dreams.dream(calls, state, state_dir, seed, day, wake_of_day, keep=DIARY_CALLS + WISH_CALLS + ASK_CALLS)
    if dream:
        news.append("I had a dream. It is in the dream journal.")
    wish = None
    if not noticed["closed"]:   # a wish that was just answered gets a wake to itself
        wish = wishes.make(calls, state, wish_list, seed, day, wake_of_day, now.isoformat(), keep=DIARY_CALLS + ASK_CALLS)
    if wish:
        news.append("I made a wish. It is on the wish list.")
    asked = asks.make(calls, state, request_list, result["verdict"], seed, day, wake_of_day, now.isoformat(), keep=DIARY_CALLS)
    if asked:
        news.append("I asked for something. It is on the request list.")

    ctx = {
        "day": day, "wake_of_day": wake_of_day, "max_wakes": caps.max_wakes_per_day, "mode": mode,
        "pick_reason": reason, "signals": signals, "fit": result,
        "triggers": [(label_by_key[k], "grudge" if grudge_key == k else "dislike") for k in facts["triggers"] if k in label_by_key],
        "moods": state["moods"], "history": state["history"], "memory_text": kept[0]["text"], "news": news,
        "mistakes_today": st.mistakes_in(signals), "moves": info["moves"],
    }
    entry = _write_entry(calls, state, ctx, seed)

    diary_path = diary.append_entry(state_dir, entry)
    diary.append_record(state_dir, day, wake_of_day, entry, state["moods"], mode=mode)
    st.save_state(state_path, state)
    save_data = game.save_data()
    books.write_json(state_dir, SAVE_FILE, save_data)
    if account is not None:
        if remote_save and game.saves_refused:
            account_problem = "the save on the site could not be read by the game, so it was left as it is"
        else:
            try:
                account.store(GAME, save_data)
            except accounts.AccountError as exc:
                account_problem = str(exc)
    if wish_list:
        wishes.save(state_dir, wish_list)
    if request_list:
        asks.save(state_dir, request_list)
    seconds = round(max(0.0, timer() - started), 3)
    record = {"kind": "wake", "at": now.isoformat(), "day": day, "date": puzzle_date, "mode": mode, "seed": seed,
              "wake_of_day": wake_of_day, "calls": len(calls.log), "moves": info["moves"], "seconds": seconds,
              "provider": model.name, "model": model.detail, "call_log": calls.log, "won": signals["won"],
              "capped": info["capped"]}
    if dreams_rejected:
        record["dreams_rejected"] = dreams_rejected
    if account is not None or account_problem:
        record["account_save"] = "failed" if account_problem else "saved"
    if calls.errors:
        record["model_errors"] = calls.errors[:5]
    log.append(record)
    return {
        "mode": mode, "date": puzzle_date, "seed": seed, "signals": signals, "fit": result, "calls": len(calls.log),
        "moves": info["moves"], "seconds": seconds, "capped": info["capped"], "diary_entry": entry,
        "transcript": transcript.render(), "state": state, "notes": notes, "wake_of_day": wake_of_day,
        "paths": {"state": state_path, "diary": diary_path, "usage": log.path}, "provider": model.name,
        "model_errors": list(calls.errors), "account_problem": account_problem, "memories": kept, "dream": dream, "wish": wish, "wishes": wish_list, "request": asked, "requests": request_list, "news": news,
    }


def pull_before_wake(state_dir, url=None):
    """For --sync: fetch the owner's answers first; the wake goes on with what it has if that fails. Returns the line to
    show afterwards, or None."""
    try:
        from resident import sync
        admin, owner = sync.load_tokens(state_dir)
        result = sync.pull_for_wake(state_dir, base_url=url, admin_token=admin, owner_token=owner)
        return None if result.ok else result.line
    except Exception as exc:  # a sync problem must never crash a wake
        return "could not fetch the owner's answers: %s" % exc.__class__.__name__


def sync_after_wake(state_dir, url=None, pull_problem=None):
    """Publish the wake to the owner notes store (only ever called for --sync). One line out, never an exception, never an exit code."""
    try:
        from resident import sync  # imported here so a wake without --sync never loads a network library
        admin, owner = sync.load_tokens(state_dir)
        result = sync.sync_resident(state_dir, base_url=url, admin_token=admin, owner_token=owner)
        (sys.stdout if result.ok else sys.stderr).write(result.line + "\n")
        if pull_problem and result.ok:   # a failed publish already says why, in its own line
            sys.stderr.write(pull_problem + "\n")
    except Exception as exc:  # a sync problem must never crash a wake
        sys.stderr.write("sync failed: %s\n" % exc.__class__.__name__)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Wake Ohm once: play one Signal game, update its state, write one diary entry.")
    parser.add_argument("--fake", action="store_true", help="use the fake model (free templates, no network)")
    parser.add_argument("--provider", default=None, choices=PROVIDERS + ("settings",),
                        help="which model to use; 'settings' takes it from <state-dir>/settings.json or RESIDENT_PROVIDER")
    parser.add_argument("--ollama-host", default=None, help="Ollama server, e.g. http://192.168.1.20:11434")
    parser.add_argument("--model", default=None, help="model name for ollama or claude")
    parser.add_argument("--mode", default=None, choices=MODES, help="force a mode instead of letting the moods pick")
    parser.add_argument("--date", default=None, help="UTC puzzle date YYYY-MM-DD (default: today)")
    parser.add_argument("--seed", type=int, default=None, help="seed for the fake player and tie-breaks (default: derived from the day and wake number)")
    parser.add_argument("--state-dir", default=DEFAULT_STATE_DIR, help="where state.json, diary.md and usage.jsonl live")
    parser.add_argument("--sync", action="store_true", help="after the wake, publish state, diary and usage to the owner notes store (off by default; needs tokens, see resident/README.md)")
    parser.add_argument("--sync-url", default=None, help="the notes server (default: NOYVJ_API_BASE or the live backend)")
    parser.add_argument("--account-file", default=None, help="its own sign-in (default .resident-account in the repo; nothing happens without it)")
    parser.add_argument("--quiet", action="store_true", help="print only the summary line, not the transcript and entry")
    args = parser.parse_args(argv)
    if not args.fake and not args.provider:
        sys.stderr.write("Say which model to use: --fake, or --provider ollama|claude|settings.\n")
        return 2
    settings = load_settings(args.state_dir, overrides={
        "provider": None if args.provider == "settings" else args.provider, "ollama_host": args.ollama_host})
    if args.model:
        settings["claude_model" if settings["provider"] == "claude" else "ollama_model"] = args.model
    problem = pull_before_wake(args.state_dir, args.sync_url) if args.sync else None
    sign_in, why_not = accounts.read_account(accounts.account_path(args.account_file))
    if why_not:
        sys.stderr.write("account not used: %s.\n" % why_not)
    account = None
    if sign_in:
        from resident import sync   # imported here so a wake without an account or --sync loads no network library
        account = accounts.AccountSaves(sign_in, sync.base_url_from(args.sync_url))
    try:
        res = run_wake(args.state_dir, fake=args.fake, mode=args.mode, date=args.date, seed=args.seed, settings=settings,
                       account=account)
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
    if res["account_problem"]:
        sys.stderr.write("account save failed: %s. The save is kept on this machine.\n" % res["account_problem"])
    if args.sync:
        sync_after_wake(args.state_dir, args.sync_url, problem)
    return 0


if __name__ == "__main__":
    sys.exit(main())
