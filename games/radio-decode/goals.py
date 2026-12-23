"""Radio Decode -- the three-goals strip: the first three goals not yet done, from a fixed list, in any order, each with a bar. Every goal is a number the
player can see (messages decoded, decoders found, bands cleared), so listening always counts toward something. Pure functions of the filed messages."""

import messages
import toolkit


def _band(index):
    return lambda f: messages.band_count(f["filed"], index)


def _open_goal(index):
    before = messages.BANDS[index - 1]["name"]
    return ("open%d" % (index + 1), "Open %s" % messages.BANDS[index]["name"], "Decode %d messages of %s" % (messages.OPEN_AT, before), _band(index - 1), messages.OPEN_AT)


def _done_goal(index):
    name = messages.BANDS[index]["name"]
    total = len(messages.BANDS[index]["messages"])
    return ("band%d" % (index + 1), "Finish %s" % name, "Decode all %d messages of the band" % total, _band(index), total)


# (id, label, description, have(facts), need): the order is the order they come up in.
GOALS = (
    ("first", "First signal", "Decode your first message", lambda f: len(f["filed"]), 1),
    _open_goal(1),
    ("tools-3", "Three decoders", "File messages with three decoders", lambda f: f["decoders"], 3),
    ("ten", "Ten heard", "Decode 10 messages", lambda f: len(f["filed"]), 10),
    _open_goal(2),
    _done_goal(0),
    _open_goal(3),
    _done_goal(1),
    ("sharp", "Sharp ear", "Decode 10 messages with no wrong File", lambda f: f["sharp"], 10),
    _open_goal(4),
    ("twenty-five", "Twenty-five heard", "Decode 25 messages", lambda f: len(f["filed"]), 25),
    _done_goal(2),
    ("tools-all", "A full toolkit", "File a message with every decoder", lambda f: f["decoders"], len(toolkit.IDS)),
    _done_goal(3),
    _done_goal(4),
    ("all", "Every message", "Decode all %d messages" % messages.TOTAL, lambda f: len(f["filed"]), messages.TOTAL),
)
GOAL_IDS = tuple(g[0] for g in GOALS)


def all_goals(facts):
    out = []
    for gid, label, description, have, need in GOALS:
        n = min(have(facts), need)
        out.append({"id": gid, "label": label, "description": description, "have": n, "need": need, "done": n >= need})
    return out


def next_goals(facts, count=3):
    return [g for g in all_goals(facts) if not g["done"]][:count]
