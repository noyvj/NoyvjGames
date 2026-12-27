"""Scrap Crucible: split a bin of odd scrap between the crucibles so every pour weighs exactly right and its metals sit inside their marks. Rules module
for shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"in": [0 for the bin, or the crucible 1, 2 for each scrap]}. A scrap is never cut: it goes in whole or stays in the bin. A level's fields are in
tools/make_levels.py."""

import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "order", "orders"
REWARD_TITLE, REWARD_TITLE_ONE = "Ingot shelf", "New ingot on the shelf"
BEST_WORDS = "with the fewest pieces of scrap"

LABELS = {
    "first_solve": "First Pour", "five_solves": "Steady Ladle", "one_chapter": "A Full Mould Rack", "half_way": "Half the Bin",
    "all_solved": "Master of the Melt", "own_hands": "By the Scales", "second_opinion": "Second Opinion", "best_one": "Nothing to Spare",
    "best_ten": "Thrifty Founder", "best_all": "Every Scrap Weighed", "every_chapter": "Every Alloy", "two_pots": "Two Fires",
}
ABOUT = {
    "framing": "Old iron, bent spoons and broken bells wait in the scrap bin. Each order asks for a pour of an exact weight with so much of each metal. "
               "A scrap goes in whole, and only once.",
    "how": [
        "Choose a crucible, then tap scraps to put them in. Tap a scrap in the chosen crucible to take it out again.",
        "A crucible is right when it weighs exactly what the order asks and every metal is inside its marks.",
        "With two crucibles, the same scrap cannot be in both, so share the bin with care. A crucible cannot hold more than its order.",
        "Leftover scrap is fine. A best result uses as few pieces as any way can.",
        "Keys: A and B choose a crucible, U undoes, C clears, N goes to the next order, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed: the melt waits for you.", "Nothing is lost: scrap can always come back out.",
               "No luck: every order is proved to be fillable.", "Every order is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _two(workshop):
    return sum(1 for i in workshop.solved_ids if len(workshop.by_id[i]["pots"]) > 1)


EXTRA = [("every_chapter", "Fill an order in every chapter.", 4, _visited), ("two_pots", "Fill 4 orders that need two crucibles.", 4, _two)]


def weight(scrap):
    return sum(scrap["m"])


def totals(level, where, pot):
    """The amount of each metal in one crucible."""
    return [sum(s["m"][k] for s, at in zip(level["scraps"], where) if at == pot + 1) for k in range(len(level["metals"]))]


def pot_right(level, where, p):
    pot, have = level["pots"][p], totals(level, where, p)
    return sum(have) == pot["w"] and all(lo <= have[k] <= hi for k, (lo, hi) in enumerate(pot["want"]))


def solutions(level, limit=10 ** 9):
    """Every way to fill every crucible (lists of crucible numbers, 0 for the bin), up to `limit` of them."""
    scraps, pots, out = level["scraps"], level["pots"], []
    where = [0] * len(scraps)
    held = [0] * len(pots)
    rest = [0] * (len(scraps) + 1)
    for i in range(len(scraps) - 1, -1, -1):
        rest[i] = rest[i + 1] + weight(scraps[i])

    def go(i):
        if len(out) >= limit or sum(p["w"] for p in pots) - sum(held) > rest[i]:
            return
        if i == len(scraps):
            if all(pot_right(level, where, p) for p in range(len(pots))):
                out.append(list(where))
            return
        for p in range(len(pots)):
            if held[p] + weight(scraps[i]) <= pots[p]["w"]:
                where[i], held[p] = p + 1, held[p] + weight(scraps[i])
                go(i + 1)
                where[i], held[p] = 0, held[p] - weight(scraps[i])
        go(i + 1)

    go(0)
    return out


def used(where):
    return sum(1 for at in where if at)


def start(level):
    return {"in": [0] * len(level["scraps"])}


def solved(level, work):
    return all(pot_right(level, work["in"], p) for p in range(len(level["pots"])))


def move(level, work, request):
    do, i, p = request.get("do"), request.get("scrap"), request.get("pot")
    if do != "put" or type(i) is not int or not 0 <= i < len(level["scraps"]) or type(p) is not int or not 0 <= p <= len(level["pots"]):
        return None, "There is nothing to move there."
    where = list(work["in"])
    scrap = level["scraps"][i]
    if where[i] == p:
        return None, "The %s is already there." % scrap["name"].lower()
    if p and sum(totals(level, where, p - 1)) + weight(scrap) > level["pots"][p - 1]["w"]:
        return None, "The %s would overfill %s." % (scrap["name"].lower(), level["pots"][p - 1]["name"])
    where[i] = p
    place = "into %s" % level["pots"][p - 1]["name"] if p else "back to the bin"
    return {"in": where}, "%s %s." % (scrap["name"], place)


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"in"} or not isinstance(data["in"], list) or len(data["in"]) != len(level["scraps"]):
        return None
    where = data["in"]
    if not all(type(at) is int and 0 <= at <= len(level["pots"]) for at in where):
        return None
    if any(sum(totals(level, where, p)) > pot["w"] for p, pot in enumerate(level["pots"])):
        return None
    return {"in": list(where)}


def answer(level, work):
    return {"in": list(level["answer"])}


def score(level, work):
    return used(work["in"])


def par(level):
    return used(level["answer"])


def score_words(level, work):
    n = score(level, work)
    return "%d piece%s of scrap in use. The thriftiest way uses %d." % (n, "" if n == 1 else "s", par(level))


def status(level, work):
    if solved(level, work):
        return "The pour is right. Tap the mould."
    words = []
    for p, pot in enumerate(level["pots"]):
        have = totals(level, work["in"], p)
        words.append("%s: %s" % (pot["name"], "right" if pot_right(level, work["in"], p) else "%d of %d by weight" % (sum(have), pot["w"])))
    return "; ".join(words) + "."


def _plan(level, where):
    parts = []
    for p, pot in enumerate(level["pots"]):
        parts.append("%s: %s" % (pot["name"], ", ".join(s["name"].lower() for s, at in zip(level["scraps"], where) if at == p + 1)))
    return ". ".join(parts) + "."


def hint(level, work):
    where = work["in"]
    best = min(solutions(level), key=lambda s: (sum(1 for a, b in zip(s, where) if a != b and b), used(s)))
    heavy = max(range(len(level["scraps"])), key=lambda i: (best[i] > 0, weight(level["scraps"][i])))
    nudge = "Start with the metal that is hardest to get: few scraps carry it, so they decide the rest."
    wrong = [i for i in range(len(where)) if where[i] and where[i] != best[i]]
    missing = [i for i in range(len(where)) if best[i] and where[i] != best[i]]
    marks = {}
    if wrong:
        i = wrong[0]
        words = "Take the %s out of %s." % (level["scraps"][i]["name"].lower(), level["pots"][where[i] - 1]["name"])
        marks = {"scrap": i}
    elif missing:
        i = heavy if heavy in missing else missing[0]
        words = "The %s belongs in %s." % (level["scraps"][i]["name"].lower(), level["pots"][best[i] - 1]["name"])
        marks = {"scrap": i, "pot": best[i] - 1}
    else:
        words = "Every crucible is right."
    return {"nudge": nudge, "hint": words, "answer": _plan(level, level["answer"]), "marks": marks}


def board(level, work, marks):
    where = work["in"]
    pots = []
    for p, pot in enumerate(level["pots"]):
        have = totals(level, where, p)
        metals = [{"name": m, "have": have[k], "lo": pot["want"][k][0], "hi": pot["want"][k][1],
                   "ok": pot["want"][k][0] <= have[k] <= pot["want"][k][1]} for k, m in enumerate(level["metals"])]
        pots.append({"name": pot["name"], "w": pot["w"], "have": sum(have), "metals": metals, "right": pot_right(level, where, p)})
    scraps = [{"name": s["name"], "weight": weight(s), "parts": [[m, s["m"][k]] for k, m in enumerate(level["metals"]) if s["m"][k]], "in": where[i] - 1}
              for i, s in enumerate(level["scraps"])]
    return {"pots": pots, "scraps": scraps, "marks": marks}
