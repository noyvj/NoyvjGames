"""GD-10 Harbor Trials: ten hand-made starts (`tide_trialdata.py`) shown through the shared level select, each with a par
and a gold score, and the Trials board inside `#tide-boards`.

A trial is a fresh settlement with a fixed start and rules (`SettlementState.trial` holds the run's trial: id, seasons,
par, gold, cap, done, score). The score is booked by the engine when the last season resolves. Stars: one for finishing
(always given), two for reaching par, three for gold. The best result per trial is kept in this browser (localStorage
`tide-trials-v1`); the settlement being played is in the save (`trial`). Trials stay out of the Almanac, the personal best
and the library (`keeps_records_out`). Nothing here is random and nothing is lost."""

import json

from pyodide.ffi import create_proxy

import tide_runstate as runstate
from tide_bridge import _clamped_int, _read_local_storage_item, _write_local_storage_item
from tide_chrome import announce
from tide_trialdata import TRIALS

TRIALS_KEY = "tide-trials-v1"
TRIAL_SCORE_MAX = 9999
_trials_ui = {"pending": "", "message": "", "instance": None, "sig": None, "proxies": []}


def trial_def(trial_id):
    return next((t for t in TRIALS if t["id"] == trial_id), None)


def stars_for(trial, score):
    """1 for finishing, 2 at par, 3 at gold."""
    return 1 + (score >= trial["par"]) + (score >= trial["gold"])


def star_text(stars):
    return "\u2605" * stars + "\u2606" * (3 - stars)


def load_results():
    """{trial id: {"score", "stars"}} from this browser; unknown ids, bad numbers and a star count that does not match the
    score are dropped (the stars are always recomputed from the score and the trial's own par and gold)."""
    raw = _read_local_storage_item(TRIALS_KEY)
    try:
        data = json.loads(raw) if raw else {}
    except (ValueError, TypeError):
        return {}
    best = data.get("best") if isinstance(data, dict) else None
    out = {}
    for trial_id, entry in (best.items() if isinstance(best, dict) else []):
        trial = trial_def(trial_id)
        score = entry.get("score") if isinstance(entry, dict) else None
        if trial is None or isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= TRIAL_SCORE_MAX:
            continue
        out[trial_id] = {"score": score, "stars": stars_for(trial, score)}
    return out


def record_result(trial_id, score):
    """Keeps the best score for a trial. True when the stored result changed."""
    trial = trial_def(trial_id)
    if trial is None or isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= TRIAL_SCORE_MAX:
        return False
    results = load_results()
    if trial_id in results and results[trial_id]["score"] >= score:
        return False
    results[trial_id] = {"score": score, "stars": stars_for(trial, score)}
    _write_local_storage_item(TRIALS_KEY, json.dumps({"best": {k: {"score": v["score"]} for k, v in results.items()}}))
    return True


def stars_total():
    return sum(entry["stars"] for entry in load_results().values())


def apply_trial(state, trial):
    """Turns a fresh settlement into the trial's start (before any season is played)."""
    state.sea_scenario = trial["scenario"]
    state.set_coastline(trial["coast"])
    state.funds = float(trial["funds"])
    state.max_funds_ever = state.funds
    state.acidity = float(trial["acidity"])
    state.max_acidity_ever = state.acidity
    if trial["storms"]:
        state.set_storm_mode(True)
    if trial["hard_lag"]:
        state.set_hard_lag_mode(True)
    if trial["boss"]:
        state.acid_boss_mode = True
    state.trial = trial_dict(trial)
    return state


def trial_dict(trial, done=False, score=0):
    return {"id": trial["id"], "seasons": trial["seasons"], "par": trial["par"], "gold": trial["gold"], "cap": trial["cap"],
            "done": bool(done), "score": int(score)}


def clean_trial(item):
    """Save-field validator: a trial run saved earlier, rebuilt from the trial's own definition, or None."""
    if not isinstance(item, dict):
        return None
    trial = trial_def(item.get("id"))
    if trial is None:
        return None
    done = item.get("done") is True
    return trial_dict(trial, done, _clamped_int(item.get("score"), 0, TRIAL_SCORE_MAX) if done else 0)


def book_result():
    """Called from render(): when the run on screen is a finished trial, keeps its score if it is the best so far.
    Returns True when a result was stored."""
    trial = runstate.state.trial
    if not trial or not trial.get("done"):
        return False
    changed = record_result(trial["id"], trial["score"])
    if changed:
        definition = trial_def(trial["id"])
        stars = stars_for(definition, trial["score"])
        message = f"{definition['title']}: {trial['score']} points, {star_text(stars)}."
        runstate.state._log_ticker("Harbor Trial result kept: " + message)
        announce("Harbor Trial finished. " + message)
    return changed


# ---- the shared level select ---------------------------------------------------------------------------------------
def levels_list():
    """The trials as level-select data: each needs the one before it finished (finishing is always possible), every fifth
    is a mode or a mechanic."""
    out = []
    for index, trial in enumerate(TRIALS):
        level = {"id": trial["id"], "title": trial["title"], "kind": trial["kind"], "better": "higher", "unit": "points",
                 "blurb": f"{trial['blurb']} {trial['seasons']} seasons. Par {trial['par']}, gold {trial['gold']}."}
        if index:
            level["requires"] = [TRIALS[index - 1]["id"]]
            level["unlock_text"] = f"Finish {TRIALS[index - 1]['title']} first"
        out.append(level)
    return out


