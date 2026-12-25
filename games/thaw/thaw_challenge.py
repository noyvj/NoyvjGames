"""GG-9: the challenge ladder. Named modifier runs (Minimalist, All-in Output then pivot, Blind until round 10 ...) of a
fixed length, picked on the shared level select (shared/level-select.js, W-1) before round 1. The score is the average degrees
saved across Regions A to C once the last round has been played; bronze, silver and gold are score bands (thaw_rules.CHALLENGES).
Medals and the trophy shelf live on this device (localStorage), never in a save. A ladder run is unranked, never timed and
nothing in it is random. The rules themselves (a unit cap, a locked lever, a blind stretch) are read by thaw_model."""

import json

import thaw_runstate as runstate
from js import document
from pyodide.ffi import create_proxy
from thaw_bridge import _escape, _num, _read_local_storage_item, _write_local_storage_item
from thaw_coldcase import COLD_CASE_ROUNDS, COLD_PREFIX, cold_case, cold_case_for, today_utc
from thaw_events import add_note
from thaw_mechanics import unranked_reasons
from thaw_model import (
    average_saved, challenge_blind_now, challenge_def, cold_case_run, deg, region, region_b, region_c, region_d,
)
from thaw_rules import (
    CHALLENGE_BY_KEY, CHALLENGE_MEDALS, CHALLENGE_STORAGE_KEY, CHALLENGES, COLD_CASE_KEEP, COLD_CASE_STORAGE_KEY,
    DIFFICULTIES,
)
from thaw_station import award_research_credit
from thaw_runs import record_field_note
from thaw_sciencelog import _log_action

_ALL = (region, region_b, region_c, region_d)
MEDAL_MARK = {"none": "no medal", "bronze": "\u2605 bronze", "silver": "\u2605\u2605 silver", "gold": "\u2605\u2605\u2605 gold"}
_RANK = {"none": 0, "bronze": 1, "silver": 2, "gold": 3}
_records = {}  # id -> {"saved", "medal"}, read from localStorage once and kept in step with it
_loaded = []
_screen = []  # the shared level-select screen, built on first use
_proxies = []
_hooks = {"start": None}  # thaw_handlers sets this: it starts the challenge and redraws the page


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
                and isinstance(entry.get("medal"), str) and entry["medal"] in _RANK:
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
def start_problem():
    """"" when a ladder run can start now, otherwise one sentence saying why not."""
    fresh = (
        not runstate.run_over and all(r.round_number == 1 for r in _ALL)
        and all(sum(r.capacity.values()) == 0 for r in (region, region_b, region_c))
        and region.policy_stance is None and runstate.loadout is None
    )
    if not fresh:
        return "A ladder run starts on a fresh game, before round 1 and before anything is invested or chosen. Start a new game from the opening screen first."
    if runstate.challenge is not None:
        return "A ladder challenge is already chosen for this game. Drop it first to pick another."
    if (
        runstate.hold_the_line or runstate.long_game or runstate.difficulty != "standard" or runstate.crises["on"]
        or runstate.grants["on"] or runstate.stabilise["on"] or runstate.survey["on"] or runstate.boon_in_run or runstate.boon_monitor_discount
    ):
        return "Switch off Hold the Line, the long game, crisis events, research grants, sensor routing, survey mode, the daily boon and any difficulty but Standard first: a ladder run starts plain."
    return ""


def _shift_funds(amount):
    for r in _ALL:
        r.funds = max(0.0, r.funds + amount)


def _start_shift(c):
    """The funds a challenge adds to (or takes off) every region at the start."""
    mods = c["mods"]
    return mods.get("funds", 0.0) + (DIFFICULTIES[mods["difficulty"]]["funds"] if "difficulty" in mods else 0.0)


def _set_start_temperatures(temps):
    """GG-7: Regions A to C start at `temps` (Region D shadows A). () puts every region back to a start at zero."""
    for r, start in zip(_ALL, (*temps, temps[0]) if temps else (0.0,) * len(_ALL)):
        r.start_temperature = start


def _warm(temps):
    _set_start_temperatures(temps)
    for r in _ALL:
        r.temperature = r.counterfactual_temperature = r.start_temperature


