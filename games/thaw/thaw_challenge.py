"""GG-9: the challenge ladder. Named modifier runs (Minimalist, All-in Output then pivot, Blind until round 10 ...) of a
fixed length, picked on the shared level select (shared/level-select.js, W-1) before round 1. The score is the average degrees
saved across Regions A to C once the last round has been played; bronze, silver and gold are score bands (thaw_rules.CHALLENGES).
Medals and the trophy shelf live on this device (localStorage), never in a save. A ladder run is unranked, never timed and
nothing in it is random. The rules themselves (a unit cap, a locked lever, a blind stretch) are read by thaw_model."""

import json

import thaw_runstate as runstate
from thaw_coldrules import cold_case
from js import document
from pyodide.ffi import create_proxy
from thaw_bridge import _escape, _num, _read_local_storage_item, _write_local_storage_item
from thaw_events import add_note
from thaw_mechanics import unranked_reasons
from thaw_model import average_saved, challenge_blind_now, challenge_def, cold_active, deg, region, region_b, region_c, region_d
from thaw_rules import (
    CHALLENGE_BY_KEY, CHALLENGE_MEDALS, CHALLENGE_STORAGE_KEY, CHALLENGES, DIFFICULTIES,
)
from thaw_runs import record_field_note
from thaw_sciencelog import _log_action

_ALL = (region, region_b, region_c, region_d)
MEDAL_MARK = {"none": "no medal", "bronze": "\u2605 bronze", "silver": "\u2605\u2605 silver", "gold": "\u2605\u2605\u2605 gold"}
_RANK = {"none": 0, "bronze": 1, "silver": 2, "gold": 3}
_records = {}  # id -> {"saved", "medal"}, read from localStorage once and kept in step with it
_loaded = []
_screen = []  # the shared level-select screen, built on first use
_proxies = []
_hooks = {"start": None, "daily_status": None}  # thaw_handlers sets "start"; thaw_coldcase sets "daily_status"


def new_challenge(key):
    return {"id": key, "done": None}


# ---------------------------------------------------------------------------------------------------------------------
# Medals and the per-device records
# ---------------------------------------------------------------------------------------------------------------------
def medal_for(challenge, saved):
    medal = "none"
    for name, floor in zip(CHALLENGE_MEDALS, challenge["medals"]):
        if saved >= floor:
            medal = name
    return medal


def _clean_records(raw):
    out = {}
    if not isinstance(raw, dict):
        return out
    for key, entry in raw.items():
        if key in CHALLENGE_BY_KEY and isinstance(entry, dict) and _num(entry.get("saved"), -1000000, 1000000000) \
                and entry.get("medal") in _RANK:
            out[key] = {"saved": float(entry["saved"]), "medal": entry["medal"]}
    return out


def ladder_records():
    if not _loaded:
        _loaded.append(True)
        try:
            _records.update(_clean_records(json.loads(_read_local_storage_item(CHALLENGE_STORAGE_KEY) or "null")))
        except (ValueError, TypeError):
            pass
    return _records


def _remember(key, saved, medal):
    """Keeps the best score and the best medal for one rung (they may come from different runs: neither is ever lowered)."""
    records = ladder_records()
    old = records.get(key)
    if old is not None:
        saved, medal = max(saved, old["saved"]), max(medal, old["medal"], key=lambda m: _RANK[m])
    records[key] = {"saved": round(saved, 3), "medal": medal}
    _write_local_storage_item(CHALLENGE_STORAGE_KEY, json.dumps(records))


def medal_count():
    return sum(_RANK[e["medal"]] > 0 for e in ladder_records().values())


# ---------------------------------------------------------------------------------------------------------------------
# Starting, dropping and finishing a run
# ---------------------------------------------------------------------------------------------------------------------
def set_daily_status(fn):
    _hooks["daily_status"] = fn


