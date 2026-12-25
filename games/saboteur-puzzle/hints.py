"""Saboteur Puzzle -- the hint ladder (a nudge, a conflict, the whole chain) and the words for a wrong naming."""

import notebook
import statements
from crew import CREW, FAILURES


def name(case, p):
    return CREW[case.data["crew"][p]]["name"]


def who(case, culprits):
    """"Bo" or "Juno (valve) with Orsa (alarm)"."""
    if len(culprits) == 1:
        return name(case, culprits[0])
    return " with ".join("%s (%s)" % (name(case, p), FAILURES[case.data["failures"][k]][3]) for k, p in enumerate(culprits))


def numbers(ids):
    """"statement 3" / "statements 2, 4 and 6" (1-based)."""
    words = [str(i + 1) for i in ids]
    if len(words) == 1:
        return "statement " + words[0]
    return "statements %s and %s" % (", ".join(words[:-1]), words[-1])


def barred_reason(case, culprits):
    kind = case.barred(culprits)
    if not kind:
        return ""
    p = case.engineer if kind == "engineer" else case.fainter
    return "The sheet rules that out: %s is the %s, who is never a saboteur." % (name(case, p), "Engineer" if kind == "engineer" else "Fainter")


def why_not(case, culprits):
    """(sentence, statement ids) for a wrong naming."""
    reason = barred_reason(case, culprits)
    if reason:
        return reason, []
    core = case.best_core(culprits)
    if core is None:
        return "That is not who did it.", []
    if not core:
        return "Not %s: the failure room and the door log already rule that out." % who(case, culprits), []
    joker = " (whichever of the others is the Joker)" if case.has_joker else ""
    log = " with the door log" if case.data.get("log") else ""
    return ("Not %s. If it were, %s would have to stand%s%s, and %s." %
            (who(case, culprits), numbers(core), log, joker, "it cannot" if len(core) == 1 else "they cannot all")), core


def build(case, truth):
    """{"nudge": str, "hint": str, "answer": [str]} for a case."""
    chain = case.chain(truth)
    direct = notebook.clashes(case)
    first = next((core for core, _gone in chain if core), [])
    if first:
        i = first[0]
        nudge = "Look hard at statement %d (%s). Ask who it cannot fit." % (i + 1, name(case, case.statements[i][0]))
    else:
        nudge = "Read the door log first. It already rules somebody out."
    pair = next(((i, j) for core, _g in chain for i in core for j in core if i < j and j in direct.get(i, ())), None)
    if pair is None and direct:
        i = min(direct)
        pair = (i, direct[i][0])
    if pair:
        hint = "Statements %d and %d cannot both be true. So at least one of those two is not being straight." % (pair[0] + 1, pair[1] + 1)
    elif first:
        step = chain[0]
        hint = "Try supposing %s did it. Then look at %s together." % (who(case, step[1][0]), numbers(step[0]))
    else:
        hint = "Put each person in the failure room in turn and see who the door log allows."
    answer = []
    sheet = sorted({barred_reason(case, c) for c in case.candidates() if case.barred(c)})
    answer.extend(sheet)
    for core, gone in chain:
        names = ", or ".join(who(case, c) for c in gone[:3])
        if len(gone) > 3:
            names += ", or %d other choices" % (len(gone) - 3)
        if core:
            answer.append("Suppose %s did it: %s would have to stand, and %s. Ruled out." %
                          (names, numbers(core), "it cannot" if len(core) == 1 else "they cannot all"))
        else:
            answer.append("The failure room and the door log rule out %s." % names)
    verbs = ["%s %s" % (name(case, p), FAILURES[case.data["failures"][k]][2]) for k, p in enumerate(truth)]
    answer.append("That leaves only one choice: %s." % ", and ".join(verbs))
    return {"nudge": nudge, "hint": hint, "answer": answer}


def statement_lines(case):
    """[(speaker index, words)] for every statement."""
    return [(st[0], statements.text(case.data, st[1:], st[0])) for st in case.statements]