def start_challenge(key):
    """Chooses a rung (or a Cold Case) and applies its starting changes. Returns True when it took."""
    c = CHALLENGE_BY_KEY.get(key) or cold_case_for(key)
    if c is None or start_problem():
        return False
    runstate.challenge = new_challenge(key)
    if "difficulty" in c["mods"]:
        runstate.difficulty = c["mods"]["difficulty"]
    _shift_funds(_start_shift(c))
    if "start_temps" in c:
        _warm(c["start_temps"])
    _log_action("A", f"{_name(c)} was started: {c['rounds']} rounds.")
    return True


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
    runstate.challenge = None
    if "start_temps" in c:
        _warm(())
    return True


def _name(c):
    return f"the {c['title']}" if "start_temps" in c else f"the ladder challenge {c['title']}"


def rounds_played():
    return max(0, region.round_number - 1)


def _extra_rules(c):
    """True when a rule beyond the challenge's own is switched on."""
    allowed = {"a ladder challenge", "the Cold Case"} | ({"a custom difficulty"} if "difficulty" in c["mods"] else set())
    return bool(set(unranked_reasons()) - allowed)


def check_challenge_end():
    """Called once per Advance Round after every region has advanced: the run ends when its last round has been played."""
    c = challenge_def()
    if c is None or runstate.challenge["done"] or runstate.run_over or rounds_played() < c["rounds"]:
        return False
    saved = round(average_saved(), 3)
    medal = medal_for(c, saved)
    if _extra_rules(c):  # an extra rule was switched on during the run: the score stands, the medal does not
        medal = "none"
    runstate.challenge["done"] = {"saved": saved, "medal": medal}
    runstate.run_result = {"survived": c["rounds"], "saved": saved, "reason": "limit"}
    runstate.run_over = True
    record_field_note()
    if cold_case_run():
        _remember_cold(c["id"][len(COLD_PREFIX):], saved)
        text = f"the {c['title']} is closed: {deg(saved)} saved on average."
    else:
        _remember(c["id"], saved, medal)
        text = f"the ladder challenge {c['title']} is over: {deg(saved)} saved on average, {MEDAL_MARK[medal]}."
    _log_action("A", text)
    add_note(text[0].upper() + text[1:])
    if award_research_credit():  # GG-3
        add_note("1 research credit earned: spend it under Run setup, Station upgrades.")
    sync_ladder()
    return True


# ---------------------------------------------------------------------------------------------------------------------
# GG-7: the daily Cold Case. Its best score for each date is kept on this device; it has no medals.
# ---------------------------------------------------------------------------------------------------------------------
def cold_records():
    try:
        raw = json.loads(_read_local_storage_item(COLD_CASE_STORAGE_KEY) or "{}")
    except (ValueError, TypeError):
        return {}
    if not isinstance(raw, dict):
        return {}
    return {d: float(v) for d, v in raw.items() if cold_case(d) is not None and _num(v, -1000000, 1000000000)}


def _remember_cold(date_text, saved):
    records = cold_records()
    records[date_text] = round(max(saved, records.get(date_text, saved)), 3)
    kept = dict(sorted(records.items())[-COLD_CASE_KEEP:])
    _write_local_storage_item(COLD_CASE_STORAGE_KEY, json.dumps(kept))


def cold_setup_html():
    today = cold_case(today_utc())
    active = runstate.challenge is not None and cold_case_run()
    shown = challenge_def() if active else today
    button = ""
    if active and can_drop():
        button = '<button type="button" id="setup-cold-drop" class="secondary" data-action="coldcase:drop">Drop the Cold Case</button>'
    elif not active:
        off = " disabled" if start_problem() else ""
        button = f'<button type="button" id="setup-cold-start" class="secondary" data-action="coldcase:start"{off}>Open today\'s Cold Case</button>'
    temps = ", ".join(f"Region {label} {deg(t)}" for label, t in zip("ABC", shown["start_temps"]))
    records = cold_records()
    best = records.get(shown["id"][len(COLD_PREFIX):])
    lines = [
        f"{shown['title']}. Starts warm: {temps}. Twist: {rule_text(shown)}. {COLD_CASE_ROUNDS} rounds, scored in degrees saved. "
        "Everyone gets the same case on the same UTC date. Unranked.",
        f"Cold Cases closed on this device: {len(records)}." + (f" Best on this one: {deg(best)} saved." if best is not None else ""),
    ]
    if active:
        done = runstate.challenge["done"]
        lines.insert(0, challenge_status_text() if done else f"Being played: round {min(rounds_played() + 1, COLD_CASE_ROUNDS)} of {COLD_CASE_ROUNDS}.")
    elif start_problem():
        lines.append(start_problem())
    return (
        '<p class="meter-label">Daily Cold Case (optional)</p>'
        f'<div class="policy-stance-buttons">{button}</div>'
        + "".join(f'<p class="comparison-message">{_escape(line)}</p>' for line in lines)
    )


