"""Lexis -- the Contact report shown after contact with planets 2 and 3.

The one place the game says, after the fact, what each sign really means and which notebook entries were
right. Everything is computed from the state and the true language data (never stored), so it cannot
disagree with the engine. During play the notebook is never marked; this is the closing account.
"""

from answers import how_many, tally_truth, turning_truth
from bridge import MARKERS
from compound import COMPONENTS
from pulse import PULSE

# What the report calls each planet, and the order it lists them in.
PLANETS = (("pulse", "Planet 1: the quiet beacon"), ("compound", "Planet 2: the market world"),
           ("bridge", "Planet 3: the counting station"))


def _pulse_lines():
    words = [w.meaning for w in PULSE.words if w.kind != "frame"]
    return [
        "Every sign is a group of four marks. A group that starts with a short mark spells a number in binary, "
        "biggest place first.",
        "A group that starts with a long mark is a word: " + ", ".join(words) + ". One more sign ends every message.",
    ]


def _compound_lines():
    roots = [f"{code} is {meaning}" for code, (meaning, slot) in COMPONENTS.items() if slot == "root"]
    sizes = [f"{code} is {meaning}" for code, (meaning, slot) in COMPONENTS.items() if slot == "size"]
    return [
        "A sign is two parts: first what the thing is, then its size.",
        "Things: " + ", ".join(roots) + ". Sizes: " + ", ".join(sizes) + ".",
        "You could read signs you were never shown, because each part keeps its meaning wherever it appears.",
    ]


def _bridge_lines():
    markers = ", ".join(f"{letter} is {role}" for letter, role in MARKERS.items())
    return [
        "A message is a thing, then perhaps a small sign, then perhaps a number. Things come from planet 2 and "
        "numbers from planet 1.",
        "The small signs: " + markers + ". Plural adds the number that follows it, negate takes all of that thing "
        "away, and ask makes the station tell you how many there are without changing anything.",
    ]


# The farther worlds join the report only once their own contact is made, so it never gives them away early.
FAR = (("tally", "Planet 4: the tally moon", tally_truth, [
    "A number is one or two signs. The five signs stand for nothing, one, two, three and four.",
    "A place is worth five times the one before it, and the smallest place comes first, the other way "
    "round from planet 1.",
]), ("turning", "Planet 5: the turning world", turning_truth, [
    "A sign is two shapes and then a number. In front the three shapes name water, grain and fire.",
    "Behind, the same three shapes mean add, take away and set to exactly that many.",
]))


def _far_rows(state, scenes_total):
    rows = []
    for key, name, truth, learned in FAR:
        if not state.contact.get(key):
            continue
        entries = getattr(state, key + "_notebook").entries
        rows.append({"planet": key, "name": name, "learned": list(learned),
                     "transmissions": getattr(state, key + "_scenes_seen"), "transmissions_total": scenes_total[key],
                     "sent": len(getattr(state, key + "_spoken")), "written": len(entries),
                     "right": how_many(entries, list(entries), truth)})
    return rows


def _notebook_row(planet, notebook, truth, scenes_seen, scenes_total, spoken):
    written = len(notebook.entries)
    right = notebook.confirm(list(notebook.entries), truth=truth)
    return {"planet": planet, "transmissions": scenes_seen, "transmissions_total": scenes_total,
            "sent": len(spoken), "written": written, "right": right}


def build(state, achievements_view, scenes_total):
    """The report as plain data. `scenes_total` maps planet to its curriculum length; `achievements_view` is
    achievements.view(...). Returns None until contact with planets 2 and 3."""
    if not (state.contact.get("compound") and state.contact.get("bridge")):
        return None
    pulse_truth = state.notebook.truth

    def compound_truth(form):
        return (COMPONENTS.get(form) or (None,))[0]

    def bridge_truth(form):
        return MARKERS.get(form)

    rows = {
        "pulse": _notebook_row("pulse", state.notebook, pulse_truth, state.scenes_seen,
                               scenes_total["pulse"], state.spoken),
        "compound": _notebook_row("compound", state.compound_notebook, compound_truth, state.compound_scenes_seen,
                                  scenes_total["compound"], state.compound_spoken),
        "bridge": _notebook_row("bridge", state.bridge_notebook, bridge_truth, state.bridge_scenes_seen,
                                scenes_total["bridge"], state.bridge_spoken),
    }
    lines = {"pulse": _pulse_lines(), "compound": _compound_lines(), "bridge": _bridge_lines()}
    planets = [dict(rows[key], name=name, learned=lines[key]) for key, name in PLANETS]
    planets += _far_rows(state, scenes_total)
    earned = [a for a in achievements_view if a["earned"]]
    return {
        "planets": planets,
        "totals": {key: sum(row[key] for row in planets) for key in ("transmissions", "sent", "written", "right")},
        "achievements": [{"label": a["label"], "description": a["description"]} for a in earned],
        "achievements_total": len(achievements_view),
    }
