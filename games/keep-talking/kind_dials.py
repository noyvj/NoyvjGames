"""Pressure Dials: three dials with eight positions, set to numbers worked out from a sheet.

Panel: the plate shape, how many rivets it has, and where each needle sits now. Manual: for each plate shape, one instruction per dial. Answer: three digits 0-7,
comma-joined."""

import words

KIND = "dials"
NAME = "Pressure Dials"
ORD = ("left", "middle", "right")
MARKS = 8


def apply(rule, dial, panel):
    what, arg = rule[0], rule[1] if len(rule) > 1 else 0
    needles = panel["needles"]
    if what == "set":
        return arg % MARKS
    if what == "plus_rivets":
        return (needles[dial] + panel["rivets"]) % MARKS
    if what == "plus":
        return (needles[dial] + arg) % MARKS
    if what == "minus":
        return (needles[dial] - arg) % MARKS
    if what == "opposite":
        return (needles[dial] + MARKS // 2) % MARKS
    if what == "copy":
        return needles[arg] % MARKS
    if what == "double_rivets":
        return (panel["rivets"] * 2) % MARKS
    raise ValueError("unknown rule")


def rule_text(rule, dial):
    what, arg = rule[0], rule[1] if len(rule) > 1 else 0
    if what == "set":
        return "set to %d" % (arg % MARKS)
    if what == "plus_rivets":
        return "turn forward one mark for every rivet"
    if what == "plus":
        return "turn forward %d" % arg
    if what == "minus":
        return "turn back %d" % arg
    if what == "opposite":
        return "turn to the opposite mark"
    if what == "copy":
        return "set to where the %s needle is now" % ORD[arg]
    return "set to twice the number of rivets"


def _rule(rng, dial):
    what = rng.choice(("set", "plus_rivets", "plus", "minus", "opposite", "copy", "double_rivets"))
    if what == "set":
        return ["set", rng.below(MARKS)]
    if what in ("plus", "minus"):
        return [what, rng.randint(1, 3)]
    if what == "copy":
        return ["copy", rng.choice([d for d in range(3) if d != dial])]
    return [what]


def solve(panel, manual):
    rules = manual["table"].get(panel["plate"])
    return [",".join(str(apply(r, d, panel)) for d, r in enumerate(rules))] if rules else []


def generate(rng):
    while True:
        panel = {"plate": rng.choice(words.DIAL_PLATES), "rivets": rng.randint(1, 4), "needles": [rng.below(MARKS) for _ in range(3)]}
        manual = {"table": {p: [_rule(rng, d) for d in range(3)] for p in words.DIAL_PLATES}}
        answer = solve(panel, manual)[0]
        if answer != ",".join(str(n) for n in panel["needles"]):
            return {"kind": KIND, "panel": panel, "manual": manual, "answer": answer}


def view_panel(m):
    return dict(m["panel"], needles=list(m["panel"]["needles"]))


def view_manual(m):
    pages = [{"title": "Dial sheet", "lines": ["Each dial has marks 0 to 7, going round clockwise; after 7 comes 0 again. "
                                                "\"Now\" means before you touch anything. Find the plate on the panel."], "list": []}]
    for plate in words.DIAL_PLATES:
        pages.append({"title": "{%s} plate" % plate, "lines": [],
                      "list": ["%s dial: %s." % (ORD[d].capitalize(), rule_text(r, d)) for d, r in enumerate(m["manual"]["table"][plate])]})
    return pages


def entry(m):
    return {"type": "numbers", "label": "Set the three dials to what?", "slots": ["Left dial", "Middle dial", "Right dial"], "min": 0, "max": MARKS - 1}


def answer_words(answer):
    return "Set the dials to %s." % words.joined(answer.split(","))


def parts_right(answer, given):
    a, b = answer.split(","), (given or "").split(",")
    return sum(1 for x, y in zip(a, b) if x == y), len(a)


def questions(m, seat):
    if seat == "manual":
        p = m["panel"]
        out = [("plate", "What shape is on the plate?", "A {%s}, stamped deep." % p["plate"]),
               ("rivets", "How many rivets are on the plate?", "%d rivet%s. I counted twice." % (p["rivets"], "" if p["rivets"] == 1 else "s"))]
        out += [("needle%d" % d, "Where is the %s needle?" % ORD[d], "The %s needle points at %d." % (ORD[d], p["needles"][d])) for d in range(3)]
        return out
    out = []
    for plate in words.DIAL_PLATES:
        rules = m["manual"]["table"][plate]
        out.append(("plate_" + plate, "What does the sheet say for the %s plate?" % words.name(plate),
                    "For the {%s} plate. %s" % (plate, " ".join("%s: %s." % (ORD[d].capitalize(), rule_text(r, d)) for d, r in enumerate(rules)))))
    return out


def hints(m, seat, pair):
    p = m["panel"]
    rules = m["manual"]["table"][p["plate"]]
    nudge = "Settle which plate it is first. Only that row of the sheet matters."
    hint = "Work the dials one at a time, always from where the needles are now, not where you have turned them to."
    steps = ["%s dial: %s, which gives %s." % (ORD[d].capitalize(), rule_text(r, d), m["answer"].split(",")[d]) for d, r in enumerate(rules)]
    if not pair:
        return nudge, hint, steps + [answer_words(m["answer"])]
    if seat == "panel":
        return nudge, hint, ["Your half: a {%s} plate, %d rivets, needles at %s." % (p["plate"], p["rivets"], words.joined(p["needles"]))]
    return nudge, hint, ["Your half: ask for the plate shape, then read that shape's three lines. Ask for the rivets and needles those lines need."]
