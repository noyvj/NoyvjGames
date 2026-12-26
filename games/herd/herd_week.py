"""GF-6 Ranch of the Week: one 20-round challenge per UTC week (Monday to Sunday), the same for everybody.

The week picks a handicap (a fixed rotation) and three farm events at rounds 5, 10 and 15, all shown before the start.
It is played on a private farm: the real farm, the save, achievements, records and medals are never touched. The run is
stored in this browser as its list of actions and replayed (there is no luck, so a replay is exact). A finished run
files its score in this browser's weekly history and hands the week's best to week.js, which posts it to the opt-in
board (herd / ranch_week) when the player has joined it.
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import contextlib
import datetime
import html
import json
import zlib

from js import document
from pyodide.ffi import create_proxy

import herd_runstate as runstate
from herd_rules import DECOUPLING_MEASURES, HERD_GROWTH_COST, PLANT_PIVOT_COST, RULE_SPECS
from herd_util import _is_finite_number, _read_local_storage_item, _write_local_storage_item
from herd_model import FarmState

WEEK_STORAGE_KEY = "herd-week-v1"
WEEK_ROUNDS = 20
SHOCK_ROUNDS = (5, 10, 15)
MAX_ACTIONS = 600
COW_VALUE = HERD_GROWTH_COST  # the week counts the herd as stock, or buying nothing would win a 20-round run
HISTORY_KEPT = 26
STRIP_WEEKS = 8

# Rotation order decides which week gets which: add new entries at the end only.
HANDICAPS = (
    {"id": "capture_shortage", "label": "Capture shortage", "text": "Only 6 capture systems can be had.", "limits": {"capture": 6}},
    {"id": "double_swings", "label": "Double weather swings", "text": "Seasons swing your income twice as hard.",
     "rules": {"season_swing": 200.0}, "variation": True},
    {"id": "no_pivot", "label": "No plant-based pivot", "text": "The plant-based pivot is closed.", "blocked": ("pivot",)},
    {"id": "lean_start", "label": "Lean start", "text": "You start with 200 funds, not 300.", "rules": {"starting_funds": 200.0}},
    {"id": "steep_growth", "label": "Steep growth", "text": "Each cow costs much more than the last.", "rules": {"growth_slope": 4.0}},
    {"id": "tough_market", "label": "Tough market", "text": "Methane pressure bites twice as hard.",
     "rules": {"pressure_strength": 200.0}},
)

SHOCKS = {
    "drought": {"label": "Drought", "text": "feed bill, up to 60 funds lost"},
    "grant": {"label": "Rural grant", "text": "60 funds paid in"},
    "fever": {"label": "Herd fever", "text": "up to 2 cows lost"},
    "calves": {"label": "Spring calves", "text": "2 cows arrive"},
    "leak": {"label": "Lagoon leak", "text": "25 extra methane"},
}

LEVERS = (
    ("herd", "Grow herd"), ("feed", "Feed additives"), ("caps", "Herd caps"), ("capture", "Capture system"),
    ("pivot", "Plant-based pivot"),
)
ACTIONS = tuple(key for key, _label in LEVERS) + ("advance",)


def week_today():
    """The UTC date (the board's weeks are UTC weeks). Tests replace this function."""
    return datetime.datetime.now(datetime.timezone.utc).date()


def week_id(day):
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def week_spec(day):
    """Everything fixed about a week: a pure function of the date."""
    ident = week_id(day)
    handicap = HANDICAPS[(day.toordinal() - 1) // 7 % len(HANDICAPS)]  # ordinal 1 was a Monday
    pool = list(SHOCKS)
    shocks = {}
    for round_number in SHOCK_ROUNDS:
        pick = zlib.crc32(f"herd-week:{ident}:{round_number}".encode("ascii")) % len(pool)
        shocks[round_number] = pool.pop(pick)  # no event twice in one week
    monday = day - datetime.timedelta(days=day.weekday())
    return {"week": ident, "handicap": handicap, "shocks": shocks, "monday": monday}


@contextlib.contextmanager
def week_world(spec):
    """The private farm's own rules: standard ranch rules plus the week's handicap, no perks, no daily boon."""
    names = ("ranch_rules", "legacy_perks", "generation", "daily_boon", "sandbox_active")
    held = {name: getattr(runstate, name) for name in names}
    rules = {name: rule["default"] for name, rule in RULE_SPECS.items()}
    rules.update(spec["handicap"].get("rules", {}))
    runstate.ranch_rules, runstate.legacy_perks, runstate.generation = rules, {}, 1
    runstate.daily_boon, runstate.sandbox_active = None, False
    try:
        yield
    finally:
        for name, value in held.items():
            setattr(runstate, name, value)


def _blocked(spec, farm, key):
    """True when the week's handicap stops this purchase: a closed lever, or its limit reached."""
    handicap = spec["handicap"]
    limit = handicap.get("limits", {}).get(key)
    return key in handicap.get("blocked", ()) or (limit is not None and farm.decoupling_investment[key] >= limit)


def week_score(farm):
    """The farm's own score (funds minus the methane penalty) plus the herd at its base price."""
    return int(round(farm.score() + COW_VALUE * farm.herd_size))


def _apply_shock(farm, shock):
    if shock == "drought":
        farm.funds -= min(max(0.0, farm.funds), 60.0)
    elif shock == "grant":
        farm.funds += 60.0
    elif shock == "fever":
        farm.herd_size -= min(2, farm.herd_size)
    elif shock == "calves":
        farm.herd_size += 2
    elif shock == "leak":
        farm.methane += 25.0


def _apply(spec, farm, action):
    """One action on the week's farm (inside week_world). True when it did something."""
    if farm.round_number > WEEK_ROUNDS or action not in ACTIONS or _blocked(spec, farm, action):
        return False
    if action == "advance":
        shock = spec["shocks"].get(farm.round_number)
        if shock:
            _apply_shock(farm, shock)
        farm.advance_round()
        return True
    if action == "herd":
        return farm.grow_herd()
    if action == "pivot":
        return farm.invest_plant_pivot()
    return farm.invest_decoupling(action)


def replay(spec, actions):
    """(farm, the actions that really happened). Call inside week_world(spec)."""
    farm = FarmState()
    farm.variation_enabled = bool(spec["handicap"].get("variation"))
    done = [a for a in actions[:MAX_ACTIONS] if isinstance(a, str) and _apply(spec, farm, a)]
    return farm, done


def _cost(farm, key):
    if key == "herd":
        return farm.grow_herd_cost()
    if key == "pivot":
        return PLANT_PIVOT_COST
    return farm.decoupling_cost(key)


def load_week():
    """{"week", "actions", "history"} from this browser, with anything unreadable dropped."""
    out = {"week": "", "actions": [], "history": []}
    try:
        raw = json.loads(_read_local_storage_item(WEEK_STORAGE_KEY) or "{}")
    except (ValueError, TypeError):
        return out
    if not isinstance(raw, dict):
        return out
    if isinstance(raw.get("week"), str) and isinstance(raw.get("actions"), list):
        out["week"], out["actions"] = raw["week"], [a for a in raw["actions"] if a in ACTIONS][:MAX_ACTIONS]
    ids = {h["id"] for h in HANDICAPS}
    for entry in raw.get("history") if isinstance(raw.get("history"), list) else []:
        if (
            isinstance(entry, list) and len(entry) == 3 and isinstance(entry[0], str) and len(entry[0]) == 8
            and _is_finite_number(entry[1]) and entry[2] in ids
        ):
            out["history"].append([entry[0], int(entry[1]), entry[2]])
    out["history"] = sorted(out["history"])[-HISTORY_KEPT:]
    return out


def save_week(data):
    _write_local_storage_item(WEEK_STORAGE_KEY, json.dumps(data))


def _best(history, ident):
    return next((entry[1] for entry in history if entry[0] == ident), None)


def _report(spec, best):
    """Hands the week's best to week.js (opt-in board and offline queue); silent outside the page."""
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
    except ImportError:
        return
    send = getattr(window, "herdWeekReport", None)
    if send is None:
        return
    end = datetime.datetime.combine(
        spec["monday"] + datetime.timedelta(days=7), datetime.time(), tzinfo=datetime.timezone.utc
    )
    send(best, spec["handicap"]["label"], int(end.timestamp() * 1000))


def week_act(action):
    """A button press: "restart" or one of ACTIONS. Returns a sentence for the status line ('' when nothing changed)."""
    if runstate.sandbox_active:
        return "Leave the practice sandbox to play the Ranch of the Week."
    spec = week_spec(week_today())
    data = load_week()
    if data["week"] != spec["week"]:
        data["week"], data["actions"] = spec["week"], []
    if action == "restart":
        data["actions"] = []
        save_week(data)
        return "Run restarted from round 1."
    with week_world(spec):
        farm, actions = replay(spec, data["actions"])
        if len(actions) >= MAX_ACTIONS or not _apply(spec, farm, action):
            return ""
        data["actions"] = actions + [action]
        rounds_done = farm.round_number - 1
        score = week_score(farm)
    message = f"Round {rounds_done} done." if action == "advance" else "Bought."
    if action == "advance" and rounds_done in spec["shocks"]:
        shock = SHOCKS[spec["shocks"][rounds_done]]
        message = f"Round {rounds_done} done. {shock['label']}: {shock['text']}."
    if rounds_done >= WEEK_ROUNDS:
        previous = _best(data["history"], spec["week"])
        best = score if previous is None else max(previous, score)
        data["history"] = [e for e in data["history"] if e[0] != spec["week"]] + [[spec["week"], best, spec["handicap"]["id"]]]
        save_week(data)
        _report(spec, best)
        return f"Week run finished with a score of {score}." + (" A new best for this week." if previous is None or score > previous else "")
    save_week(data)
    return message


def _strip_html(history):
    shown = history[-STRIP_WEEKS:]
    if not shown:
        return '<p class="comparison-message">Your finished weeks will show here.</p>'
    top = max(1, max(entry[1] for entry in shown))
    labels = {h["id"]: h["label"] for h in HANDICAPS}
    items = "".join(
        f'<li title="{html.escape(labels[ident], quote=True)}">'
        f'<span class="week-bar" style="height:{max(2, round(36 * max(0, best) / top))}px" aria-hidden="true"></span>'
        f'<span class="week-strip-score">{best}</span><span class="week-strip-week">{html.escape(week[5:])}</span>'
        f'<span class="sr-only">, {html.escape(week)}, {html.escape(labels[ident])}</span></li>'
        for week, best, ident in shown
    )
    return f'<p class="meter-label">Your weeks (best score)</p><ol class="week-strip">{items}</ol>'


def week_html():
    day = week_today()
    spec = week_spec(day)
    data = load_week()
    actions = data["actions"] if data["week"] == spec["week"] else []
    handicap = spec["handicap"]
    events = "; ".join(
        f"round {n}: {SHOCKS[s]['label']} ({SHOCKS[s]['text']})" for n, s in sorted(spec["shocks"].items())
    )
    upcoming = week_spec(day + datetime.timedelta(days=7))["handicap"]["label"]
    with week_world(spec):
        farm, _done = replay(spec, actions)
        finished = farm.round_number > WEEK_ROUNDS
        score = week_score(farm)
        status = (
            f"Round {min(farm.round_number, WEEK_ROUNDS)} of {WEEK_ROUNDS}. Funds {farm.funds:.0f}, herd {farm.herd_size}, "
            f"methane {farm.methane:.0f}, {farm.coupling_ratio():.2f} methane per cow, "
            f"pressure {farm.pressure_fraction() * 100:.0f}%, score {score}."
        )
        buttons = []
        for key, label in LEVERS:
            if _blocked(spec, farm, key):
                buttons.append((key, f"{label}: {'closed' if key in handicap.get('blocked', ()) else 'none left'} this week", True))
                continue
            owned = farm.decoupling_investment.get(key) if key in DECOUPLING_MEASURES else (
                farm.plant_pivot_investment if key == "pivot" else farm.herd_size)
            cost = _cost(farm, key)
            buttons.append((key, f"{label} ({cost:.0f}), have {owned}", finished or farm.funds < cost))
    buttons.append(("advance", "Advance round", finished))
    row = "".join(
        f'<button type="button" class="secondary" data-act="{act}"{" disabled" if off else ""}>{html.escape(text)}</button>'
        for act, text, off in buttons
    )
    best = _best(data["history"], spec["week"])
    best_text = "" if best is None else f" Your best this week: {best}."
    return (
        f'<p class="comparison-message">Week {spec["week"]} (from {spec["monday"].isoformat()}, UTC). '
        f'<strong>{html.escape(handicap["label"])}</strong>: {html.escape(handicap["text"])} '
        f'{WEEK_ROUNDS} rounds, the same for everybody. Score: funds, plus {COW_VALUE} a cow, minus the methane penalty. '
        f'Next week: {html.escape(upcoming)}.</p>'
        f'<p class="comparison-message">Events: {html.escape(events)}.</p>'
        f'<p class="comparison-message"><strong>{"Finished. " if finished else ""}{html.escape(status)}</strong>{best_text}</p>'
        f'<div class="modes-row">{row}<button type="button" class="secondary" data-act="restart">Start again</button></div>'
        '<p class="comparison-message">Played on a separate farm: your own farm and saves are not changed.</p>'
        f'{_strip_html(data["history"])}'
    )


def render_week():
    document.getElementById("week-box").innerHTML = week_html()


def mount():
    """LZ-4: called once by boot.js, when the Ranch of the Week panel is first opened."""
    document.getElementById("week-box").addEventListener("click", create_proxy(on_week_click))
    render_week()


def on_week_click(event=None):
    target = getattr(event, "target", None)
    act = target.getAttribute("data-act") if target is not None else None
    if not act:
        return
    message = week_act(str(act))
    render_week()
    document.getElementById("week-status").innerText = message
    finder = getattr(document, "querySelector", None)  # the box was redrawn: give keyboard users their place back
    element = finder(f'#week-box [data-act="{act}"]') if finder is not None else None
    if element is not None:
        element.focus()
