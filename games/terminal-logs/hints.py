"""The hint ladder: the next command on the shortest way to the next ending not yet seen (then to the next file not yet read), told in three steps:
where to look, what matters, the exact command. If the way goes back before a choice, the step is a rewind."""

import endings
import plan
import scripts
import shell
from fs import DOORS

FILES = shell.FILES
ORDER = ("logbook", "burn", "captain", "standing-order", "seal")     # the longest story first; the short sealed one last


def next_step(history, world, read_ever, endings_seen):
    """("do", command) or ("rewind", n) or None when there is nothing left."""
    targets = [("end", e) for e in ORDER if e not in endings_seen]
    if not targets:
        targets = [("file", p) for p in FILES if p not in read_ever]
    if not targets:
        return None

    def steps_for(at, target):
        kind, key = target
        return plan.ending_plan(at, key) if kind == "end" else plan.plan(at, [("read", key)])

    if not world.ending:
        for target in targets:
            try:
                steps = steps_for(world, target)
            except plan.Conflict:
                continue
            if steps:
                return ("do", steps[0])
    for n in range(len(history) - 1, -1, -1):
        earlier = shell.replay(history[:n])[0]
        for target in targets:
            try:
                steps_for(earlier, target)
            except plan.Conflict:
                continue
            return ("rewind", n)
    return None


def describe(step, history, level):
    """{key, nudge, hint, answer, command, rewind} for a step."""
    out = {"key": "", "nudge": "", "hint": "", "answer": "", "command": "", "rewind": None}
    if step is None:
        out.update(key="done", nudge="There is nothing left to find.", hint="Every ending is in the book and every file is read.", answer="Nothing to do.")
        return out
    kind, value = step
    if kind == "rewind":
        out.update(key="rewind %d" % value, rewind=value, nudge="The way on goes back before a choice.",
                   hint="Rewind to just before \"%s\"." % history[value], answer="Rewind to step %d." % value)
        return out
    words = value.split(" ")
    verb, arg = words[0], words[1] if len(words) > 1 else ""
    if verb == "read":
        nudge = "Something in /%s is worth opening." % FILES[arg]["dir"]
        hint = "Open %s." % arg
        if level == "easy":
            nudge = hint
    elif verb == "unlock":
        nudge = "You are holding a code you have not used."
        hint = "It opens %s." % DOORS[arg][0]
    elif verb == "run":
        nudge = "A script in /bin is ready to run."
        hint = "%s.sh: %s." % (arg, scripts.SCRIPTS[arg]["label"].lower())
    else:
        nudge = "Something is ready to leave this terminal."
        hint = "%s told you about it: %s." % (endings.ENDINGS[arg]["know"], endings.ENDINGS[arg]["title"])
    out.update(key=value, nudge=nudge, hint=hint, answer=value, command=value)
    return out
