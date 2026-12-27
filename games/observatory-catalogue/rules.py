"""Night Plates: lay each night's plate over the first, then mark what has moved. The rules module shared/workshop_core.py drives; no DOM, no clock,
no luck.

A board is {"off": [[across, down] per night after the first, each stored as 0, 1 or 2 (1 is no slide)], "tags": [[night, row, column, letter]]}.
The plate logic is plates.py. Night numbers in the board and in moves count from 0."""

import levels
import plates

CHAPTERS = levels.CHAPTERS
THING, THINGS = "survey", "surveys"
REWARD_TITLE, REWARD_TITLE_ONE = "Catalogue entries", "New catalogue entry"
LETTERS = ("A", "B", "V")
LETTER_WORDS = {"A": "wanderer A", "B": "wanderer B", "V": "the flickering star"}

LABELS = {
    "first_solve": "First Entry", "five_solves": "Five Pages Filled", "one_chapter": "A Whole Section", "half_way": "Halfway through the Survey",
    "all_solved": "The Sky Catalogue", "own_hands": "Sharp Eyes", "second_opinion": "Second Pass",
    "every_chapter": "Every Section Begun", "two_chapters": "Two Full Sections",
}
ABOUT = {
    "framing": "The observer photographed the same patch of sky on several nights and never finished the catalogue. Slide the plates into line, "
               "then mark what moved. The sky here is invented.",
    "how": [
        "Night 1 is the reference. On each later night, slide the plate with the arrows until its dots sit on the rings of night 1.",
        "A wanderer is on every night, and moves the same step each night: the same number of squares across and down.",
        "A dot that shows on one night only is a flaw or a flash, not a wanderer. Every fixed star and wanderer is on every plate.",
        "A flickering star stays put but changes size.",
        "Choose a mark, then tap the dots: wanderer A or B on every night, the flickering star on at least one. Tap again to take a mark off.",
        "Each survey has exactly one right answer.",
        "Keys: 1 to 4 choose a night, W A S D slide the plate, arrows move on the plate, Q changes the mark, U undoes, C clears, N goes to the next "
        "survey, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every survey is proved to have exactly one answer.",
               "Every survey is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Finish a survey in every section.", 5, _visited), ("two_chapters", "Finish every survey in two sections.", 2, _full)]


def start(level):
    return {"off": [[1, 1] for _ in level["plates"][1:]], "tags": []}


def offsets(work):
    """The slides as the engine uses them, night 1 included."""
    return [(0, 0)] + [(a - 1, b - 1) for a, b in work["off"]]


def _dot(level, night, r, c):
    return any(x == c and y == r for x, y, _ in level["plates"][night])


def _marked(work, letter):
    return {(n, r, c) for n, r, c, mark in work["tags"] if mark == letter}


def solved(level, work):
    if offsets(work) != [tuple(o) for o in level["offs"]]:
        return False
    wanted = sorted(sorted((n, r, c) for n, (c, r) in enumerate(track)) for track in level["movers"])
    got = sorted(sorted(_marked(work, letter)) for letter in ("A", "B") if _marked(work, letter))
    if got != wanted:
        return False
    flick = _marked(work, "V")
    if level["flicker"] is None:
        return not flick
    c, r = level["flicker"]["at"]
    return bool(flick) and all(dot == (dot[0], r - level["offs"][dot[0]][1], c - level["offs"][dot[0]][0]) for dot in flick)


def move(level, work, request):
    nights, do, night = len(level["plates"]), request.get("do"), request.get("night")
    if type(night) is not int or not 0 <= night < nights:
        return None, "There is no such night."
    off = [list(o) for o in work["off"]]
    if do == "slide":
        step = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}.get(request.get("way") if isinstance(request.get("way"), str) else "")
        if step is None:
            return None, "There is no such move."
        if night == 0:
            return None, "Night 1 is the reference. It does not slide."
        a, b = off[night - 1][0] + step[0], off[night - 1][1] + step[1]
        if not (0 <= a <= 2 and 0 <= b <= 2):
            return None, "The plate only slides one square each way."
        off[night - 1] = [a, b]
        return {"off": off, "tags": [list(t) for t in work["tags"]]}, "Night %d slid %s." % (night + 1, request["way"])
    r, c, letter = request.get("r"), request.get("c"), request.get("as")
    if do != "tag" or type(r) is not int or type(c) is not int or not isinstance(letter, str) or letter not in LETTERS:
        return None, "There is no such move."
    if not _dot(level, night, r, c):
        return None, "There is no dot there."
    tags = [list(t) for t in work["tags"] if (t[0], t[1], t[2]) != (night, r, c)]
    if [night, r, c, letter] in work["tags"]:
        words = "Mark taken off."
    else:
        tags.append([night, r, c, letter])
        words = "Marked as %s." % LETTER_WORDS[letter]
    return {"off": off, "tags": sorted(tags)}, words


