"""Circuit Bench: lay wire and sensor contacts between pegs so every lamp, motor and bell behaves as the job says. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"placed": {edge name: part}}. The electrics are in circuit.py."""

import circuit
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "board", "boards"
REWARD_TITLE, REWARD_TITLE_ONE = "Made gadgets", "Working gadget"
BEST_WORDS = "with as few parts as the bench plan"

LABELS = {
    "first_solve": "First Spark", "five_solves": "Bench Hand", "one_chapter": "A Full Drawer", "half_way": "Half the Shelf",
    "all_solved": "Master Wirer", "own_hands": "By Eye", "second_opinion": "Second Opinion", "best_one": "Neat Work",
    "best_ten": "Ten Neat Boards", "best_all": "Nothing Spare",
}
PART_NAMES = {
    "wire": "Wire", "make-button": "Push switch (closes when pressed)", "break-button": "Stop switch (opens when pressed)",
    "make-dark": "Dark sensor (closes when dark)", "break-dark": "Daylight sensor (opens when dark)",
    "make-warm": "Warm sensor (closes when warm)", "break-warm": "Cool sensor (opens when warm)",
    "make-wet": "Rain sensor (closes when wet)", "break-wet": "Dry sensor (opens when wet)",
}
ABOUT = {
    "framing": "A workbench with a battery, a few parts and a pile of wire. Join them on the pegs so each gadget does its job. The workshop is invented.",
    "how": [
        "Pegs are joined by placing wire or a sensor contact between two neighbours. Pick a part, then tap a gap. Tap your part again to take it back.",
        "A part works only when one end reaches + and the other reaches -, through wire and closed contacts. Parts one after another share too little to work.",
        "Contacts with the same letter follow the same sensor. A plain contact closes when its sensor is on; a slashed one opens.",
        "If + reaches - through wire alone, that setting is a short circuit and the board is not finished. Nothing is damaged.",
        "A motor turns forward when the end with the dot is on +, and backward when it is on -.",
        "Try the sensor buttons under the board to see what your circuit does.",
    ],
    "pledge": ["Nothing is timed.", "Nothing burns: a short circuit is only a warning.", "No luck: every board has a working plan.", "Every board is open from the start."],
}
WORDS = {"on": "on", "off": "off", "fwd": "forward", "back": "backward"}


def _pack(placed):
    return {"placed": {edge: placed[edge] for edge in sorted(placed)}}


def start(level):
    return {"placed": {}}


def solved(level, work):
    return circuit.meets(level, work["placed"])


def score(level, work):
    return len(work["placed"])


def par(level):
    return len(level["solution"])


def score_words(level, work):
    return "%d part%s placed. The bench plan uses %d." % (len(work["placed"]), "" if len(work["placed"]) == 1 else "s", par(level))


def fixed_edges(level):
    return {level["battery"]["edge"]: "battery", **{d["edge"]: "device" for d in level["devices"]}, **{e: "blocked" for e in level["blocked"]}}


def left(level, placed, part):
    return level["tray"].get(part, 0) - sum(1 for p in placed.values() if p == part)


def move(level, work, request):
    edge, do = request.get("edge"), request.get("do")
    if not isinstance(edge, str) or edge not in circuit.edges(level["w"], level["h"]) or edge in fixed_edges(level):
        return None, "There is no free gap there."
    placed = dict(work["placed"])
    if do == "take":
        if edge not in placed:
            return None, "Nothing of yours is in that gap."
        part = placed.pop(edge)
        return _pack(placed), "%s taken back." % PART_NAMES[part].split(" (")[0]
    part = request.get("part")
    if do != "place" or not isinstance(part, str) or part not in level["tray"]:
        return None, "There is no such move."
    if edge in placed:
        return None, "That gap is taken. Tap it with nothing new to take it back."
    if left(level, placed, part) <= 0:
        return None, "You have no more of that part. Take one back first."
    placed[edge] = part
    return _pack(placed), "%s placed." % PART_NAMES[part].split(" (")[0]


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"placed"} or not isinstance(data["placed"], dict):
        return None
    free = set(circuit.edges(level["w"], level["h"])) - set(fixed_edges(level))
    placed = data["placed"]
    if any(edge not in free or not isinstance(part, str) or part not in level["tray"] for edge, part in placed.items()):
        return None
    if any(left(level, placed, part) < 0 for part in level["tray"]):
        return None
    return _pack(placed)


