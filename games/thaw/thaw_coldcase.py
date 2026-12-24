"""GG-7: the daily Cold Case in play. thaw_coldrules has the day's scenario; this starts it, plays the reference plans that
set its medals and par, ends it after 14 rounds, keeps this device's best per day and draws its Run setup block and desk card.

The score is the average degrees saved across Regions A to C. So that different days can be compared, it is also given as a
percent of that day's reference plan (`score`), and that number is what the community comparison reads (the save's
write-only `cold_case` block). A Cold Case is unranked for every other comparison, never timed and nothing in it is random."""

import json
import math

from js import document

import thaw_runstate as runstate
from thaw_bridge import _escape, _num, _read_local_storage_item, _write_local_storage_item
from thaw_challenge import (
    MEDAL_MARK, _start_shift, apply_start, can_drop, drop_challenge, medal_for, new_challenge, set_daily_status,
    start_problem,
)
from thaw_coldrules import COLD_HISTORY, COLD_PREFIX, COLD_STORAGE_KEY, cold_case, utc_today
from thaw_events import add_note
from thaw_mechanics import unranked_reasons
from thaw_model import RegionState, average_saved, challenge_def, cold_active, deg, region, region_b, region_c
from thaw_rules import CHALLENGE_MEDALS
from thaw_sciencelog import _log_action

_SHARES = (0.25, 0.60, 0.95)  # bronze, silver, gold as shares of the day's par (the ladder's own bands)
_PLAN_ORDERS = ("preserve", "balanced", "output_first", "monitor")
_pars = {}
_records = {}  # date -> {"saved", "score", "medal"}
_loaded = []
_compare = {"score": None, "text": ""}  # the community line for the score now on the desk


# ---------------------------------------------------------------------------------------------------------------------
# The reference plans and the par they set
# ---------------------------------------------------------------------------------------------------------------------
def _buy(r, order):
    while r.invest(order[0]) or any(r.invest(category) for category in order[1:]):
        pass


def _plan_move(plan, r, rnd):
    protect = ("preserve", "monitor", "output")
    if plan == "preserve":
        _buy(r, protect if r.feedback_dampening_fraction() < 0.8 else ("output", "preserve"))
    elif plan == "balanced":
        _buy(r, ("output",) if rnd <= 3 else protect)
    elif plan == "output_first":
        _buy(r, ("output",) if rnd <= 6 else protect)
    else:
        _buy(r, ("monitor", "preserve", "output"))


def _play_plan(c, plan):
    regions = [RegionState() for _ in range(3)]
    for r, start in zip(regions, c["starts"]):
        r.temperature = r.counterfactual_temperature = start
        r.funds = max(0.0, r.funds + _start_shift(c))
    for rnd in range(1, c["rounds"] + 1):
        for r in regions:
            _plan_move(plan, r, rnd)
        for r in regions:
            r.advance_round()
    return average_saved(regions)


def par_for(c):
    """The most degrees any of four fixed reference plans saves on this case (cached: the plans are deterministic)."""
    if c["id"] not in _pars:
        saved_flags = (runstate.hold_the_line, runstate.long_game, runstate.difficulty, runstate.boon_monitor_discount, runstate.challenge)
        runstate.hold_the_line, runstate.long_game, runstate.boon_monitor_discount = False, False, 0
        runstate.difficulty = c["mods"].get("difficulty", "standard")
        runstate.challenge = new_challenge(c["id"])
        try:
            _pars[c["id"]] = round(max(_play_plan(c, plan) for plan in _PLAN_ORDERS), 3)
        finally:
            (runstate.hold_the_line, runstate.long_game, runstate.difficulty, runstate.boon_monitor_discount,
             runstate.challenge) = saved_flags
    return _pars[c["id"]]


def medals_of(c):
    par = par_for(c)
    return tuple(math.floor(par * share * 10) / 10 for share in _SHARES)


def score_of(c, saved):
    """Degrees saved as a percent of the day's par (100 matches the best reference plan; more is better still)."""
    par = par_for(c)
    return max(0, round(100 * saved / par)) if par > 0 else 0


def todays_case():
    return cold_case(COLD_PREFIX + utc_today())


