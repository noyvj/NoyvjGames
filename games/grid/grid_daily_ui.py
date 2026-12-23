"""GC-29 the daily grid on the page: the status line under the "Today's run" button and your own earlier scores, kept in
this browser (localStorage "grid-daily-v1", not in the save). The rules are grid_daily.py."""

import json
import re

from js import document

import grid_runstate as runstate
from grid_daily import daily_plan, daily_seed_for
from grid_rules import DAILY_BLOCK, DAILY_HISTORY_KEEP, DAILY_ROUNDS, SEED_GAME

HISTORY_KEY = "grid-daily-v1"
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _storage():
    try:
        import js  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
    except ImportError:
        return None
    return getattr(js, "localStorage", None)


def clean_history(raw):
    """{date: {"score", "grade", "mixed"}} with only well-formed entries, the newest DAILY_HISTORY_KEEP."""
    if not isinstance(raw, dict):
        return {}
    out = {}
    for date, entry in raw.items():
        if not (isinstance(date, str) and _DATE.match(date) and daily_seed_for(date) and isinstance(entry, dict)):
            continue
        score, grade = entry.get("score"), entry.get("grade")
        if type(score) is int and 0 <= score <= 100 and grade in ("A", "B", "C", "D", "F"):
            out[date] = {"score": score, "grade": grade, "mixed": entry.get("mixed") is True}
    return dict(sorted(out.items())[-DAILY_HISTORY_KEEP:])


def load_history():
    storage = _storage()
    if storage is None:
        return {}
    try:
        raw = storage.getItem(HISTORY_KEY)
        return clean_history(json.loads(raw)) if raw else {}
    except Exception:  # noqa: BLE001 -- private mode or corrupt text: no history
        return {}


def _better(new, old):
    """A score without extras always beats one with them; otherwise the higher score wins."""
    if old is None or old["mixed"] != new["mixed"]:
        return old is None or old["mixed"]
    return new["score"] > old["score"]


def _tell_shared_record(entry):
    """Count today's daily once in the record the hub's Today strip reads (fails soft)."""
    try:
        import js  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
        daily = getattr(getattr(js.window, "NoyvjSeed", None), "daily", None)
        if daily is None or not daily.isDaily(SEED_GAME, runstate.state.seed):
            return
        info = js.Object.new()
        info.text = f"Daily grid score {entry['score']} of 100, grade {entry['grade']}"
        daily.markCompleted(SEED_GAME, info)
    except Exception:  # noqa: BLE001 -- a courtesy record must never break play
        pass


def note_daily_result():
    """File a finished daily run in this browser's history when it beats what is there for its date."""
    state = runstate.state
    if runstate.sandbox_active or not state.daily_result or not state.daily_date:
        return
    entry = {**state.daily_result, "mixed": state.daily_mixed}
    history = load_history()
    if not _better(entry, history.get(state.daily_date)):
        return
    history[state.daily_date] = entry
    storage = _storage()
    if storage is not None:
        try:
            storage.setItem(HISTORY_KEY, json.dumps(clean_history(history)))
        except Exception:  # noqa: BLE001 -- a refused write must never break play
            pass
    _tell_shared_record(entry)


def plan_text(date):
    plan = daily_plan(date)
    paces = ", ".join(
        f"+{pace} (rounds {i * DAILY_BLOCK + 1} to {min((i + 1) * DAILY_BLOCK, DAILY_ROUNDS)})"
        for i, pace in enumerate(plan["growth"])
    )
    surges = "; ".join(f"round {r}: {title.lower()}, +{size}" for r, (size, title) in sorted(plan["surges"].items()))
    return f"Demand pace a round: {paces}. Surges: {surges}. The weather varies."


def status_text():
    state = runstate.state
    if runstate.sandbox_active or not state.daily_date:
        return ""
    if not state.daily_active():
        return "This run is no longer the daily grid."
    marked = " (marked as played with extras)" if state.daily_mixed else ""
    if state.daily_result:
        return (f"Daily grid {state.daily_date} done: score {state.daily_result['score']} of 100, grade "
                f"{state.daily_result['grade']}{marked}. You can keep playing; this score stays.")
    played = int(state.daily_rounds_scored)
    so_far = f" Score so far {state.daily_score()}{marked}." if played else ""
    extras = state.daily_extras()
    warning = f" In use: {', '.join(extras)}, so the score will be marked." if extras else ""
    return (f"Daily grid {state.daily_date}: {played} of {DAILY_ROUNDS} rounds played. {plan_text(state.daily_date)}"
            f"{so_far}{warning} The score is the share of demand you meet with clean power, out of 100.")


def history_text():
    history = load_history()
    if not history:
        return ""
    recent = sorted(history.items(), reverse=True)[:7]
    lines = "; ".join(f"{d}: {e['score']} ({e['grade']}{', with extras' if e['mixed'] else ''})" for d, e in recent)
    clean = [e["score"] for e in history.values() if not e["mixed"]]
    best = f" Your best: {max(clean)}." if clean else ""
    return f"Your daily grids: {lines}.{best}"


def render_daily():
    note_daily_result()
    for element_id, text in (("daily-grid-status", status_text()), ("daily-grid-history", history_text())):
        element = document.getElementById(element_id)
        element.innerText = text
        element.hidden = not text