def answer(level, work):
    return _pack(level["solution"])


def _at(edge):
    (r, c), (s, d) = circuit.pins(edge)
    return "between row %d, peg %d and row %d, peg %d" % (r + 1, c + 1, s + 1, d + 1)


def _when(on):
    return "with nothing switched on" if not on else "when it is " + " and ".join(circuit.SENSORS[s] for s in on)


def _first_wrong(level, placed):
    for i, (on, short, states) in enumerate(circuit.results(level, placed)):
        if short:
            return "There is a short circuit %s." % _when(on)
        for device, state in zip(level["devices"], states):
            if state != device["want"][i]:
                return "%s, the %s should be %s." % (_when(on).capitalize(), device["name"].lower(), WORDS[device["want"][i]])
    return "Everything already behaves."


def hint(level, work):
    placed, plan = work["placed"], level["solution"]
    whole = "The bench plan: " + "; ".join("%s %s" % (PART_NAMES[part].split(" (")[0].lower(), _at(edge)) for edge, part in sorted(plan.items())) + "."
    wrong = sorted(e for e, p in placed.items() if plan.get(e) != p)
    missing = sorted(e for e in plan if placed.get(e) != plan[e])
    if solved(level, work):
        return {"nudge": "Everything behaves.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    if wrong:
        edge, words = wrong[0], "In the bench plan, the part %s does not belong. Take it back." % _at(wrong[0])
    else:
        edge = missing[0]
        words = "In the bench plan, a %s goes %s." % (PART_NAMES[plan[edge]].split(" (")[0].lower(), _at(edge))
    return {"nudge": _first_wrong(level, placed), "hint": words, "answer": whole, "marks": {"edges": [edge]}}


def status(level, work):
    rows = circuit.results(level, work["placed"])
    shorts = sum(1 for _, short, _ in rows if short)
    good = sum(1 for i, (_, short, states) in enumerate(rows) if not short and states == [d["want"][i] for d in level["devices"]])
    if shorts:
        return "Short circuit in %d of %d settings." % (shorts, len(rows))
    return "%d of %d sensor setting%s behave%s as asked." % (good, len(rows), "" if len(rows) == 1 else "s", "s" if good == 1 else "")


def board(level, work, marks):
    placed = work["placed"]
    combos = [{"on": list(on), "short": short, "states": states, "want": [d["want"][i] for d in level["devices"]]}
              for i, (on, short, states) in enumerate(circuit.results(level, placed))]
    fixed = level["battery"]
    ends = circuit.pins(fixed["edge"])
    return {
        "w": level["w"], "h": level["h"], "edges": circuit.edges(level["w"], level["h"]), "placed": dict(placed), "blocked": list(level["blocked"]),
        "battery": {"edge": fixed["edge"], "plus": list(ends[fixed["plus"]]), "minus": list(ends[1 - fixed["plus"]])},
        "devices": [{"kind": d["kind"], "name": d["name"], "edge": d["edge"], "dot": list(circuit.pins(d["edge"])[d["mark"]])} for d in level["devices"]],
        "sensors": [{"id": s, "letter": circuit.LETTERS[s], "word": circuit.SENSORS[s]} for s in level["sensors"]],
        "combos": combos,
        "tray": [{"part": p, "name": PART_NAMES[p], "left": left(level, placed, p), "total": n} for p, n in sorted(level["tray"].items(), key=lambda item: (item[0] != "wire", item[0]))],
        "done": solved(level, work), "marks": marks}
