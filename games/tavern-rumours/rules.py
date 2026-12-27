"""Who Started It: find who set each rumour going from who talks to whom and what people had heard by closing. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck. Every person and rumour is made up.

A board is {"starts": [person index or null, one per rumour]}. The spreading is spread.py."""

import levels
import spread

CHAPTERS = levels.CHAPTERS
THING, THINGS = "night", "nights"
REWARD_TITLE, REWARD_TITLE_ONE = "Settled rumours", "New rumour settled"

LABELS = {
    "first_solve": "Case Closed", "five_solves": "Ear to the Ground", "one_chapter": "A Quiet Week", "half_way": "Half the Gossip",
    "all_solved": "Nothing Gets Past", "own_hands": "Worked It Out", "second_opinion": "Second Opinion",
    "every_chapter": "Every Sort of Talk", "two_chapters": "Two Weeks Settled",
}
ABOUT = {
    "framing": "Somebody started each of these stories, and Hedda would like a word. You know who talks to whom and what a few people had heard by closing. "
               "Everyone here and every rumour is invented, and nobody is in real trouble.",
    "how": [
        "Tap a rumour, then tap the person you think started it. Tap that person again with nothing chosen to take it back.",
        "A line means two people tell each other. An arrow means only one tells the other.",
        "Each hour everyone who has just heard something tells their listeners. A slow talker waits an extra hour. A quiet one never passes anything on.",
        "People keep the first thing they hear. If two arrive in the same hour, the rumour higher in the list sticks. A starter keeps their own.",
        "The map shows how your choices would spread. Once every rumour is placed, each clue is marked.",
        "Keys: 1 to 3 choose a rumour, U undoes, C clears, N goes to the next night, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every night is proved to have exactly one answer.",
               "Every night is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Settle a night in every chapter.", 4, _visited), ("two_chapters", "Finish every night in two chapters.", 2, _full_chapters)]


def start(level):
    return {"starts": [None] * len(level["rumours"])}


def solved(level, work):
    return spread.fits(level, work["starts"])


def move(level, work, request):
    starts, do, rumour = list(work["starts"]), request.get("do"), request.get("rumour")
    if type(rumour) is not int or not 0 <= rumour < len(starts):
        return None, "There is no such rumour."
    if do == "lift":
        if starts[rumour] is None:
            return None, "That rumour has nobody yet."
        starts[rumour] = None
        return {"starts": starts}, "Taken back."
    if do != "put":
        return None, "There is no such move."
    person = request.get("person")
    if type(person) is not int or not 0 <= person < len(level["people"]):
        return None, "There is no such person."
    if starts[rumour] == person:
        return None, "That is already who you chose."
    if person in starts:
        starts[starts.index(person)] = starts[rumour]
    starts[rumour] = person
    return {"starts": starts}, "%s set going by %s." % (level["rumours"][rumour].capitalize(), level["people"][person]["name"])


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"starts"} or not isinstance(data["starts"], list) or len(data["starts"]) != len(level["rumours"]):
        return None
    starts = data["starts"]
    if not all(v is None or (type(v) is int and 0 <= v < len(level["people"])) for v in starts):
        return None
    used = [v for v in starts if v is not None]
    return {"starts": list(starts)} if len(used) == len(set(used)) else None


def answer(level, work):
    return {"starts": list(level["home"])}


def status(level, work):
    starts = work["starts"]
    if solved(level, work):
        return "Every clue fits. You know who started what."
    placed = sum(v is not None for v in starts)
    line = "%d of %d rumours placed." % (placed, len(starts))
    if placed == len(starts):
        heard = spread.spread(level, starts)
        broken = sum(not spread.keeps(heard, c) for c in level["clues"])
        line += " %d clue%s broken." % (broken, " is" if broken == 1 else "s are")
    return line


def hint(level, work):
    goal, starts, people = level["home"], work["starts"], level["people"]
    wrong = [r for r in range(len(goal)) if starts[r] is not None and starts[r] != goal[r]]
    if wrong:
        rumour, nudge = wrong[0], "%s did not start with %s." % (level["rumours"][wrong[0]].capitalize(), people[starts[wrong[0]]]["name"])
    else:
        rumour = next((r for r in range(len(goal)) if starts[r] is None), 0)
        heard = spread.spread(level, goal)
        clue = next((c for c in level["clues"] if heard[c[1]] and heard[c[1]][0] == rumour), level["clues"][0])
        nudge = "Trace this one backwards: %s" % spread.words(level, clue)
    return {"nudge": nudge, "hint": "%s started with %s." % (level["rumours"][rumour].capitalize(), people[goal[rumour]]["name"]),
            "answer": " ".join("%s: %s." % (level["rumours"][r].capitalize(), people[p]["name"]) for r, p in enumerate(goal)),
            "marks": {"person": goal[rumour], "rumour": rumour}}


def board(level, work, marks):
    starts = work["starts"]
    heard = spread.spread(level, starts)
    complete = None not in starts
    clues = [{"words": spread.words(level, c), "state": ("kept" if spread.keeps(heard, c) else "broken") if complete else "open"} for c in level["clues"]]
    pairs = {(a, b) for a, b in level["talks"]}
    links = [[a, b, (b, a) in pairs] for a, b in level["talks"] if a < b or (b, a) not in pairs]
    return {"people": [dict(p) for p in level["people"]], "links": links, "rumours": list(level["rumours"]), "starts": list(starts), "heard": heard,
            "clues": clues, "marks": marks}