# ---------------------------------------------------------------------------------------------------------------------
# This device's best per day
# ---------------------------------------------------------------------------------------------------------------------
def _clean_records(raw):
    out = {}
    if not isinstance(raw, dict):
        return out
    for date, e in raw.items():
        if (cold_case(COLD_PREFIX + str(date)) and isinstance(e, dict) and _num(e.get("saved"), -1000000, 1000000000)
                and _num(e.get("score"), 0, 1000000) and e.get("medal") in MEDAL_MARK):
            out[date] = {"saved": float(e["saved"]), "score": int(e["score"]), "medal": e["medal"]}
    return out


def cold_records():
    if not _loaded:
        _loaded.append(True)
        try:
            _records.update(_clean_records(json.loads(_read_local_storage_item(COLD_STORAGE_KEY) or "null")))
        except (ValueError, TypeError):
            pass
    return _records


def _remember(date, saved, score, medal):
    records = cold_records()
    old = records.get(date)
    if old is None or saved > old["saved"]:
        records[date] = {"saved": round(saved, 3), "score": score, "medal": medal}
    for stale in sorted(records)[:-COLD_HISTORY]:
        del records[stale]
    _write_local_storage_item(COLD_STORAGE_KEY, json.dumps(records))


def _mark_daily(date, saved, score):
    """Tells the shared daily-run list (shared/seed.js) that today's Thaw run is done, for the hub's Today strip."""
    if date != utc_today() or runstate.sandbox is not None:
        return
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
        daily = getattr(getattr(window, "NoyvjSeed", None), "daily", None)
        if daily is not None:
            daily.markCompleted("thaw", window.JSON.parse(json.dumps(
                {"score": score, "text": f"Cold Case: {saved:.1f} degrees saved"})))
    except Exception:  # noqa: BLE001 -- the list is a nicety; never break the game
        pass


# ---------------------------------------------------------------------------------------------------------------------
# Starting and finishing
# ---------------------------------------------------------------------------------------------------------------------
def start_cold_case():
    """Starts today's case on a fresh game. Returns True when it took."""
    if start_problem("A Cold Case"):
        return False
    c = todays_case()
    runstate.challenge = new_challenge(c["id"])
    apply_start(c)
    _log_action("A", f"{c['title']} was started: {c['rounds']} rounds, unranked.")
    return True


def check_cold_case_end():
    """Called once per Advance Round, after every region has advanced."""
    c = challenge_def()
    if not cold_active() or runstate.challenge["done"] or runstate.run_over:
        return False
    if max(0, region.round_number - 1) < c["rounds"]:
        return False
    saved = round(average_saved(), 3)
    score = score_of(c, saved)
    allowed = {"the daily Cold Case"} | ({"a custom difficulty"} if "difficulty" in c["mods"] else set())
    counted = not set(unranked_reasons()) - allowed  # an extra rule switched on during the run: no medal, no score
    c = dict(c, medals=medals_of(c))
    medal = medal_for(c, saved) if counted else "none"
    runstate.challenge["done"] = {"saved": saved, "medal": medal, "score": score, "counted": counted}
    runstate.run_result = {"survived": c["rounds"], "saved": saved, "reason": "limit"}
    runstate.run_over = True
    if counted:
        _remember(c["date"], saved, score, medal)
        _mark_daily(c["date"], saved, score)
    text = f"{c['title']} is over: {deg(saved)} saved on average, {MEDAL_MARK[medal]}."
    _log_action("A", text)
    add_note(text)
    return True


# ---------------------------------------------------------------------------------------------------------------------
# The community line
# ---------------------------------------------------------------------------------------------------------------------
_NO_COMPARE = "No community comparison yet. It appears once enough Cold Case scores have been saved, and needs a connection."


def set_cold_compare(score, percentile=None, count=None):
    """The page's answer for `score` (percentile is None when there is none to show)."""
    if _compare["score"] != score:
        return False
    if _num(percentile, 0, 100) and _num(count, 1, 100000000):
        _compare["text"] = (
            f"Your score beats {percentile:.0f}% of {int(count)} saved Cold Case scores "
            "(each day is measured against its own reference plan). Save your game to add yours."
        )
    else:
        _compare["text"] = _NO_COMPARE
    return True


