"""The graph walker. Pure and deterministic: no randomness, no clock.

A story is {"first", "scenes": {id: scene}, "endings": {id: ending}}. A scene is made with scene(), a choice with pick(). A state is
{"scene", "stats", "flags", "seen", "ending"} and is always rebuilt from a list of choice numbers (walk), so a save only keeps those numbers.

A line is [speaker, text] or [speaker, text, "thread:flag"] (said only if that happened on the current path of that thread; "!thread:flag" only if
it did not).

`needs` on a choice is None, ["flag", name], ["min", stat, n] or ["max", stat, n]. It only ever asks about trust, fairness and this thread's flags, never
about the reservoir, so what happens in another thread can change what you are told but never what you may choose.
"""

START_STATS = {"reservoir": 31, "trust": 0, "fairness": 0}


def scene(sid, day, lines, choices, event=None, notes=(), card=None, facts=None):
    return {"id": sid, "day": day, "lines": [list(line) for line in lines], "choices": list(choices), "event": event, "notes": list(notes),
            "card": card, "facts": dict(facts or {})}


def pick(say, to, do=None, flag=None, needs=None, harms=None):
    """`say`: the button; `do`: {stat: change}; `harms`: the thread this choice makes things worse for."""
    return {"say": say, "to": to, "do": dict(do or {}), "flag": flag, "needs": needs, "harms": harms}


def make_story(first, scenes, endings):
    by_id = {}
    for one in scenes:
        if one["id"] in by_id:
            raise ValueError("two scenes share the id " + one["id"])
        by_id[one["id"]] = one
    return {"first": first, "scenes": by_id, "endings": dict(endings)}


def start(story):
    return {"scene": story["first"], "stats": dict(START_STATS), "flags": [], "seen": [story["first"]], "ending": None}


def holds(needs, state):
    if needs is None:
        return True
    if needs[0] == "flag":
        return needs[1] in state["flags"]
    if needs[0] == "min":
        return state["stats"][needs[1]] >= needs[2]
    if needs[0] == "max":
        return state["stats"][needs[1]] <= needs[2]
    raise ValueError("unknown need %r" % (needs,))


def open_choices(story, state):
    if state["ending"]:
        return []
    return [i for i, c in enumerate(story["scenes"][state["scene"]]["choices"]) if holds(c["needs"], state)]


def choose(story, state, index):
    """The state after picking choice `index`. The given state is never changed."""
    if index not in open_choices(story, state):
        raise ValueError("choice %r is not open" % (index,))
    choice = story["scenes"][state["scene"]]["choices"][index]
    new = {"scene": state["scene"], "stats": dict(state["stats"]), "flags": list(state["flags"]), "seen": list(state["seen"]), "ending": None}
    for stat, change in choice["do"].items():
        new["stats"][stat] += change
    if choice["flag"]:
        new["flags"] = sorted(set(new["flags"]) | {choice["flag"]})
    if choice["to"] in story["endings"]:
        new["ending"] = choice["to"]
    else:
        new["scene"] = choice["to"]
        new["seen"].append(choice["to"])
    return new


def said(line, carried):
    """Is this line said, given the set of "thread:flag" names carried from all four threads?"""
    if len(line) < 3:
        return True
    want = line[2]
    return want[1:] not in carried if want.startswith("!") else want in carried


def walk(story, choices):
    state = start(story)
    for index in choices:
        state = choose(story, state, index)
    return state
