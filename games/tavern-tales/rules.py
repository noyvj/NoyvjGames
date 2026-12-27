"""Three Tellings: put a tavern story's events in order from several tellers with known habits. Rules module for shared/workshop_core.py; no DOM,
no clock, no luck. Every story and teller is made up.

A board is {"order": [event index for each place, first to last]}. The habits are telling.py."""

import levels
import telling

CHAPTERS = levels.CHAPTERS
THING, THINGS = "story", "stories"
REWARD_TITLE, REWARD_TITLE_ONE = "Stories set down", "New story for the book"

LABELS = {
    "first_solve": "First Telling", "five_solves": "Good Listener", "one_chapter": "A Whole Evening", "half_way": "Half the Book",
    "all_solved": "Keeper of Stories", "own_hands": "Heard It Straight", "second_opinion": "Second Opinion",
    "every_chapter": "Every Fireside", "two_chapters": "Two Evenings Told",
}
ABOUT = {
    "framing": "Everyone at the Lantern and Loaf remembers last week differently. Hedda wants it written down as it happened. Each teller has a habit you "
               "know about, and between them there is only one way it can have gone. All the people and stories are invented.",
    "how": [
        "The cards are what happened, in your order, first at the top.",
        "Tap a card to pick it up, then tap another place to move it there. The arrows move a card one place.",
        "Read each teller's habit, then their telling. A mark shows whether the telling fits your order.",
        "Every story has exactly one order that fits every teller.",
        "Keys: up and down move between cards, U undoes, C clears, N goes to the next story, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every story is proved to have exactly one order.",
               "Every story is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Set down a story in every chapter.", 4, _visited), ("two_chapters", "Finish every story in two chapters.", 2, _full_chapters)]


def start(level):
    return {"order": list(level["start"])}


def solved(level, work):
    return telling.consistent(level, work["order"])


def move(level, work, request):
    order = list(work["order"])
    card, to = request.get("card"), request.get("to")
    if request.get("do") != "shift":
        return None, "There is no such move."
    if type(card) is not int or card not in order:
        return None, "There is no such card."
    if type(to) is not int or not 0 <= to < len(order):
        return None, "There is no such place."
    if order.index(card) == to:
        return None, "That card is already there."
    order.remove(card)
    order.insert(to, card)
    return {"order": order}, "Moved to place %d." % (to + 1)


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"order"} or not isinstance(data["order"], list):
        return None
    order = data["order"]
    if len(order) != len(level["events"]) or not all(type(v) is int for v in order) or sorted(order) != list(range(len(order))):
        return None
    return {"order": list(order)}


def answer(level, work):
    return {"order": list(range(len(level["events"])))}


def status(level, work):
    total = len(level["tellers"])
    good = sum(telling.teller_holds(level, work["order"], i) for i in range(total))
    if good == total:
        return "Every telling fits. That is how it happened."
    return "%d of %d tellings fit your order." % (good, total)


def hint(level, work):
    order = work["order"]
    off = [i for i, t in enumerate(level["tellers"]) if not telling.teller_holds(level, order, i)]
    teller = off[0] if off else 0
    name = level["tellers"][teller]["name"]
    nudge = "%s's telling does not fit yet. Remember: %s %s" % (name, name, telling.habit_words(level, teller))
    place = next((i for i, v in enumerate(order) if v != i), 0)
    return {"nudge": nudge, "hint": "Place %d, counting from the first: %s." % (place + 1, level["events"][place]),
            "answer": " Then ".join("%s." % e for e in level["events"]), "marks": {"card": place, "place": place}}


def board(level, work, marks):
    order = work["order"]
    tellers = [{"name": t["name"], "habit": telling.habit_words(level, i), "told": list(t["told"]), "fits": telling.teller_holds(level, order, i)}
               for i, t in enumerate(level["tellers"])]
    return {"order": list(order), "events": list(level["events"]), "tellers": tellers, "marks": marks}
