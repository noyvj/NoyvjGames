"""Lens Stack: stack lenses in the old telescope tube so the beam lands on the sensor. The rules module shared/workshop_core.py drives; no DOM, no
clock, no luck.

A board is {"slots": ["", "g", ...]}, one per place in the tube. The optics are optics.py."""

import levels
import optics

CHAPTERS = levels.CHAPTERS
THING, THINGS = "tube", "tubes"
REWARD_TITLE, REWARD_TITLE_ONE = "Telescopes", "New telescope working"
BEST_WORDS = "with the fewest lenses"

LABELS = {
    "first_solve": "First Light", "five_solves": "Five Clear Views", "one_chapter": "A Whole Rack", "half_way": "Halfway down the Tube",
    "all_solved": "Master of the Glass", "own_hands": "By Eye", "second_opinion": "Look Again", "best_one": "Thrifty Glass",
    "best_ten": "Light Bag", "best_all": "Not One Lens Extra", "every_chapter": "Every Rack Opened", "two_chapters": "Two Full Racks",
}
ABOUT = {
    "framing": "The observatory's old telescopes have lost their lenses. A lamp sends a beam down the tube; put lenses in the slots so that it "
               "lands where the sensor wants it. Every part is invented.",
    "how": [
        "Choose a lens from the tray, then tap a slot in the tube. Tap a filled slot to take its lens back.",
        "The two lines are the edges of the beam. A gathering lens bends a ray towards the middle line, more the farther out it is. A spreading "
        "lens bends it away. A wedge tips every ray up or down.",
        "Both rays must reach the sensor, on the right, inside its window. Some tubes also need the rays to meet at a point, or to arrive side by "
        "side. Black rings in the tube stop any ray outside their gap.",
        "The best result uses the fewest lenses.",
        "Keys: 1 to 5 choose a lens, left and right arrows move along the slots, U undoes, C clears, N goes to the next tube, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every tube is proved possible.",
               "Every tube is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Light a tube in every rack.", 4, _visited), ("two_chapters", "Light every tube in two racks.", 2, _full)]


def start(level):
    return {"slots": [""] * level["slots"]}


def solved(level, work):
    return optics.lands(level, work["slots"])


def move(level, work, request):
    slots, do, at = list(work["slots"]), request.get("do"), request.get("slot")
    if type(at) is not int or not 0 <= at < level["slots"]:
        return None, "There is no such slot."
    if do == "lift":
        if not slots[at]:
            return None, "That slot is empty."
        name = optics.LENSES[slots[at]][0]
        slots[at] = ""
        return {"slots": slots}, "The %s is back in the tray." % name
    kind = request.get("lens")
    if do != "place" or not isinstance(kind, str) or kind not in optics.LENSES:
        return None, "There is no such move."
    if slots[at] == kind:
        return None, "That lens is already there."
    slots[at] = kind
    if not optics.fits(level, slots):
        return None, "The tray has no more of that lens."
    return {"slots": slots}, "A %s goes into slot %d." % (optics.LENSES[kind][0], at + 1)


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"slots"} or not isinstance(data["slots"], list) or len(data["slots"]) != level["slots"]:
        return None
    slots = data["slots"]
    if not all(isinstance(k, str) and (k == "" or k in optics.LENSES) for k in slots) or not optics.fits(level, slots):
        return None
    return {"slots": list(slots)}


def score(level, work):
    return optics.used(work["slots"])


def par(level):
    return level["par"]


def score_words(level, work):
    return "%d lenses in the tube. The fewest that can do it is %d." % (optics.used(work["slots"]), level["par"])


def answer(level, work):
    return {"slots": list(level["answer"])}


def hint(level, work):
    slots, goal = work["slots"], level["answer"]
    wrong = [i for i, k in enumerate(slots) if k and k != goal[i]]
    at = wrong[0] if wrong else next((i for i, k in enumerate(goal) if slots[i] != k), 0)
    why = optics.trace(level, slots)[3]
    nudge = why or "Follow one ray from the left and watch where each lens sends it."
    name = optics.LENSES[goal[at]][0] if goal[at] else ""
    listed = ", ".join("slot %d: %s" % (i + 1, optics.LENSES[k][0]) for i, k in enumerate(goal) if k)
    return {"nudge": nudge, "hint": "Slot %d wants %s." % (at + 1, "a " + name if name else "no lens at all"), "answer": "One way: %s; leave the rest empty." % listed,
            "marks": {"slot": at, "lens": goal[at]}}


def status(level, work):
    if solved(level, work):
        return "The beam lands. The star comes into view."
    top, bottom, _, why = optics.trace(level, work["slots"])
    if why:
        return why
    return "The rays arrive at heights %s and %s." % (optics.height_words(top[-1]), optics.height_words(bottom[-1]))


def board(level, work, marks):
    slots = work["slots"]
    top, bottom, _, why = optics.trace(level, slots)
    tray = [{"kind": k, "name": optics.LENSES[k][0], "left": level["tray"][k] - slots.count(k), "all": level["tray"][k]}
            for k in sorted(level["tray"], key=list(optics.LENSES).index)]
    return {"slots": list(slots), "rays": [[float(v) for v in top], [float(v) for v in bottom]], "blocked": bool(why), "stops": level["stops"],
            "sensor": level["sensor"], "wall": optics.WALL, "tray": tray, "names": {k: v[0] for k, v in optics.LENSES.items()},
            "rules": [{"text": t, "state": "holds" if ok else "open"} for t, ok in optics.checks(level, slots)], "marks": marks}
