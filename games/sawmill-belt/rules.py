"""Sorting Belt: throw switches so every log drops into the right bin, using as few lever pulls as you can. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"switches": [0 or 1...], "sent": logs delivered, "pulls": levers pulled}. The yard and the solver are yard.py."""

import levels
import yard

CHAPTERS = levels.CHAPTERS
THING, THINGS = "shift", "shifts"
REWARD_TITLE, REWARD_TITLE_ONE = "Deliveries", "New delivery"
BEST_WORDS = "with the fewest lever pulls"
WOODS = {"oak": ("Oak", "O", "●"), "pine": ("Pine", "P", "▲"), "birch": ("Birch", "B", "■"), "yew": ("Yew", "Y", "◆")}
SWITCHES = "ABCDEFG"
MOST_PULLS = 999

LABELS = {
    "first_solve": "First Delivery", "five_solves": "Belt Hand", "one_chapter": "A Full Week", "half_way": "Halfway down the Yard",
    "all_solved": "Yard Master", "own_hands": "Levers by Heart", "second_opinion": "Second Opinion", "best_one": "Light Touch",
    "best_ten": "Ten Smooth Shifts", "best_all": "Not a Pull Wasted",
}
ABOUT = {
    "framing": "Logs wait at the top of the sawmill's belt, and each bin takes one kind of wood. Set the switches, send the logs down and fill the "
               "delivery. The sawmill and its belt are invented.",
    "how": [
        "The next log is the first in the line. The dashed path shows where it would go now.",
        "Pull a lever to throw its switches. One lever may throw several at once.",
        "Send the log when its path ends at a bin of its own wood. It will not leave for the wrong bin.",
        "A switch marked with a loop is sprung: it throws itself after a log passes it.",
        "A shift is finished when every log is in. The fewest pulls is the best.",
        "Keys: 1 to 7 pull levers, S sends the log, U undoes, C clears, N goes to the next shift, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed: the belt only moves when you send a log.", "Nothing is lost: undo and clear are free.",
               "No luck: every shift is proved finishable from every position by a solver.", "Every shift is open from the start."],
}


def start(level):
    return {"switches": list(level["start"]), "sent": 0, "pulls": 0}


def solved(level, work):
    return work["sent"] == len(level["queue"])


def score(level, work):
    return work["pulls"]


def par(level):
    return level["par"]


def score_words(level, work):
    return "%d pull%s so far; the fewest possible is %d." % (work["pulls"], "" if work["pulls"] == 1 else "s", level["par"])


def lever_name(level, i):
    return "lever %d (switch%s %s)" % (i + 1, "" if len(level["levers"][i]) == 1 else "es",
                                       " and ".join(SWITCHES[n] for n in level["levers"][i]))


def move(level, work, request):
    what = request.get("do")
    if what not in ("pull", "send"):
        return None, "There is no such move."
    if solved(level, work):
        return None, "Every log is in. Clear to run the shift again."
    if what == "pull":
        i = request.get("lever")
        if type(i) is not int or not 0 <= i < len(level["levers"]):
            return None, "There is no such lever."
        new = {"switches": yard.pull(level, work["switches"], i), "sent": work["sent"], "pulls": min(work["pulls"] + 1, MOST_PULLS)}
        return new, "Pulled %s." % lever_name(level, i)
    switches, bin_ = yard.send(level, work["switches"], work["sent"])
    wood = WOODS[level["queue"][work["sent"]]][0]
    if switches is None:
        return None, "That bin takes %s, and the next log is %s." % (WOODS[level["bins"][bin_]][0].lower(), wood.lower())
    return {"switches": switches, "sent": work["sent"] + 1, "pulls": work["pulls"]}, "%s log delivered." % wood


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"switches", "sent", "pulls"}:
        return None
    s = data["switches"]
    if not isinstance(s, list) or len(s) != len(level["start"]) or not all(type(v) is int and v in (0, 1) for v in s):
        return None
    if type(data["sent"]) is not int or not 0 <= data["sent"] <= len(level["queue"]):
        return None
    if type(data["pulls"]) is not int or not 0 <= data["pulls"] <= MOST_PULLS:
        return None
    return {"switches": list(s), "sent": data["sent"], "pulls": data["pulls"]}


def _run(level, work, actions):
    for a in actions:
        request = {"do": "send"} if a == "send" else {"do": "pull", "lever": a}
        work = move(level, work, request)[0]
    return work


def answer(level, work):
    path = yard.solve(level, work["switches"], work["sent"])
    if path is None:
        work, path = start(level), yard.solve(level, level["start"])
    return _run(level, work, path)


def _say(level, actions):
    out, i = [], 0
    while i < len(actions):
        if actions[i] == "send":
            n = 1
            while i + n < len(actions) and actions[i + n] == "send":
                n += 1
            out.append("send %d log%s" % (n, "" if n == 1 else "s"))
            i += n
        else:
            out.append("pull %d" % (actions[i] + 1))
            i += 1
    return ", ".join(out)


def hint(level, work):
    path = yard.solve(level, work["switches"], work["sent"])
    if not path:
        return {"nudge": "This position has no way on.", "hint": "Undo, or clear the shift.", "answer": "Clear the shift and start again.", "marks": {}}
    wood = WOODS[level["queue"][work["sent"]]][0].lower()
    first = path[0]
    return {"nudge": "The next log is %s. Find the %s bins and see which switches stand in the way. Look ahead at the logs behind it too." % (wood, wood),
            "hint": "Send this log as things are." if first == "send" else "Pull %s." % lever_name(level, first),
            "answer": "From here: %s." % _say(level, path),
            "marks": {"send": True} if first == "send" else {"lever": first}}


def status(level, work):
    if solved(level, work):
        return "Every log is in its bin, with %d pull%s." % (work["pulls"], "" if work["pulls"] == 1 else "s")
    _, bin_ = yard.route(level, work["switches"])
    wood, target = level["queue"][work["sent"]], level["bins"][bin_]
    return "%d of %d logs delivered. The next is %s; its path now ends at %s %s bin." % (
        work["sent"], len(level["queue"]), WOODS[wood][0].lower(), "an" if target[0] == "o" else "a", WOODS[target][0].lower())


def _wood(kind):
    name, letter, glyph = WOODS[kind]
    return {"id": kind, "name": name, "letter": letter, "glyph": glyph}


def board(level, work, marks):
    passed, bin_ = yard.route(level, work["switches"])
    return {"depth": level["depth"], "switches": list(work["switches"]), "springs": list(level["springs"]),
            "bins": [_wood(k) for k in level["bins"]], "queue": [_wood(k) for k in level["queue"]], "sent": work["sent"],
            "levers": [{"id": i, "switches": [SWITCHES[n] for n in wired]} for i, wired in enumerate(level["levers"])],
            "route": [] if solved(level, work) else passed, "goes": None if solved(level, work) else bin_, "marks": marks}
