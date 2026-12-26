"""The shelves: Specimen Jars (R4-PI-3). Creatures appear as the ocean changes, never by luck, and each jar stays on the
shelf in this browser. Facts come from data/specimens.json (WoRMS and Wikipedia, dated; a lazy pack, LZ-4); the page can read the latest
Wikipedia summary on request (harbour.js)."""

import json
import os

from tide_harbour import DECORATORS
from tide_model_coast import BUOY_SITES, GOAL_LEVEL, SHELL_IDS, SHELL_NAMES, STANDING_GOALS
from tide_keep import button, has_keep, hget, keep_add, keep_ids, note, section

# (measure, threshold) for each of the 24 jars, in the data file's order. measure: acid = highest acidity this run,
# sea = sea level, season = seasons played.
_PLAN = (
    ("acid", 2), ("season", 2), ("acid", 4), ("sea", 10), ("season", 4), ("acid", 6), ("sea", 20), ("season", 6),
    ("acid", 8), ("sea", 30), ("season", 8), ("acid", 10), ("sea", 40), ("season", 10), ("acid", 12), ("sea", 50),
    ("season", 13), ("acid", 15), ("sea", 60), ("season", 16), ("acid", 18), ("sea", 70), ("season", 20), ("acid", 24),
)
# The WoRMS ids of the 24 creatures, in the same order: jars are collected from these, so the facts file can wait.
JAR_KEYS = (
    "141887", "342218", "325299", "127165", "127338", "126556", "126393", "127374", "126733", "281482", "342082",
    "259252", "135311", "135282", "105824", "105831", "105842", "217438", "126545", "137250", "266010", "249751",
    "1047485", "126343"
)
_ui = {"open": ""}


def load_specimens():
    try:
        import js  # noqa: PLC0415
    except ImportError:
        js = None
    raw = getattr(js, "SPECIMENS_JSON", None) if js is not None else None
    try:
        if raw is None:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "specimens.json"), encoding="utf-8") as handle:
                raw = handle.read()
        return json.loads(str(raw))
    except (ValueError, OSError):
        return {"read": "", "specimens": []}


_data = None


def specimens():
    global _data
    if _data is None:
        data = load_specimens()
        if not data["specimens"]:
            return data  # not fetched yet (LZ-4: the shelves fetch it): ask again next time
        _data = data
    return _data


def jar_key(entry):
    return str(entry["aphia_id"])


def measure(state, kind):
    return {"acid": state.max_acidity_ever, "sea": state.sea_level, "season": state.season - 1}[kind]


def condition_words(kind, level):
    return {"acid": f"acidity reaches {level:g}", "sea": f"the sea level reaches {level:g}",
            "season": f"{level} seasons have passed"}[kind]


def collect_jars(state):
    """Called on every redraw: bottles any creature whose change has happened."""
    for key, (kind, level) in zip(JAR_KEYS, _PLAN):
        if measure(state, kind) >= level:
            keep_add("jars", key)


def jar_detail(entry, read):
    wiki = entry["wikipedia"]
    size = entry.get("body_size") or []
    size_line = ""
    if size:
        size_line = note(f"WoRMS body size entry: {size[0]['value']} {size[0].get('unit', '')} (reference: {size[0].get('reference', '')[:120]}).")
    english = ", ".join(entry.get("english_names", [])[:2])
    return (f'<div class="jar-card"><p class="comparison-message"><strong><em>{entry["scientific_name"]}</em></strong>'
            f'{" (" + english + ")" if english else ""}</p>'
            + note(wiki["extract"])
            + note(f'From <a href="{wiki["url"]}" target="_blank" rel="noopener">Wikipedia: {wiki["title"]}</a> (CC BY-SA), '
                   f'and <a href="{entry["worms_url"]}" target="_blank" rel="noopener">WoRMS</a>; read {read}.')
            + size_line
            + f'<div class="hb-row"><button type="button" class="secondary" data-wiki="{wiki["title"]}">Read the latest from Wikipedia</button></div>'
            + '<p class="comparison-message" id="jar-live" role="status"></p></div>')


def jars_body(state):
    data = specimens()
    if not data["specimens"]:
        return note("The jar labels are not here yet. Close this section and open it again to fetch them.")
    have = keep_ids("jars")
    jars = []
    detail = ""
    for number, (entry, (kind, level)) in enumerate(zip(data["specimens"], _PLAN), 1):
        key = jar_key(entry)
        if key in have:
            name = (entry["english_names"] or [entry["scientific_name"]])[0]
            jars.append(button("jars", "open", f"\U0001FAD9 {name}", arg=key, pressed=_ui["open"] == key, cls="secondary jar"))
            if _ui["open"] == key:
                detail = jar_detail(entry, data["read"])
        else:
            jars.append(f'<span class="jar jar--empty">\u25cc Jar {number}: appears when {condition_words(kind, level)}</span>')
    return (note(f"{len([1 for e in data['specimens'] if jar_key(e) in have])} of {len(data['specimens'])} jars filled. Tap a jar to read about it.")
            + f'<div class="jar-shelf">{"".join(jars)}</div>' + detail)