def start_problem(what="A ladder run"):
    """"" when a ladder run (or a Cold Case) can start now, otherwise one sentence saying why not."""
    fresh = (
        not runstate.run_over and all(r.round_number == 1 for r in _ALL)
        and all(sum(r.capacity.values()) == 0 for r in (region, region_b, region_c))
        and region.policy_stance is None and runstate.loadout is None
    )
    if not fresh:
        return f"{what} starts on a fresh game, before round 1 and before anything is invested or chosen. Start a new game from the opening screen first."
    if runstate.challenge is not None:
        return "A challenge is already chosen for this game. Drop it first to pick another."
    if (
        runstate.hold_the_line or runstate.long_game or runstate.difficulty != "standard" or runstate.crises["on"]
        or runstate.grants["on"] or runstate.stabilise["on"] or runstate.survey["on"] or runstate.boon_in_run or runstate.boon_monitor_discount
    ):
        return f"Switch off Hold the Line, the long game, crisis events, research grants, sensor routing, survey mode, the daily boon and any difficulty but Standard first: {what.lower().replace('cold case', 'Cold Case')} starts plain."
    return ""


def _shift_funds(amount):
    for r in _ALL:
        r.funds = max(0.0, r.funds + amount)


def _start_shift(c):
    """The funds a challenge adds to (or takes off) every region at the start."""
    mods = c["mods"]
    return mods.get("funds", 0.0) + (DIFFICULTIES[mods["difficulty"]]["funds"] if "difficulty" in mods else 0.0)


def start_challenge(key):
    """Chooses a rung and applies its starting changes. Returns True when it took."""
    c = CHALLENGE_BY_KEY.get(key)
    if c is None or start_problem():
        return False
    runstate.challenge = new_challenge(key)
    apply_start(c)
    _log_action("A", f"the ladder challenge {c['title']} was started: {c['rounds']} rounds.")
    return True


def apply_start(c):
    """The starting changes of a challenge (or a Cold Case): the preset, the funds and any start temperatures."""
    if "difficulty" in c["mods"]:
        runstate.difficulty = c["mods"]["difficulty"]
    _shift_funds(_start_shift(c))
    if "starts" in c:
        for r, start in zip(_ALL, c["starts"] + c["starts"][:1]):  # Region D starts with Region A
            r.temperature = r.counterfactual_temperature = start


def can_drop():
    return runstate.challenge is not None and not runstate.challenge["done"] and all(r.round_number == 1 for r in _ALL)


def drop_challenge():
    """Takes the chosen rung back before round 1 (the starting changes are undone exactly)."""
    if not can_drop():
        return False
    c = challenge_def()
    _shift_funds(-_start_shift(c))
    if "difficulty" in c["mods"]:
        runstate.difficulty = "standard"
    if "starts" in c:
        for r in _ALL:
            r.temperature = r.counterfactual_temperature = 0.0
    runstate.challenge = None
    return True


def rounds_played():
    return max(0, region.round_number - 1)


def check_challenge_end():
    """Called once per Advance Round after every region has advanced: the run ends when its last round has been played."""
    c = challenge_def()
    if c is None or cold_active() or runstate.challenge["done"] or runstate.run_over or rounds_played() < c["rounds"]:
        return False
    saved = round(average_saved(), 3)
    medal = medal_for(c, saved)
    allowed = {"a ladder challenge"} | ({"a custom difficulty"} if "difficulty" in c["mods"] else set())
    if set(unranked_reasons()) - allowed:  # an extra rule was switched on during the run: the score stands, the medal does not
        medal = "none"
    runstate.challenge["done"] = {"saved": saved, "medal": medal}
    runstate.run_result = {"survived": c["rounds"], "saved": saved, "reason": "limit"}
    runstate.run_over = True
    record_field_note()
    _remember(c["id"], saved, medal)
    text = f"the ladder challenge {c['title']} is over: {deg(saved)} saved on average, {MEDAL_MARK[medal]}."
    _log_action("A", text)
    add_note(text[0].upper() + text[1:])
    sync_ladder()
    return True


# ---------------------------------------------------------------------------------------------------------------------
# The shared level select
# ---------------------------------------------------------------------------------------------------------------------
def levels_list():
    return [
        {"id": c["id"], "title": c["title"], "kind": c["kind"], "better": "higher", "unit": "degrees saved",
         "blurb": f"{c['blurb']} {c['rounds']} rounds. Bronze {c['medals'][0]:g}, silver {c['medals'][1]:g}, gold {c['medals'][2]:g} degrees saved."}
        for c in CHALLENGES
    ]