def clean(level, data):
    nights = len(level["plates"])
    if not isinstance(data, dict) or set(data) != {"off", "tags"}:
        return None
    off, tags = data["off"], data["tags"]
    if not isinstance(off, list) or len(off) != nights - 1 or not all(
            isinstance(o, list) and len(o) == 2 and all(type(v) is int and 0 <= v <= 2 for v in o) for o in off):
        return None
    if not isinstance(tags, list) or len(tags) > 49 * nights:
        return None
    seen = set()
    for t in tags:
        if not (isinstance(t, list) and len(t) == 4 and all(type(v) is int for v in t[:3]) and isinstance(t[3], str) and t[3] in LETTERS):
            return None
        if not 0 <= t[0] < nights or not _dot(level, t[0], t[1], t[2]) or tuple(t[:3]) in seen:
            return None
        seen.add(tuple(t[:3]))
    return {"off": [list(o) for o in off], "tags": sorted(list(t) for t in tags)}


def _flicker_dots(level):
    if level["flicker"] is None:
        return []
    c, r = level["flicker"]["at"]
    out = []
    for n, (dx, dy) in enumerate(level["offs"]):
        if _dot(level, n, r - dy, c - dx):
            out.append((n, r - dy, c - dx))
    return out


def answer(level, work):
    tags = [[n, r, c, "AB"[i]] for i, track in enumerate(level["movers"]) for n, (c, r) in enumerate(track)]
    tags += [[n, r, c, "V"] for n, r, c in _flicker_dots(level)]
    return {"off": [[o[0] + 1, o[1] + 1] for o in level["offs"][1:]], "tags": sorted(tags)}


def _slide_words(off):
    parts = []
    if off[0]:
        parts.append("one square %s" % ("right" if off[0] > 0 else "left"))
    if off[1]:
        parts.append("one square %s" % ("down" if off[1] > 0 else "up"))
    return " and ".join(parts) or "no slide at all"


def _step_words(level, track):
    """A wanderer's nightly step as it is in the sky. `track` is plate positions, so each night's slide is added back."""
    across, down = (track[1][k] + level["offs"][1][k] - track[0][k] - level["offs"][0][k] for k in (0, 1))
    parts = []
    if across:
        parts.append("%d %s" % (abs(across), "right" if across > 0 else "left"))
    if down:
        parts.append("%d %s" % (abs(down), "down" if down > 0 else "up"))
    return " and ".join(parts) or "nowhere"


def _next_mark(level, work):
    """(night, row, column, letter) still to be marked, following the letters already used; or None."""
    used = []
    for i, track in enumerate(level["movers"]):
        dots = [(n, r, c) for n, (c, r) in enumerate(track)]
        counts = {letter: len(_marked(work, letter) & set(dots)) for letter in ("A", "B") if letter not in used}
        letter = max(counts, key=lambda k: (counts[k], -ord(k)))
        used.append(letter)
        for dot in dots:
            if dot not in _marked(work, letter):
                return dot + (letter,)
    flick = _flicker_dots(level)
    if flick and not _marked(work, "V") & set(flick):
        return flick[0] + ("V",)
    return None


def hint(level, work):
    now = offsets(work)
    wrong = next((n for n, off in enumerate(level["offs"]) if now[n] != tuple(off)), None)
    listed = "; ".join("night %d: %s" % (n + 1, _slide_words(off)) for n, off in enumerate(level["offs"]) if n)
    moved = "; ".join("wanderer %s steps %s each night in the sky, from row %d, column %d on night 1" % (
        "AB"[i], _step_words(level, t), t[0][1] + 1, t[0][0] + 1) for i, t in enumerate(level["movers"]))
    full = "Slides from no slide: %s. Then %s." % (listed, moved)
    if wrong is not None:
        return {"nudge": "Night %d is not lined up with night 1 yet." % (wrong + 1),
                "hint": "Night %d wants %s from the start position." % (wrong + 1, _slide_words(level["offs"][wrong])), "answer": full,
                "marks": {"night": wrong}}
    wanted = {(n, r, c) for n, r, c, _ in answer(level, work)["tags"]}
    stray = next((t for t in work["tags"] if (t[0], t[1], t[2]) not in wanted), None)
    if stray:
        return {"nudge": "A mark on night %d does not belong there." % (stray[0] + 1),
                "hint": "Take the mark off row %d, column %d on night %d." % (stray[1] + 1, stray[2] + 1, stray[0] + 1), "answer": full,
                "marks": {"night": stray[0], "r": stray[1], "c": stray[2]}}
    mark = _next_mark(level, work) or (0, 0, 0, "A")
    return {"nudge": "The plates line up. Look for a dot with no ring round it, or one that changes.",
            "hint": "On night %d, %s is at row %d, column %d." % (mark[0] + 1, LETTER_WORDS[mark[3]], mark[1] + 1, mark[2] + 1), "answer": full,
            "marks": {"night": mark[0], "r": mark[1], "c": mark[2]}}


def status(level, work):
    if solved(level, work):
        return "The entry is complete."
    now = offsets(work)
    counts = ", ".join("night %d: %d" % (n + 1, plates.lined_up(level["plates"], n, now[n])) for n in range(1, len(level["plates"])))
    return "Night 1 has %d dots. Of them, sitting on a dot: %s." % (len(level["plates"][0]), counts)


def board(level, work, marks):
    return {"size": plates.SIZE, "plates": level["plates"], "offs": [list(o) for o in offsets(work)], "tags": [list(t) for t in work["tags"]],
            "wanderers": len(level["movers"]), "flicker": level["flicker"] is not None, "marks": marks}