def levels_state():
    results = load_results()
    return {"done": [t["id"] for t in TRIALS if t["id"] in results],
            "best": {tid: {"value": r["score"], "text": f"{star_text(r['stars'])} {r['score']} points"} for tid, r in results.items()}}


def _js_window():
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
    except ImportError:
        return None
    return window


def _to_js(value):
    try:
        from js import Object  # noqa: PLC0415
        from pyodide.ffi import to_js  # noqa: PLC0415
    except ImportError:
        return None
    return to_js(value, dict_converter=Object.fromEntries)


def _level_instance():
    """The shared level-select screen (shared/level-select.js `create`), made once; None when the script is not on the page."""
    if _trials_ui["instance"] is not None:
        return _trials_ui["instance"]
    window = _js_window()
    levels = getattr(window, "NoyvjLevels", None) if window is not None else None
    if levels is None or not hasattr(levels, "create"):
        return None
    handler = _trials_ui.get("start_handler")
    if handler is None:
        return None
    start = create_proxy(handler)
    _trials_ui["proxies"].append(start)
    options = _to_js({"game": "tide", "title": "Harbor Trials", "levels": levels_list(), "state": levels_state()})
    if options is None:
        return None
    options.onStart = start
    _trials_ui["instance"] = levels.create(options)
    return _trials_ui["instance"]


def sync_levels():
    """Pushes the stored results into the level-select screen when they changed."""
    signature = json.dumps(levels_state(), sort_keys=True)
    instance = _level_instance()
    if instance is None or _trials_ui["sig"] == signature:
        return
    _trials_ui["sig"] = signature
    payload = _to_js(levels_state())
    if payload is not None:
        instance.setState(payload)


def open_levels():
    instance = _level_instance()
    if instance is None:
        _trials_ui["message"] = "The trial map is not available on this page."
        return False
    sync_levels()
    instance.open()
    return True


def run_in_progress():
    """True once the run on screen has had any season or purchase (so replacing it needs a yes)."""
    state = runstate.state
    return state.season > 1 or any(state.capacity.values())


def set_pending(trial_id):
    """Remembers the trial the player asked to start while a run is in progress; the board asks, the player answers."""
    _trials_ui["pending"] = trial_id if trial_def(trial_id) is not None else ""
    _trials_ui["message"] = ""
    return bool(_trials_ui["pending"])


def pending_trial():
    return _trials_ui["pending"]


def set_start_handler(handler):
    """game.py gives the level select the function to call when Play is pressed (it lives in tide_handlers, later in the list)."""
    _trials_ui["start_handler"] = handler


def press_play(trial_id):
    """FY-D6: the same as pressing Play on the trial map, for an earlier module. False before game.py has given the handler."""
    handler = _trials_ui.get("start_handler")
    return bool(handler and handler(trial_id))


# ---- the board -------------------------------------------------------------------------------------------------------
def trial_status_text():
    state = runstate.state
    trial = state.trial
    if not trial:
        return "No trial is running. Open the trial map and press Play on one; the run on screen is replaced, so save it first if you want to keep it."
    definition = trial_def(trial["id"])
    if trial.get("done"):
        stars = stars_for(definition, trial["score"])
        return (f"Finished {definition['title']}: {trial['score']} points, {star_text(stars)} "
                f"({stars} of 3 stars). You can keep playing; this result stays as it was.")
    left = state.trial_seasons_left()
    text = (f"{definition['title']}: {left} season{'s' if left != 1 else ''} left. Score if it ended now: {state.trial_score()}. "
            f"Par {trial['par']} (two stars), gold {trial['gold']} (three stars).")
    if trial["cap"]:
        used = sum(state.buys_now)
        text += f" Investments this season: {min(used, trial['cap'])} of {trial['cap']}."
    return text


def trials_board_html():
    results = load_results()
    total = sum(entry["stars"] for entry in results.values())
    parts = [f'<p class="comparison-message">Stars kept in this browser: {total} of {3 * len(TRIALS)}. '
             f'Score = population + 15 per protected site + fishing yield (up to 40) + half the damage avoided. '
             f'One star for finishing, two at par, three at gold.</p>',
             f'<p class="comparison-message" id="trial-status" role="status">{trial_status_text()}</p>',
             '<button id="trials-open-button" class="secondary" type="button" data-action="trials-open">Open the trial map</button>']
    pending = trial_def(_trials_ui["pending"]) if _trials_ui["pending"] else None
    if pending is not None:
        parts.append(f'<p class="comparison-message" role="status">Start {pending["title"]}? This replaces the run on screen: '
                     f'use Save first if you want to keep it.</p>'
                     f'<button id="trial-confirm-button" class="secondary" type="button" data-action="trial-confirm" '
                     f'data-arg="{pending["id"]}">Start {pending["title"]}</button> '
                     f'<button id="trial-cancel-button" class="secondary" type="button" data-action="trial-cancel">Keep my run</button>')
    if _trials_ui["message"]:
        parts.append(f'<p class="comparison-message" role="status">{_trials_ui["message"]}</p>')
    rows = "".join(
        f'<li>{t["title"]}{" (" + t["kind"] + ")" if t["kind"] != "level" else ""}: '
        f'{star_text(results[t["id"]]["stars"]) + " " + str(results[t["id"]]["score"]) + " points" if t["id"] in results else "not finished yet"}</li>'
        for t in TRIALS)
    parts.append(f'<ul class="trial-list">{rows}</ul>')
    return "".join(parts)
