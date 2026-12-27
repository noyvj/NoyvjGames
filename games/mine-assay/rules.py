"""Assay Bench: find the odd sample with a balance. The rules module shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"weighs": [[left, right], ...], "pans": [left, right], "named": sample or None}. Results are never stored: the balance in scales.py works
them out again the same way every time."""

import levels
import scales

CHAPTERS = levels.CHAPTERS
THING, THINGS = "tray", "trays"
REWARD_TITLE, REWARD_TITLE_ONE = "Assay stamps", "New stamp"
BEST_WORDS = "with the fewest weighings"
PANS = ("left", "right")

LABELS = {
    "first_solve": "First Assay", "five_solves": "Steady Balance", "one_chapter": "A Whole Shelf", "half_way": "Halfway Weighed",
    "all_solved": "Master Assayer", "own_hands": "Own Reckoning", "second_opinion": "Second Opinion", "best_one": "Nothing Spare",
    "best_ten": "Ten Sharp Trays", "best_all": "Never a Wasted Weighing",
}
ABOUT = {
    "framing": "The mine sends up samples, and one in each tray is not what it claims. Weigh them on the balance and say which. The mine is invented.",
    "how": [
        "Tap a sample to put it on the left pan, again for the right pan, again to take it off. Both pans must hold the same number.",
        "Press Weigh. The balance shows which pan goes down, or stays level.",
        "Switch to Name it and tap the odd sample once your weighings prove which one it is.",
        "The balance never helps by luck: it always gives the hardest result that could be true, so plan for every result.",
        "The best result uses the fewest weighings. Undo takes a weighing back.",
        "Keys: Enter acts, M switches to naming, W weighs, U undoes, C clears, N goes to the next tray, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: a tray can be weighed again as often as you like.",
               "No luck: every tray can always be finished within its weighings, proved by trying every split.", "Every tray is open from the start."],
}


def _total(level):
    return level["n"] + level["std"]


def _label(level, sample):
    return str(sample + 1) if sample < level["n"] else "S%d" % (sample - level["n"] + 1)


def _names(level, samples):
    return ", ".join(_label(level, s) for s in samples)


def _run(level, weighs):
    """([result of each weighing], the cases still possible)."""
    left_cases, results = scales.cases(level["n"], level["kind"]), []
    for left, right in weighs:
        result, left_cases = scales.weigh(left_cases, left, right, _total(level))
        results.append(result)
    return results, left_cases


def _suspects(left_cases):
    return sorted({s for s, _ in left_cases})


def start(level):
    return {"weighs": [], "pans": [[], []], "named": None}


def solved(level, work):
    return work["named"] is not None and _suspects(_run(level, work["weighs"])[1]) == [work["named"]] and len(work["weighs"]) <= level["limit"]


def score(level, work):
    return len(work["weighs"])


def par(level):
    return level["par"]


def score_words(level, work):
    return "%d weighing%s used. The fewest that always works is %d." % (len(work["weighs"]), "" if len(work["weighs"]) == 1 else "s", level["par"])


def move(level, work, request):
    what, sample = request.get("do"), request.get("sample")
    if what not in ("put", "weigh", "name"):
        return None, "There is no such move."
    if solved(level, work):
        return None, "This tray is assayed. Clear to weigh it again."
    pans = [list(p) for p in work["pans"]]
    if what == "weigh":
        if len(work["weighs"]) >= level["limit"]:
            return None, "No weighings are left. Undo or Clear to try another way."
        if not pans[0] or len(pans[0]) != len(pans[1]):
            return None, "Put the same number of samples on both pans."
        weighs = work["weighs"] + [[sorted(pans[0]), sorted(pans[1])]]
        result = _run(level, weighs)[0][-1]
        words = {1: "The left pan goes down.", -1: "The right pan goes down.", 0: "The pans stay level."}[result]
        return {"weighs": weighs, "pans": [[], []], "named": None}, words
    if type(sample) is not int or not 0 <= sample < _total(level):
        return None, "There is no such sample."
    if what == "put":
        if sample in pans[0]:
            pans[0].remove(sample)
            pans[1].append(sample)
            where = "on the right pan"
        elif sample in pans[1]:
            pans[1].remove(sample)
            where = "off the balance"
        else:
            pans[0].append(sample)
            where = "on the left pan"
        return {"weighs": work["weighs"], "pans": pans, "named": None}, "Sample %s %s." % (_label(level, sample), where)
    if sample >= level["n"]:
        return None, "A standard weight is true by definition."
    suspects = _suspects(_run(level, work["weighs"])[1])
    if len(suspects) > 1:
        return None, "The balance does not prove it yet: %d samples could still be the odd one." % len(suspects)
    if suspects != [sample]:
        return None, "Your weighings show that sample %s is true." % _label(level, sample)
    return {"weighs": work["weighs"], "pans": [[], []], "named": sample}, "Sample %s is the odd one." % _label(level, sample)


