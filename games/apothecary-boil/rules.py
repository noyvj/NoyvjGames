"""Boil Down: choose heat steps that leave exactly the right number of ladles in the pot. Rules module for shared/workshop_core.py; no DOM, no clock
(nothing happens until you choose a step), no luck.

A board is {"done": [step index, ...]}; the amount in the pot is worked out again from the start. A level's fields are in tools/make_levels.py."""

import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "pot", "pots"
REWARD_TITLE, REWARD_TITLE_ONE = "Stoppered bottles", "New stoppered bottle"
BEST_WORDS = "in the fewest steps"
LONGEST = 40

LABELS = {
    "first_solve": "First Bottle", "five_solves": "Steady Flame", "one_chapter": "A Full Crate", "half_way": "Half the Cellar",
    "all_solved": "Keeper of the Flame", "own_hands": "By Eye", "second_opinion": "Second Opinion", "best_one": "No Wasted Heat",
    "best_ten": "Careful Stoker", "best_all": "Not a Twig Spare", "every_chapter": "Every Stove Lit", "halver": "Rolling Along",
}
ABOUT = {
    "framing": "The stock and syrups on the stove must end at an exact number of ladles. Choose the heat steps one by one: nothing boils until you say "
               "so. The brews are invented, and nothing here is food safety advice.",
    "how": [
        "The pot starts with some ladles. Each heat step changes that number. Reach the number on the card exactly.",
        "A pot may not go below the scorch line or above the rim, and a step that would do so cannot be chosen.",
        "Halving works only on an even number. Some steps can be used only a few times; some pots must not have the same step twice running.",
        "Undo takes back one step and Clear starts the pot again. A best result uses as few steps as any way can.",
        "Keys: U undoes, C clears, N goes to the next pot, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every pot is proved to reach its number.",
               "Every pot is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _halvers(workshop):
    return sum(1 for i in workshop.solved_ids if any(s["kind"] == "half" for s in workshop.by_id[i]["steps"]))


EXTRA = [("every_chapter", "Bottle a pot in every chapter.", 4, _visited), ("halver", "Bottle 5 pots that can be halved.", 5, _halvers)]


def change(step, amount):
    return amount // 2 if step["kind"] == "half" else amount - step["n"] if step["kind"] == "take" else amount + step["n"]


def refusal(level, done, amount, i):
    """Why step `i` cannot be chosen now, or "" when it can."""
    step = level["steps"][i]
    if step["uses"] is not None and done.count(i) >= step["uses"]:
        return "used up"
    if level["no_repeat"] and done and done[-1] == i:
        return "not twice running"
    if step["kind"] == "half" and amount % 2:
        return "needs an even number"
    after = change(step, amount)
    if after < level["floor"]:
        return "would scorch"
    if after > level["rim"]:
        return "would boil over"
    return ""


def replay(level, done):
    """The amount after each step, starting with the start; None if a step was not allowed."""
    amounts = [level["start"]]
    for at, i in enumerate(done):
        if refusal(level, done[:at], amounts[-1], i):
            return None
        amounts.append(change(level["steps"][i], amounts[-1]))
    return amounts


def shortest(level, done=()):
    """The fewest further steps from here to the target (a list of step indexes), or None if there is no way."""
    amounts = replay(level, list(done))
    if amounts is None:
        return None
    queue, seen, at = [(list(done), amounts[-1])], set(), 0
    while at < len(queue):
        path, amount = queue[at]
        at += 1
        if amount == level["target"] and path:
            return path[len(done):]
        if len(path) >= LONGEST:
            continue
        for i in range(len(level["steps"])):
            if refusal(level, path, amount, i):
                continue
            after = change(level["steps"][i], amount)
            used = tuple(path.count(j) + (j == i) if s["uses"] is not None else 0 for j, s in enumerate(level["steps"]))
            key = (after, used, i if level["no_repeat"] else None)
            if key not in seen:
                seen.add(key)
                queue.append((path + [i], after))
    return None


def start(level):
    return {"done": []}


def solved(level, work):
    amounts = replay(level, work["done"])
    return bool(work["done"]) and amounts is not None and amounts[-1] == level["target"]


def move(level, work, request):
    do, i = request.get("do"), request.get("step")
    if do != "heat" or type(i) is not int or not 0 <= i < len(level["steps"]):
        return None, "There is no such step."
    done = list(work["done"])
    if solved(level, work):
        return None, "The pot is just right. Undo or Clear to try another way."
    if len(done) >= LONGEST:
        return None, "That is a lot of steps. Undo or Clear to try again."
    amount = replay(level, done)[-1]
    why = refusal(level, done, amount, i)
    if why:
        return None, "%s: %s." % (level["steps"][i]["name"], why)
    return {"done": done + [i]}, "%s: %d to %d ladles." % (level["steps"][i]["name"], amount, change(level["steps"][i], amount))


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"done"} or not isinstance(data["done"], list) or len(data["done"]) > LONGEST:
        return None
    done = data["done"]
    if not all(type(i) is int and 0 <= i < len(level["steps"]) for i in done) or replay(level, done) is None:
        return None
    return {"done": list(done)}


def answer(level, work):
    return {"done": list(level["answer"])}


def score(level, work):
    return len(work["done"])


def par(level):
    return len(level["answer"])


def score_words(level, work):
    return "%d step%s taken. The shortest way takes %d." % (score(level, work), "" if score(level, work) == 1 else "s", par(level))


def status(level, work):
    amount = replay(level, work["done"])[-1]
    if solved(level, work):
        return "Exactly %d ladles. Stopper the bottle." % amount
    return "%d ladles in the pot; the card asks for %d." % (amount, level["target"])


def hint(level, work):
    done = work["done"]
    ahead = shortest(level, done)
    names = [s["name"] for s in level["steps"]]
    if ahead is None:
        return {"nudge": "This way cannot reach the number any more.", "hint": "Undo a step, or Clear the pot.",
                "answer": "From a clear pot: %s." % ", then ".join(names[i] for i in level["answer"]), "marks": {}}
    nudge = ("Think about the last step: what number could you be on just before %d?" % level["target"])
    return {"nudge": nudge, "hint": "Next, try %s." % names[ahead[0]],
            "answer": "From a clear pot: %s." % ", then ".join(names[i] for i in level["answer"]), "marks": {"step": ahead[0]}}


def step_words(step):
    change_words = "halves the pot" if step["kind"] == "half" else "%s %d" % ("\u2212" if step["kind"] == "take" else "+", step["n"])
    return change_words


def board(level, work, marks):
    done = work["done"]
    amounts = replay(level, done)
    steps = []
    for i, step in enumerate(level["steps"]):
        why = "just right" if solved(level, work) else refusal(level, done, amounts[-1], i)
        left = None if step["uses"] is None else step["uses"] - done.count(i)
        steps.append({"name": step["name"], "words": step_words(step), "left": left, "why": why})
    trail = [{"name": level["steps"][i]["name"], "amount": amounts[n + 1]} for n, i in enumerate(done)]
    return {"start": level["start"], "target": level["target"], "amount": amounts[-1], "rim": level["rim"], "floor": level["floor"],
            "no_repeat": level["no_repeat"], "steps": steps, "trail": trail, "marks": marks}