def levels_state():
    done, best = [], {}
    for c in CHALLENGES:
        entry = ladder_records().get(c["id"])
        if entry is not None:
            done.append(c["id"])
            best[c["id"]] = {"value": entry["saved"], "text": f"{MEDAL_MARK[entry['medal']]}, {entry['saved']:.1f} saved"[:60]}
    return {"done": done, "best": best}


def _window():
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


def can_play_text(_level=None):
    """The level screen's extra gate: True when a run can start, else the reason (shown on every card)."""
    return start_problem() or True


def set_start_hook(fn):
    _hooks["start"] = fn


def _on_start(level_id, _level=None):
    hook = _hooks["start"]
    if hook is not None:
        hook(str(level_id))


def _proxy(fn):
    p = create_proxy(fn)
    _proxies.append(p)
    return p


def ladder_screen():
    """The level-select screen, built once; None when the page has no shared script (a test, or it failed to load)."""
    if _screen:
        return _screen[0]
    window = _window()
    factory = getattr(getattr(window, "NoyvjLevels", None), "create", None) if window is not None else None
    options = _to_js({
        "domId": "ladder-select", "title": "Challenge ladder", "levels": levels_list(), "state": levels_state(),
        "onStart": _proxy(_on_start), "canPlay": _proxy(can_play_text), "onChange": _proxy(lambda *args: None),
    }) if factory is not None else None
    if options is None:
        return None
    try:
        _screen.append(factory(options))
    except Exception:  # noqa: BLE001 -- a JS-side failure must never break the game
        return None
    return _screen[0]


def open_ladder():
    screen = ladder_screen()
    if screen is None:
        return False
    try:
        screen.open()
    except Exception:  # noqa: BLE001
        return False
    return True


def sync_ladder():
    if not _screen:
        return
    payload = _to_js(levels_state())
    try:
        if payload is not None:
            _screen[0].setState(payload)
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------------------------------------------------
# What is drawn: the setup block, the result card and the blind stretch
# ---------------------------------------------------------------------------------------------------------------------
def rule_text(c):
    mods = c["mods"]
    parts = []
    if "cap" in mods:
        parts.append(f"at most {mods['cap']} units in each region")
    if "only_output_until" in mods:
        parts.append(f"only Output can be bought until round {mods['only_output_until']}")
    for category in mods.get("locked", ()):
        parts.append(f"{category} is closed")
    if "funds" in mods:
        parts.append(f"{abs(mods['funds']):.0f} {'fewer' if mods['funds'] < 0 else 'extra'} starting funds")
    if "difficulty" in mods:
        parts.append(f"the {DIFFICULTIES[mods['difficulty']]['label']} preset")
    if "blind_until" in mods:
        parts.append(f"no previews or graphs until round {mods['blind_until']}")
    return "; ".join(parts) if parts else "no extra rule"


def challenge_status_text():
    c = challenge_def()
    if cold_active():
        return _hooks["daily_status"]() if _hooks["daily_status"] else c["title"]
    if c is None:
        return "No challenge chosen. Open the ladder to pick one before round 1 on a fresh game: a fixed number of rounds with one twist, scored in degrees saved, with bronze, silver and gold medals. A ladder run is unranked."
    if runstate.challenge["done"]:
        d = runstate.challenge["done"]
        return f"{c['title']} is over: {deg(d['saved'])} saved on average, {MEDAL_MARK[d['medal']]}."
    left = max(0, c["rounds"] - rounds_played())
    return (
        f"{c['title']}: round {min(rounds_played() + 1, c['rounds'])} of {c['rounds']} ({left} to play). Rule: {rule_text(c)}. "
        f"Medals at {c['medals'][0]:g}, {c['medals'][1]:g} and {c['medals'][2]:g} degrees saved on average. Unranked."
    )


def shelf_html():
    records = ladder_records()
    rows = []
    for i, c in enumerate(CHALLENGES, start=1):
        e = records.get(c["id"])
        got = f"{MEDAL_MARK[e['medal']]}, best {e['saved']:.1f} saved" if e else "not played yet"
        rows.append(f"<li>{i}. {_escape(c['title'])}: {_escape(got)}.</li>")
    return (
        f'<p class="comparison-message">Trophy shelf: {medal_count()} of {len(CHALLENGES)} rungs with a medal.</p>'
        f'<ul class="setup-list" aria-label="Trophy shelf">{"".join(rows)}</ul>'
    )


