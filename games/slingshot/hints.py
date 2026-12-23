"""Slingshot -- the suggestion ladder: three rungs that open ONLY when the player presses the button (the first rung asks "Would you like a suggestion?").

  1 Nudge   which body's pull matters and roughly when the first burn belongs, in words (no numbers beyond a rounded time)
  2 Hint    the first burn of the stored reference plan, as a ghost diamond on the chart and in words (when, which way, how hard)
  3 Answer  the whole reference plan as a ghost (burns, closest-approach burns, the path it flies) with a "Use it" button that puts it in the plan

Free, on request, never touches a medal or an achievement. The reference plan stays inside the engine until a rung shows part of it: before the first
press and after the plan changes nothing of it is in the view (tests/test_hints_goals.py checks). Nothing here reads a clock or a random source.
"""

import bodies

# a nudge names the time to the nearest ten hours, ten minutes, two days or five days (by the unit name and the size of one step)
ROUND_BY_NAME = {("hour", 0.1): 10.0, ("minute", 1.0): 10.0, ("day", 0.25): 2.0, ("day", 1.0): 5.0}


def heading_words(head):
    h = ((head + 180.0) % 360.0) - 180.0
    if abs(h) < 0.05:
        return "straight ahead"
    if abs(abs(h) - 180.0) < 0.05:
        return "straight back"
    if abs(h - 90.0) < 0.05:
        return "to the left"
    if abs(h + 90.0) < 0.05:
        return "to the right"
    return "%.1f degrees %s of straight ahead" % (abs(h), "left" if h > 0 else "right")


def _time_words(unit_info, step, rounded=False):
    name, per, digits = unit_info
    v = step * per
    if rounded:
        r = ROUND_BY_NAME.get((name, per), 1.0)
        v = round(v / r) * r
        return "%s %d" % (name, int(round(v)))
    text = ("%.*f" % (digits, v)).rstrip("0").rstrip(".") if digits else "%d" % round(v)
    return "%s %s" % (name, text)


def first_burn(ref):
    """The reference plan's first burn (the earliest by step)."""
    return sorted(ref["burns"], key=lambda b: b["t"])[0]


def nudge(m, unit_info):
    """Rung 1: whose pull matters and about when the first burn belongs. Rounded, so it points without giving the number."""
    goal = m["goal"]
    ref = m["ref"]
    b = first_burn(ref)
    name = bodies.label(goal["body"]) if goal.get("body") else None
    bits = []
    if goal.get("after"):
        bits.append("The pull that matters is %s's: pass it first, then the goal is within reach." % bodies.label(goal["after"]))
    elif name:
        bits.append("The pull that matters is %s's." % name)
    direction = "forwards" if abs(b["head"]) < 90.0 else "backwards"
    bits.append("The first burn belongs around %s, and it pushes %s along Wren's own path." % (_time_words(unit_info, b["t"], rounded=True), direction))
    if goal["kind"] == "capture" and ref.get("pass"):
        bits.append("Staying takes a closest-approach burn that slows Wren down at %s." % (name or "the goal"))
    if len(ref["burns"]) > 1:
        bits.append("The plan has %d burns, so a small one later fixes the aim." % len(ref["burns"]))
    return " ".join(bits)


def detail(m, unit_info, x, y):
    """Rung 2: the first burn in words, and where it happens on the chart (x, y in km, for the ghost diamond)."""
    b = first_burn(m["ref"])
    return ("The first burn is %.3f km/s, %s, at %s%s. The ghost diamond on the chart marks where Wren is then." % (
        b["dv"], heading_words(b["head"]), _time_words(unit_info, b["t"]),
        {"time": "", "peri": " or the nearest point of its path after that", "apo": " or the farthest point of its path after that"}[b.get("at", "time")]))


def answer_text(m, unit_info, bodies_label):
    """Rung 3: every burn and closest-approach burn of the reference plan, one line each."""
    lines = []
    for i, b in enumerate(sorted(m["ref"]["burns"], key=lambda b: b["t"])):
        where = {"time": "", "peri": ", at the nearest point of the path", "apo": ", at the farthest point of the path"}[b.get("at", "time")]
        lines.append("Burn %d at %s%s: %.3f km/s, %s." % (i + 1, _time_words(unit_info, b["t"]), where, b["dv"], heading_words(b["head"])))
    for body, dv in sorted(m["ref"].get("pass", {}).items()):
        lines.append("Closest-approach burn at %s: %+.3f km/s." % (bodies_label(body), dv))
    return " ".join(lines)
