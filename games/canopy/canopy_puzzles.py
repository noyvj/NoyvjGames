"""The puzzle activities: the dying plot, grove panels, the carbon balance and forest anomalies. Every puzzle is made
from a number, so it is the same every time; nothing is timed and a wrong answer costs nothing."""

import json

from canopy_helpers import _gb_hash
from canopy_journal import grove_add, grove_count, grove_get, grove_set

# --- R4-PC-17: the mystery of the dying plot -------------------------------------------------------------------------
SAMPLES = ("soil", "camera", "water")
SAMPLE_LABEL = {"soil": "Soil sample", "camera": "Camera trap", "water": "Water sample"}
CAUSES = {
    "drought": ("Drought", {"soil": "hard", "camera": "deer", "water": "low"},
                "Not enough water: the ground sets hard, the stream runs low and thirsty animals wander through."),
    "flooded": ("Waterlogged roots", {"soil": "wet", "camera": "frogs", "water": "high"},
                "Too much water: the ground stays sodden, the water stands high and frogs move in."),
    "beetles": ("Bark beetles", {"soil": "dust", "camera": "woodpecker", "water": "clear"},
                "Beetles under the bark: fine wood dust gathers at the foot and a woodpecker works the same trunk."),
    "browsing": ("Too many deer", {"soil": "churned", "camera": "deer", "water": "clear"},
                 "Browsing: the ground is churned by hooves and young shoots are eaten; the water is untouched."),
    "compaction": ("Packed soil", {"soil": "hard", "camera": "vehicle", "water": "puddled"},
                   "Wheels have packed the ground: it is hard, and rain sits on top instead of soaking in."),
    "runoff": ("Dirty run-off", {"soil": "wet", "camera": "vehicle", "water": "cloudy"},
               "Something washes in from outside: the ground is wet, the water cloudy, and traffic passes by."),
}
CLUE_TEXT = {
    "soil": {"hard": "The trowel barely goes in: the soil is hard as brick.", "wet": "The soil is sodden and smells sour.",
             "dust": "The soil looks normal, but fine wood dust lies at the foot of the trunk.",
             "churned": "The surface is churned up and printed with small cloven tracks."},
    "camera": {"deer": "The camera shows deer, again and again.", "frogs": "The camera shows frogs where there were none.",
               "woodpecker": "A woodpecker hammers the same trunk in every frame.",
               "vehicle": "The camera catches wheels passing the plot."},
    "water": {"low": "The stream beside the plot is down to a trickle.", "high": "Water stands almost up to the roots.",
              "clear": "The water is clear and at its usual level.", "puddled": "Rain sits in puddles that will not drain.",
              "cloudy": "The water is cloudy, with a thin film on it."},
}


def mystery_cause(case):
    ids = sorted(CAUSES)
    return ids[_gb_hash(7717, case) % len(ids)]


def _mystery_state():
    state = grove_get("mystery", {})
    case = state.get("case") if type(state.get("case")) is int and state.get("case") > 0 else 1
    checked = [s for s in state.get("checked", []) if s in SAMPLES] if isinstance(state.get("checked"), list) else []
    wrong = [c for c in state.get("wrong", []) if c in CAUSES] if isinstance(state.get("wrong"), list) else []
    return {"case": case, "checked": checked, "wrong": wrong, "solved": state.get("solved") is True}


def mystery_json():
    state = _mystery_state()
    cause = mystery_cause(state["case"])
    signature = CAUSES[cause][1]
    return json.dumps({
        "case": state["case"], "solved": state["solved"], "wrong": state["wrong"],
        "answer": CAUSES[cause][0] if state["solved"] else None,
        "samples": [{"id": s, "label": SAMPLE_LABEL[s], "text": CLUE_TEXT[s][signature[s]] if s in state["checked"] else None}
                    for s in SAMPLES],
        "causes": [{"id": c, "name": CAUSES[c][0], "note": CAUSES[c][2]} for c in sorted(CAUSES)],
        "solved_total": grove_get("mysteries_solved", 0), "causes_found": len(grove_get("causes_found", [])),
        "causes_total": len(CAUSES),
    })


def mystery_check(sample):
    state = _mystery_state()
    if sample not in SAMPLES or state["solved"] or sample in state["checked"]:
        return False
    state["checked"].append(sample)
    grove_set("mystery", state)
    return True


def mystery_answer(cause):
    """True when the named cause is right. A wrong one is only struck off."""
    state = _mystery_state()
    if cause not in CAUSES or state["solved"] or not state["checked"]:
        return False
    if cause != mystery_cause(state["case"]):
        if cause not in state["wrong"]:
            state["wrong"].append(cause)
        grove_set("mystery", state)
        return False
    state["solved"] = True
    grove_set("mystery", state)
    grove_count("mysteries_solved")
    grove_add("causes_found", cause)
    return True


def mystery_next():
    state = _mystery_state()
    grove_set("mystery", {"case": state["case"] + 1, "checked": [], "wrong": [], "solved": False})
    return state["case"] + 1