def ladder_setup_html():
    buttons = '<button type="button" id="setup-ladder-open" class="secondary" data-action="ladder:open">Open the ladder</button>'
    if can_drop():
        buttons += '<button type="button" id="setup-ladder-drop" class="secondary" data-action="ladder:drop">Drop this challenge</button>'
    return (
        '<p class="meter-label">Challenge ladder (optional)</p>'
        f'<div class="policy-stance-buttons">{buttons}</div>'
        f'<p class="comparison-message">{_escape(challenge_status_text())}</p>' + shelf_html()
    )


def handle_ladder_action(action):
    """`ladder:open` and `ladder:drop`. True only when the game itself changed (a redraw is needed)."""
    kind, _, value = str(action).partition(":")
    if kind == "ladder" and value == "open":
        open_ladder()
        return False
    if kind == "ladder" and value == "drop":
        return drop_challenge()
    return False


def ladder_desk_html():
    d = runstate.challenge["done"] if runstate.challenge else None
    if not d or cold_active():
        return ""
    c = challenge_def()
    nxt = next((n for n, floor in zip(CHALLENGE_MEDALS, c["medals"]) if d["saved"] < floor), None)
    more = f" {deg(c['medals'][CHALLENGE_MEDALS.index(nxt)] - d['saved'])} more saved would earn {nxt}." if nxt else " That is the top medal."
    return (
        f'<div class="desk-card"><p class="meter-label">Ladder result: {_escape(c["title"])}</p>'
        f'<p class="comparison-message">{_escape(challenge_status_text())}{_escape(more)} Start a new game from the opening screen to try another rung.</p></div>'
    )


_blind_applied = [False]


def render_blind_stretch():
    """GG-25 reuse: while a ladder challenge's blind stretch runs the page's blindfold switch (html[data-blindfold]) is on;
    afterwards it goes back to what the player's own Settings choice says. Does nothing outside a ladder challenge."""
    blind = challenge_blind_now()
    if not blind and not _blind_applied[0]:
        return
    own = _read_local_storage_item("thaw-blindfold") == "true"
    try:
        document.documentElement.setAttribute("data-blindfold", "true" if (blind or own) else "false")
    except AttributeError:  # a test's fake document has no root element
        pass
    _blind_applied[0] = blind


# ---------------------------------------------------------------------------------------------------------------------
# Save: the key is written only while a challenge is chosen, and checked on load.
# ---------------------------------------------------------------------------------------------------------------------
def export_challenge_state(state):
    c = runstate.challenge
    if c is not None:
        state["challenge"] = {"id": c["id"], "done": dict(c["done"]) if c["done"] else None}
        # GG-7: a counted Cold Case score, write-only, for the community comparison (never read back).
        if cold_active() and c["done"] and c["done"].get("counted"):
            state["cold_case"] = {"date": c["id"][len("cold:"):], "saved": c["done"]["saved"], "score": c["done"]["score"]}


def import_challenge_state(data, problems):
    """Called by load_state AFTER the run flags are reset: a finished challenge puts the run back to its over state."""
    raw = data.get("challenge")
    runstate.challenge = None
    if raw is None:
        return
    rung = None
    if isinstance(raw, dict) and isinstance(raw.get("id"), str):
        rung = CHALLENGE_BY_KEY.get(raw["id"]) or cold_case(raw["id"])
    ok = rung is not None
    done = raw.get("done") if ok else None
    if ok and done is not None and not (
        isinstance(done, dict) and _num(done.get("saved"), -1000000, 1000000000) and done.get("medal") in _RANK
    ):
        ok = False
    if not ok:
        problems.append("challenge ladder run")
        return
    runstate.challenge = new_challenge(raw["id"])
    if done is not None:
        runstate.challenge["done"] = {"saved": float(done["saved"]), "medal": done["medal"]}
        if "starts" in rung and _num(done.get("score"), 0, 1000000):
            runstate.challenge["done"].update(score=int(done["score"]), counted=done.get("counted") is True)
        runstate.run_over = True
        runstate.run_result = {"survived": rung["rounds"], "saved": float(done["saved"]), "reason": "limit"}