def _compare_text(score):
    """The line for the desk card; asks the page once per score."""
    if _compare["score"] == score:
        return _compare["text"]
    _compare["score"], _compare["text"] = score, _NO_COMPARE
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
        ask = getattr(window, "thawColdCompare", None)
    except ImportError:
        ask = None
    if ask is not None:
        _compare["text"] = "Checking how other players did..."
        ask(score)  # answers later, through set_cold_compare
    return _compare["text"]


# ---------------------------------------------------------------------------------------------------------------------
# What is drawn
# ---------------------------------------------------------------------------------------------------------------------
def _starts_text(c):
    return ", ".join(f"Region {label} {deg(t, plus=True)}" for label, t in zip("ABC", c["starts"]))


def cold_status_text():
    """One sentence or three about the case being played (or just finished)."""
    c = challenge_def()
    if not cold_active():
        return ""
    done = runstate.challenge["done"]
    if done:
        score = done.get("score", score_of(c, done["saved"]))
        return (f"{c['title']} is over: {deg(done['saved'])} saved on average, {MEDAL_MARK[done['medal']]}, "
                f"score {score} ({score}% of the day's reference plan).")
    bronze, silver, gold = medals_of(c)
    played = max(0, region.round_number - 1)
    return (
        f"{c['title']}: round {min(played + 1, c['rounds'])} of {c['rounds']} ({max(0, c['rounds'] - played)} to play). "
        f"Twist: {c['blurb']} Medals at {bronze:g}, {silver:g} and {gold:g} degrees saved on average. Unranked."
    )


def cold_setup_html():
    button = ""
    if cold_active():
        if can_drop():
            button = '<button type="button" id="setup-cold-drop" class="secondary" data-action="cold:drop">Drop the Cold Case</button>'
        text = cold_status_text()
    else:
        c = todays_case()
        problem = start_problem("A Cold Case")
        button = (f'<button type="button" id="setup-cold-start" class="secondary" data-action="cold:start"'
                  f'{" disabled" if problem else ""}>Start today\'s Cold Case</button>')
        best = cold_records().get(c["date"])
        text = (
            f"One scenario a day, the same for everyone (the next one at 00:00 UTC). Today's twist, {c['twist']}: "
            f"{c['blurb']} Regions start at {_starts_text(c)}, for {c['rounds']} rounds. Unranked."
        )
        if best:
            text += f" Your best today: {best['saved']:.1f} saved, score {best['score']}, {MEDAL_MARK[best['medal']]}."
        if problem:
            text += f" {problem}"
    return (
        '<p class="meter-label">Daily Cold Case (optional)</p>'
        f'<div class="policy-stance-buttons">{button}</div>'
        f'<p class="comparison-message">{_escape(text)}</p>'
    )


def cold_desk_html():
    if not cold_active() or not runstate.challenge["done"]:
        return ""
    c = challenge_def()
    done = runstate.challenge["done"]
    if done.get("counted", True):
        line = _compare_text(done.get("score", score_of(c, done["saved"])))
        nxt = next((i for i, floor in enumerate(medals_of(c)) if done["saved"] < floor), None)
        line2 = (f"{deg(medals_of(c)[nxt] - done['saved'])} more saved would earn {CHALLENGE_MEDALS[nxt]}."
                 if nxt is not None else "That is the top medal.")
    else:
        line, line2 = "An extra rule was switched on during the run, so it has no medal or score.", ""
    return (
        '<div class="desk-card"><p class="meter-label">Cold Case result</p>'
        f'<p class="comparison-message">{_escape(cold_status_text())} {_escape(line2)}</p>'
        f'<p class="comparison-message" id="cold-compare-display">{_escape(line)}</p>'
        '<p class="comparison-message">Start a new game from the opening screen to play it again; your best of the day is kept.</p></div>'
    )


def handle_cold_action(action):
    """`cold:start` and `cold:drop`. True when the game changed (a redraw is needed)."""
    if action == "cold:start":
        if start_cold_case():
            document.getElementById("sr-announcer").innerText = cold_status_text()
            return True
        return False
    if action == "cold:drop":
        return cold_active() and drop_challenge()
    return False


set_daily_status(cold_status_text)
