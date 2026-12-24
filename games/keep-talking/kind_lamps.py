"""Signal Lamps: three lamps with different hoods, each showing a three-mark blink pattern, decoded to a three-digit lock code.

Panel: the hood and pattern of each lamp, left to right. Manual: the code book (pattern -> digit), which hood to read first, and a rule for when to read backwards.
The pattern is drawn as marks (S short, L long), never as sound or colour. Answer: three digits."""

import words

KIND = "lamps"
NAME = "Signal Lamps"
PATTERNS = tuple(a + b + c for a in "SL" for b in "SL" for c in "SL")
FLIPS = ("leftlong", "rightlong", "never")


def spoken(pattern):
    return ", ".join("long" if ch == "L" else "short" for ch in pattern)


def flipped(panel, manual):
    flip = manual["flip"]
    lamps = panel["lamps"]
    return (flip == "leftlong" and lamps[0]["marks"][0] == "L") or (flip == "rightlong" and lamps[-1]["marks"][0] == "L")


def solve(panel, manual):
    by_hood = {lamp["hood"]: lamp["marks"] for lamp in panel["lamps"]}
    digits = "".join(str(manual["book"][by_hood[h]]) for h in manual["order"])
    return [digits[::-1] if flipped(panel, manual) else digits]


def generate(rng):
    hoods = rng.shuffled(words.HOODS)
    marks = rng.sample(PATTERNS, 3)
    values = rng.shuffled(range(1, 9))
    panel = {"lamps": [{"hood": h, "marks": m} for h, m in zip(hoods, marks)]}
    manual = {"book": {p: values[i] for i, p in enumerate(PATTERNS)}, "order": rng.shuffled(words.HOODS), "flip": rng.choice(FLIPS)}
    return {"kind": KIND, "panel": panel, "manual": manual, "answer": solve(panel, manual)[0]}


def view_panel(m):
    return {"lamps": [dict(lamp) for lamp in m["panel"]["lamps"]]}


def order_text(order):
    return "Read the %s-hooded lamp first, then the %s, then the %s." % tuple(order)


def flip_text(flip):
    if flip == "never":
        return "Enter the digits in that order."
    side = "leftmost" if flip == "leftlong" else "rightmost"
    return "If the %s lamp's pattern starts with a long mark, enter the three digits backwards." % side


def view_manual(m):
    man = m["manual"]
    return [{"title": "Reading order", "lines": [order_text(man["order"]), flip_text(man["flip"])], "list": []},
            {"title": "Code book", "lines": ["Each pattern stands for one digit."],
             "list": ["%s = %d" % (spoken(p), man["book"][p]) for p in PATTERNS]}]


def entry(m):
    return {"type": "numbers", "label": "Which code opens the lock?", "slots": ["First digit", "Second digit", "Third digit"], "min": 1, "max": 8,
            "join": ""}


def answer_words(answer):
    return "Enter the code %s." % " ".join(answer)


def parts_right(answer, given):
    given = given or ""
    return sum(1 for x, y in zip(answer, given) if x == y), len(answer)


def questions(m, seat):
    if seat == "manual":
        out = []
        for i, lamp in enumerate(m["panel"]["lamps"]):
            side = ("left", "middle", "right")[i]
            out.append(("lamp%d" % i, "What is the %s lamp doing?" % side,
                        "The %s lamp has a %s hood and blinks %s." % (side, lamp["hood"], spoken(lamp["marks"]))))
        return out
    man = m["manual"]
    out = [("order", "In what order do I read the lamps?", order_text(man["order"])), ("flip", "Any catch at the end?", flip_text(man["flip"]))]
    for p in PATTERNS:
        out.append(("code_" + p, "What does %s mean?" % spoken(p), "%s is the digit %d." % (spoken(p).capitalize(), man["book"][p])))
    return out


def hints(m, seat, pair):
    man = m["manual"]
    lamps = m["panel"]["lamps"]
    nudge = "The hoods decide the order, not where the lamps stand."
    hint = "%s %s" % (order_text(man["order"]), flip_text(man["flip"]))
    if not pair:
        steps = ["The %s hood blinks %s: digit %d." % (h, spoken(lp["marks"]), man["book"][lp["marks"]])
                 for h in man["order"] for lp in lamps if lp["hood"] == h]
        if flipped(m["panel"], man):
            steps.append("The catch applies, so read them backwards.")
        return nudge, hint, steps + [answer_words(m["answer"])]
    if seat == "panel":
        return nudge, "Say each lamp's hood and pattern, left to right.", [
            "Your half: %s." % "; ".join("%s hood, %s" % (lp["hood"], spoken(lp["marks"])) for lp in lamps)]
    return nudge, hint, ["Your half: ask for each lamp's hood and pattern, look each pattern up, then order the digits by hood."]