def _samples(value, level):
    ok = isinstance(value, list) and all(type(s) is int and 0 <= s < _total(level) for s in value) and len(set(value)) == len(value)
    return list(value) if ok else None


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"weighs", "pans", "named"}:
        return None
    weighs, pans, named = data["weighs"], data["pans"], data["named"]
    if not isinstance(weighs, list) or len(weighs) > level["limit"] or not isinstance(pans, list) or len(pans) != 2:
        return None
    out = []
    for pair in weighs:
        if not isinstance(pair, list) or len(pair) != 2:
            return None
        left, right = _samples(pair[0], level), _samples(pair[1], level)
        if not left or right is None or len(left) != len(right) or set(left) & set(right):
            return None
        out.append([left, right])
    on = [_samples(p, level) for p in pans]
    if None in on or set(on[0]) & set(on[1]):
        return None
    if named is not None and (type(named) is not int or _suspects(_run(level, out)[1]) != [named]):
        return None
    return {"weighs": out, "pans": on, "named": named}


def answer(level, work):
    weighs, left_cases = [], scales.cases(level["n"], level["kind"])
    while len(_suspects(left_cases)) > 1:
        left, right = scales.best_weighing(left_cases, _total(level))
        weighs.append([left, right])
        left_cases = scales.weigh(left_cases, left, right, _total(level))[1]
    return {"weighs": weighs, "pans": [[], []], "named": _suspects(left_cases)[0]}


def hint(level, work):
    left_cases = _run(level, work["weighs"])[1]
    suspects = _suspects(left_cases)
    if len(suspects) == 1:
        name = _label(level, suspects[0])
        return {"nudge": "Look at what each weighing has ruled out.", "hint": "Only one sample can still be odd: name it.",
                "answer": "Sample %s is the odd one." % name, "marks": {"name": suspects[0]}}
    need = scales.depth(scales.state_of(left_cases, _total(level)), _total(level))
    if len(work["weighs"]) + need > level["limit"]:
        return {"nudge": "From here the tray cannot be finished in the weighings left.", "hint": "Undo a weighing, or press Clear.",
                "answer": "Clear the tray and ask again for a way through.", "marks": {}}
    left, right = scales.best_weighing(left_cases, _total(level))
    return {"nudge": "%d samples could still be odd. Split them so no result leaves too many." % len(suspects),
            "hint": "Weigh %d against %d." % (len(left), len(right)),
            "answer": "Left pan: %s. Right pan: %s." % (_names(level, left), _names(level, right)), "marks": {"left": left, "right": right}}


def status(level, work):
    if solved(level, work):
        return "Assayed. Sample %s was the odd one." % _label(level, work["named"])
    left = level["limit"] - len(work["weighs"])
    suspects = len(_suspects(_run(level, work["weighs"])[1]))
    return "%d weighing%s left. %d sample%s could be the odd one." % (left, "" if left == 1 else "s", suspects, "" if suspects == 1 else "s")


def board(level, work, marks):
    results, left_cases = _run(level, work["weighs"])
    either, heavy, light, _ = scales.classes(left_cases, _total(level))
    samples = []
    for s in range(_total(level)):
        could = "standard" if s >= level["n"] else "either" if s in either else "heavy" if s in heavy else "light" if s in light else "true"
        samples.append({"label": _label(level, s), "could": could, "pan": next((PANS[i] for i in (0, 1) if s in work["pans"][i]), "")})
    history = [{"left": [_label(level, s) for s in left], "right": [_label(level, s) for s in right], "result": result}
               for (left, right), result in zip(work["weighs"], results)]
    return {"samples": samples, "history": history, "kind": level["kind"], "left": level["limit"] - len(work["weighs"]), "named": work["named"],
            "can_weigh": bool(work["pans"][0]) and len(work["pans"][0]) == len(work["pans"][1]) and len(work["weighs"]) < level["limit"],
            "done": solved(level, work), "marks": marks}
