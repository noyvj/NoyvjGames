"""Dish Track: plan the tower dish's turns, one a beat, so that it is pointing at the moving source on every listening beat. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"plan": "RRUH..."}, one letter a beat. The sky is dish.py."""

import dish
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "pass", "passes"
REWARD_TITLE, REWARD_TITLE_ONE = "Recordings", "New recording"
BEST_WORDS = "with the fewest motor turns"

LABELS = {
    "first_solve": "First Contact", "five_solves": "Five Clean Passes", "one_chapter": "A Whole Watch", "half_way": "Halfway across the Sky",
    "all_solved": "Keeper of the Dish", "own_hands": "Steady Hand", "second_opinion": "Second Sighting", "best_one": "Quiet Motor",
    "best_ten": "Cool Bearings", "best_all": "Not One Wasted Turn", "every_chapter": "Every Watch Kept", "two_chapters": "Two Full Watches",
}
ABOUT = {
    "framing": "The tower's dish follows voices across the sky: balloons, drifting beacons and slow lights with songs in them. Plan its turns so it "
               "is pointing the right way when each one speaks. All the sources are invented.",
    "how": [
        "Every beat the dish turns one step (left, right, up or down) or holds still, and then listens.",
        "The map shows where each source will be on every beat. A listening beat has a star: the dish must be on that source at that beat.",
        "The sky wraps round: left of north is north-west. Heights run from 1, low, to 4, high.",
        "Some nights the cable may only twist so far round, or a ridge hides part of the sky.",
        "Tap a finished beat to cut the plan back to before it. The best result uses the fewest turns of the motor.",
        "Keys: arrows turn the dish, S holds still, Backspace removes the last beat, U undoes, C clears, N goes to the next pass, H asks for a "
        "suggestion.",
    ],
    "pledge": ["Nothing is timed: a beat only passes when you choose a turn.", "Nothing is lost: undo and clear are free.",
               "No luck: every pass is proved possible.", "Every pass is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Catch a pass in every watch.", 4, _visited), ("two_chapters", "Catch every pass in two watches.", 2, _full)]


def start(level):
    return {"plan": ""}


def _catches(level, plan):
    """(how many listening beats are heard so far, how many are listening beats in all)."""
    steps = dish.path(level, plan) or []
    heard = sum(1 for i, s in enumerate(steps) if dish.wanted(level, i + 1) and dish.caught(level, s, i + 1))
    return heard, len(level["windows"])


def solved(level, work):
    heard, total = _catches(level, work["plan"])
    return len(work["plan"]) == dish.beats(level) and heard == total


def move(level, work, request):
    plan, do = work["plan"], request.get("do")
    if do == "cut":
        beat = request.get("beat")
        if type(beat) is not int or not 0 <= beat < len(plan):
            return None, "There is nothing to cut there."
        return {"plan": plan[:beat]}, "Back to beat %d." % (beat + 1)
    way = request.get("way")
    if do != "turn" or not isinstance(way, str) or len(way) != 1 or way not in dish.WAYS:
        return None, "There is no such move."
    if len(plan) >= dish.beats(level):
        return None, "The pass is over. Tap a beat to plan it again."
    steps = dish.path(level, plan)
    after = dish.step(level, steps[-1] if steps else dish.start_state(level), way)
    if isinstance(after, str):
        return None, after
    beat = len(plan) + 1
    words = "Beat %d: %s, now at %s." % (beat, dish.WAY_WORDS[way], dish.place(after))
    if dish.wanted(level, beat):
        words += " Heard!" if dish.caught(level, after, beat) else " Missed."
    return {"plan": plan + way}, words


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"plan"} or not isinstance(data["plan"], str) or len(data["plan"]) > dish.beats(level):
        return None
    return {"plan": data["plan"]} if dish.path(level, data["plan"]) is not None else None


def score(level, work):
    return dish.turns(work["plan"])


def par(level):
    return level["par"]


def score_words(level, work):
    return "%d motor turns so far. The fewest for this pass is %d." % (dish.turns(work["plan"]), level["par"])


def answer(level, work):
    return {"plan": level["answer"]}


def hint(level, work):
    plan = work["plan"]
    keep, full = len(plan), None
    while keep >= 0:
        full = dish.best(level, plan[:keep])
        if full is not None and dish.turns(full) <= level["par"]:
            break
        keep -= 1
    way = full[keep] if keep < len(full) else "H"
    nudge = ("Beat %d is where the plan stops being able to do its best." % (keep + 1) if keep < len(plan)
             else "Find the next star and count the steps it takes to get there.")
    listed = " ".join(dish.WAY_WORDS[w] for w in level["answer"])
    return {"nudge": nudge, "hint": "On beat %d, %s." % (keep + 1, dish.WAY_WORDS[way]), "answer": "Beat by beat: %s." % listed,
            "marks": {"beat": keep, "way": way}}


def status(level, work):
    heard, total = _catches(level, work["plan"])
    if solved(level, work):
        return "Every listening beat is heard."
    done, beats = len(work["plan"]), dish.beats(level)
    words = "%d of %d beats planned, %d of %d stars heard." % (done, beats, heard, total)
    if done == beats:
        words += " A star was missed: tap a beat to plan again."
    return words


def board(level, work, marks):
    plan = work["plan"]
    steps = dish.path(level, plan) or []
    here = steps[-1] if steps else dish.start_state(level)
    rows = []
    for i in range(dish.beats(level)):
        beat = i + 1
        which = level["windows"].get(str(beat))
        row = {"beat": beat, "sources": [list(t[i]) for t in level["tracks"]], "star": which, "way": plan[i] if i < len(plan) else "",
               "at": [steps[i][0], steps[i][1]] if i < len(steps) else None, "heard": None}
        if i < len(steps) and which is not None:
            row["heard"] = dish.caught(level, steps[i], beat)
        rows.append(row)
    return {"rows": rows, "dish": [here[0], here[1]], "twist": here[2], "cable": level.get("cable"), "ridge": level.get("ridge", []),
            "start": level["start"], "marks": marks, "names": list(dish.DIRECTIONS), "over": len(plan) >= dish.beats(level)}