def jars_act(state, name, arg):
    _ui["open"] = "" if _ui["open"] == arg else arg
    return ""


section("jars", "shelves", "Specimen Jars", "Deep-water creatures turn up as the ocean changes. A calm, slightly eerie shelf to complete.", jars_body, jars_act)
DECORATORS.append(collect_jars)


# ---- R4-PI-4 survey robot and buoys ------------------------------------------------
def robot_body(state):
    placed = state.harbour.get("buoys", [])
    ever = keep_ids("buoys")
    sites = []
    for i, (name, _share) in enumerate(BUOY_SITES):
        if i in placed:
            sites.append(f'<span class="buoy buoy--set">\u25c9 {name}: {state.site_acidity(i):.1f}</span>')
        else:
            mark = " \u2713" if str(i) in ever else ""
            sites.append(button("robot", "scan", f"\u25cb Scan {name}{mark}", arg=i, off=not state.can_scan()))
    ready = "The robot is ready." if state.can_scan() else "The robot has scanned this season; it can go out again next season."
    return (note(f"{len(placed)} of {len(BUOY_SITES)} buoys in the water this run; {len(ever)} stretches collected ever (\u2713). {ready}")
            + f'<div class="jar-shelf">{"".join(sites)}</div>')


def robot_act(state, name, arg):
    if arg.isdigit() and state.scan_site(int(arg)):
        return f"Buoy placed at {BUOY_SITES[int(arg)][0]}: {state.site_acidity(int(arg)):.1f} acidity."
    return "The robot cannot scan that now."


section("robot", "shelves", "Survey robot and buoys", "Send the little robot to one stretch of sea each season. It reports the water there and leaves a buoy.", robot_body, robot_act)


# ---- R4-PI-5 standing goals ------------------------------------------------------
def goals_body(state):
    if not state.extras_ok():
        return note("Standing goals are off in Harbor Trials and the Daily Tide.")
    rows = []
    for goal_id, (label, upgrade, effect) in STANDING_GOALS.items():
        level = state.goal_level(goal_id)
        if state.has_upgrade(goal_id):
            rows.append(note(f"\u2713 {label}: reached. {upgrade} fitted: {effect}."))
        elif goal_id in hget(state, "reached"):
            rows.append(note(f"\u2713 {label}: reached. {upgrade} is ready: {effect}.")
                        + f'<div class="hb-row">{button("goals", "fit", f"Fit the {upgrade}", arg=goal_id)}</div>')
        else:
            rows.append(note(f"\u25cb {label} ({min(level, GOAL_LEVEL)} of {GOAL_LEVEL}): unlocks {upgrade}, {effect}."))
    ways = "Seawall level counts your Adaptation units, reef level adds up coral stages, fleet level counts your Output units."
    return "".join(rows) + note(ways)


def goals_act(state, name, arg):
    if name == "fit" and state.fit_upgrade(arg):
        return f"{STANDING_GOALS[arg][1]} fitted."
    return ""


section("goals", "shelves", "Three standing goals", "A charter board with no strict route: finish the three in any order.", goals_body, goals_act)


def goals_watch(state):
    state.check_goals()


DECORATORS.append(goals_watch)


# ---- R4-PI-11 shell shelf -------------------------------------------------------
def collect_shells(state):
    """Each waiting storm leaves the next shell of its kind that is not on the shelf yet."""
    for kind in state.harbour.pop("storm_wrack", []):
        for name in SHELL_NAMES.get(kind, ()):
            if keep_add("shells", name):
                break


DECORATORS.append(collect_shells)


def shells_body(state):
    have = keep_ids("shells")
    shelves = []
    for kind, names in SHELL_NAMES.items():
        cells = "".join(f'<span class="jar">\U0001F41A {n}</span>' if n in have else '<span class="jar jar--empty">\u25cc ?</span>' for n in names)
        got = len([n for n in names if n in have])
        shelves.append(note(f"After a storm graded {kind}: {got} of {len(names)}") + f'<div class="jar-shelf">{cells}</div>')
    return note(f"{len([n for n in SHELL_IDS if n in have])} of {len(SHELL_IDS)} shells. Each storm (storm seasons on) leaves the next shell of its kind.") + "".join(shelves)


section("shells", "shelves", "Shell shelf", "Storms leave shells behind. The kind depends on how the storm went, never on luck.", shells_body)