def _cold_compare_line(saved):
    """The desk card's community line. The page (community-compare.js, window.thawColdCompare) fills it in when the stats
    backend has an answer; otherwise it keeps the plain sentence."""
    if _extra_rules(challenge_def()):
        return ""
    ask = getattr(_window(), "thawColdCompare", None)
    if ask is not None:
        ask(saved)  # answers later, once the card is on the page
    return '<p class="comparison-message" id="cold-compare-display">No community comparison to show yet.</p>'


def handle_cold_action(action):
    """`coldcase:start` and `coldcase:drop`. True when the game changed."""
    kind, _, value = str(action).partition(":")
    if kind == "coldcase" and value == "start":
        return start_challenge(COLD_PREFIX + today_utc())
    if kind == "coldcase" and value == "drop" and cold_case_run():
        return drop_challenge()
    return False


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
    if c is not None and cold_case_run():
        done = runstate.challenge["done"]
        if done:
            return f"{c['title']} is closed: {deg(done['saved'])} saved on average."
        return f"{c['title']}: round {min(rounds_played() + 1, c['rounds'])} of {c['rounds']}. Rule: {rule_text(c)}."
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
    if can_drop() and not cold_case_run():
        buttons += '<button type="button" id="setup-ladder-drop" class="secondary" data-action="ladder:drop">Drop this challenge</button>'
    ladder_line = "A Cold Case is the run being played." if cold_case_run() else challenge_status_text()
    return (
        '<p class="meter-label">Challenge ladder (optional)</p>'
        f'<div class="policy-stance-buttons">{buttons}</div>'
        f'<p class="comparison-message">{_escape(ladder_line)}</p>' + shelf_html()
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
    if not d:
        return ""
    c = challenge_def()
    if cold_case_run():
        return (
            f'<div class="desk-card"><p class="meter-label">Case closed</p>'
            f'<p class="comparison-message">{_escape(challenge_status_text())} A new case opens at midnight UTC.</p>'
            f'{_cold_compare_line(d["saved"])}</div>'
        )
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
        # GG-7: a finished Cold Case's result, write-only, for the community comparison (never read back).
        if cold_case_run() and c["done"] and not _extra_rules(challenge_def()):
            state["cold_case"] = {"date": c["id"][len(COLD_PREFIX):], "saved": c["done"]["saved"]}


def import_challenge_state(data, problems):
    """Called by load_state AFTER the run flags are reset: a finished challenge puts the run back to its over state."""
    raw = data.get("challenge")
    runstate.challenge = None
    _set_start_temperatures(())
    if raw is None:
        return
    case = cold_case_for(raw.get("id")) if isinstance(raw, dict) else None
    ok = isinstance(raw, dict) and isinstance(raw.get("id"), str) and (raw["id"] in CHALLENGE_BY_KEY or case is not None)
    done = raw.get("done") if ok else None
    if ok and done is not None and not (
        isinstance(done, dict) and _num(done.get("saved"), -1000000, 1000000000) and isinstance(done.get("medal"), str) and done["medal"] in _RANK
    ):
        ok = False
    if not ok:
        problems.append("challenge ladder run")
        return
    runstate.challenge = new_challenge(raw["id"])
    if case is not None:
        _set_start_temperatures(case["start_temps"])  # the temperatures themselves came back with the regions
    if done is not None:
        runstate.challenge["done"] = {"saved": float(done["saved"]), "medal": done["medal"]}
        runstate.run_over = True
        runstate.run_result = {"survived": challenge_def()["rounds"], "saved": float(done["saved"]), "reason": "limit"}
