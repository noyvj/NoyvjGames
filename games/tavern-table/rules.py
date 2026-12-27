"""Keeper's Table: a small two-player game against a keeper who never slips. Every position you are dealt can be won. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"you": [[at, n], ...]}: your turns so far. The keeper's answers follow from them (play.py)."""

import levels
import play

CHAPTERS = levels.CHAPTERS
THING, THINGS = "game", "games"
REWARD_TITLE, REWARD_TITLE_ONE = "Keeper's chalk marks", "New chalk mark"
BEST_WORDS = "in the fewest turns"

LABELS = {
    "first_solve": "First Round", "five_solves": "Worth a Rematch", "one_chapter": "A Table Won", "half_way": "Halfway Up the Slate",
    "all_solved": "Champion of the Table", "own_hands": "Own Cunning", "second_opinion": "Second Opinion",
    "best_one": "Neatly Done", "best_ten": "No Wasted Turns", "best_all": "Not a Turn to Spare",
    "every_chapter": "Every Game Tried", "two_chapters": "Two Games Mastered",
}
ABOUT = {
    "framing": "Hedda the keeper will play anyone for the honour of a chalk mark on the slate. Hedda never makes a mistake, and Hedda always plays the same "
               "way, so every game you are dealt can be won by thinking. The games are played for nothing at all.",
    "how": [
        "You always move first. Then the keeper answers.",
        "Coasters: take from one row only. Tapping a coaster takes it and every coaster after it in that row.",
        "Skittles: knock one skittle, or two that stand side by side. Choose which with the two buttons, then tap the left one.",
        "Whoever takes the last one wins, except where the game says the last one is sour: then whoever takes it loses.",
        "If the keeper gets the better of you, Undo takes back a turn, or Clear starts the game again.",
        "Keys: 1 and 2 choose one skittle or two, U undoes, C clears, N goes to the next game, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every game is proved winnable, and the keeper never changes style.",
               "Every game is open from the start."],
}

_SOLVERS = {}


def solver(level):
    if level["id"] not in _SOLVERS or _SOLVERS[level["id"]].level is not level:
        _SOLVERS[level["id"]] = play.Solver(level)
    return _SOLVERS[level["id"]]


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Win a game in every chapter.", 4, _visited), ("two_chapters", "Win every game in two chapters.", 2, _full_chapters)]


def rule_line(level):
    if level["kind"] == "pins":
        base = "Knock down one skittle, or two side by side."
    elif level.get("takes"):
        nums = [str(n) for n in level["takes"]]
        base = "Take %s from one row." % (", ".join(nums[:-1]) + " or " + nums[-1])
    else:
        base = "Take as many as you like from one row."
    return base + (" The last one is sour: whoever takes it loses." if level.get("sour") else " Whoever takes the last one wins.")


def describe(level, move):
    at, n = move
    if level["kind"] == "pins":
        row, offset = 0, 0
        while at >= offset + level["rows"][row]:
            offset += level["rows"][row]
            row += 1
        where = "skittle %d" % (at - offset + 1) if n == 1 else "skittles %d and %d" % (at - offset + 1, at - offset + 2)
        return where + (" on shelf %d" % (row + 1) if len(level["rows"]) > 1 else "")
    return "%d from row %d" % (n, at + 1) if len(level["rows"]) > 1 else str(n)


def start(level):
    return {"you": []}


def solved(level, work):
    played = solver(level).replay(work["you"])
    return bool(played) and played[2] == "won"


def score(level, work):
    return len(work["you"])


def par(level):
    return level["par"]


def score_words(level, work):
    return "Turns taken: %d. The quickest win takes %d." % (len(work["you"]), level["par"])


def move(level, work, request):
    at, n = request.get("at"), request.get("n")
    if request.get("do") != "take" or type(at) is not int or type(n) is not int:
        return None, "There is no such move."
    played = solver(level).replay(work["you"])
    if played[2] != "yours":
        return None, "This game is over. Undo a turn, or Clear to play again."
    yours = work["you"] + [[at, n]]
    after = solver(level).replay(yours)
    if after is None:
        return None, "That is not a move this game allows."
    state, log, result = after
    verb = "knock down" if level["kind"] == "pins" else "take"
    words = "You %s %s." % (verb, describe(level, (at, n)))
    if log[-1][0] == "keeper":
        words += " The keeper %ss %s." % (verb.replace("knock down", "knock"), describe(level, log[-1][1]))
        words = words.replace("knocks skittle", "knocks down skittle")
    if result == "won":
        words += " You win."
    elif result == "lost":
        words += " The keeper wins this one. Undo takes a turn back."
    return {"you": yours}, words


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"you"} or not isinstance(data["you"], list) or len(data["you"]) > 60:
        return None
    for pair in data["you"]:
        if not isinstance(pair, list) or len(pair) != 2 or not all(type(v) is int for v in pair):
            return None
    return {"you": [list(p) for p in data["you"]]} if solver(level).replay(data["you"]) is not None else None


def answer(level, work):
    return {"you": [list(m) for m in solver(level).winning_line()]}


def status(level, work):
    result = solver(level).replay(work["you"])[2]
    return {"yours": "Your turn.", "won": "You win the game. A chalk mark goes on the slate.", "lost": "The keeper wins this one. Undo or Clear."}[result]


def hint(level, work):
    keeper = solver(level)
    state, _, result = keeper.replay(work["you"])
    line = keeper.winning_line()
    full = "From a clear table: %s." % ", then ".join(describe(level, m) for m in line)
    best = keeper.best_move(state) if result == "yours" else None
    if best is None:
        word = "From here the keeper can always answer you. Undo a turn, or Clear and start again."
        return {"nudge": word, "hint": "Clear, then begin with: %s." % describe(level, line[0]), "answer": full, "marks": {}}
    return {"nudge": level["nudge"], "hint": "A good turn now: %s." % describe(level, best), "answer": full, "marks": {"at": best[0], "n": best[1]}}


def board(level, work, marks):
    state, log, result = solver(level).replay(work["you"])
    pins = level["kind"] == "pins"
    rows = [list(row) if pins else row for row in state]
    said = ["%s: %s." % ("You" if who == "you" else "Keeper", describe(level, m)) for who, m in log]
    return {"kind": level["kind"], "rows": rows, "dealt": list(level["rows"]), "takes": list(level["takes"]) if level.get("takes") else None,
            "sour": bool(level.get("sour")), "result": result, "rule": rule_line(level), "log": said, "marks": marks}
