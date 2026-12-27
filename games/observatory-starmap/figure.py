"""The geometry and the rules of one figure. No DOM. A star is [row, column, kind]; a line is a list of star numbers that starts at the lamp star."""

KINDS = ("round", "diamond", "three-point")
COLOURS = ("white", "blue", "gold")


def name_of(kind):
    return "%s %s star" % (KINDS[kind], COLOURS[kind])


def hop(a, b):
    """The length of a line in squares: the larger of the steps across and the steps down."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def _side(a, b, c):
    v = (b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1])
    return (v > 0) - (v < 0)


def _on(a, b, c):
    """c lies on the straight line between a and b."""
    return _side(a, b, c) == 0 and min(a[0], b[0]) <= c[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= c[1] <= max(a[1], b[1])


def meet(a, b, c, d):
    """The lines a-b and c-d cross or touch anywhere."""
    if _side(a, b, c) * _side(a, b, d) < 0 and _side(c, d, a) * _side(c, d, b) < 0:
        return True
    return _on(a, b, c) or _on(a, b, d) or _on(c, d, a) or _on(c, d, b)


def clean_hop(stars, line, star, closing=False):
    """The line from the end of `line` to `star` passes through no star and meets no earlier line."""
    a, b = stars[line[-1]], stars[star]
    if any(i not in (line[-1], star) and _on(a, b, s) for i, s in enumerate(stars)):
        return False
    segments = len(line) - 1
    for i in range(segments):
        c, d = stars[line[i]], stars[line[i + 1]]
        if i == segments - 1:                         # the line just drawn shares this end: only an overlap is wrong
            if _on(c, d, b) or _on(a, b, c):
                return False
        elif closing and i == 0:                      # the first line shares the lamp star
            if _on(c, d, a) or _on(a, b, d):
                return False
        elif meet(a, b, c, d):
            return False
    return True


def refusal(level, line, star):
    """Why `star` cannot be joined next, or "" when it can."""
    stars = level["stars"]
    if len(line) >= level["count"]:
        return "The figure has its %d stars. Take one back first." % level["count"]
    if star in line:
        return "That star is already on the line."
    want = level["pattern"][len(line) % len(level["pattern"])]
    if stars[star][2] != want:
        return "The next star must be a %s." % name_of(want)
    length = hop(stars[line[-1]], stars[star])
    if length > level["reach"]:
        return "Too far: the ruler reaches %d squares." % level["reach"]
    if level.get("rising") and len(line) > 1:
        before = hop(stars[line[-2]], stars[line[-1]])
        if length < before:
            return "This line must be at least %d squares long, no shorter than the one before." % before
    if not clean_hop(stars, line, star):
        return "That line would cross or touch another line or star."
    return ""


def closes(level, line):
    stars = level["stars"]
    return hop(stars[line[-1]], stars[line[0]]) <= level["reach"] and clean_hop(stars, line, line[0], closing=True)


def complete(level, line):
    if len(line) != level["count"] or any(s not in line for s in level.get("ringed", ())):
        return False
    end = level.get("end")
    if end is not None and line[-1] != end:
        return False
    return not level.get("closed") or closes(level, line)


def solutions(level, limit=2):
    """Every finished figure, up to `limit`."""
    out, line = [], [level["start"]]

    def walk():
        if len(line) == level["count"]:
            if complete(level, line):
                out.append(list(line))
            return
        for star in range(len(level["stars"])):
            if len(out) >= limit:
                return
            if not refusal(level, line, star):
                line.append(star)
                walk()
                line.pop()

    walk()
    return out
