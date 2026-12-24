"""What a challenge must satisfy. Used by the drawing tool, the report tool and the tests (tools/ is on the test path)."""

import calc
import parts

RATIO = (9, 5)                   # the Broken build's headline stat is at least 1.8 times the best pass


def problems(chapter, rig, head, reqs, passes):
    """Why this challenge would not do, as a list of sentences (empty when it is fine)."""
    out = []
    rows = calc.table(rig)
    top, leaders = calc.best(rig, head)
    if not 2 <= len(passes) <= 60:
        out.append("%d builds pass (2 to 60 wanted)" % len(passes))
        return out
    if len(leaders) != 1:
        out.append("the Broken build is not unique")
    elif leaders[0] in passes:
        out.append("the Broken build passes")
    best_pass = max(rows[c][head] for c in passes)
    if top * RATIO[1] < best_pass * RATIO[0]:
        out.append("Broken %d is under 1.8 times the best pass %d" % (top, best_pass))
    if not any(r[0] == head and r[1] in ("min", "eq") for r in reqs):
        out.append("no requirement asks for the headline stat")
    if len(reqs) != len({r[0] for r in reqs}):
        out.append("a stat is asked for twice")
    for i, req in enumerate(reqs):
        if len(calc.passing(rig, reqs[:i] + reqs[i + 1:])) == len(passes):
            out.append("the requirement %s changes nothing" % calc.req_words(*req))
    if chapter == 1 and not any(r[1] == "eq" for r in reqs):
        out.append("chapter 1 wants an exact number")
    if chapter == 3 and not all(calc.pairs_in(c) for c in passes):
        out.append("chapter 3 wants a pair bonus in every pass")
    if chapter == 4 and not all(parts.parts_of(c)[3]["convert"] for c in passes):
        out.append("chapter 4 wants a converting Tool in every pass")
    if chapter == 5 and len(reqs) != len(parts.STATS):
        out.append("chapter 5 asks for all five stats")
    return out
