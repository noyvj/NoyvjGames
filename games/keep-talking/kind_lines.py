"""Tie Lines: a tangle of mooring lines. The panel sees every line; the manual holds the clues that pick out the one safe to let go.

Panel: lines run from a top post (numbered left to right) to a hook underneath. Each has a braid and a tag. Manual: two to four clues; exactly one line on the panel
fits them all. Answer: the number of the post that line starts from, as a string."""

import words

KIND = "lines"
NAME = "Tie Lines"


def _crosses(ends, i):
    return sum(1 for j in range(len(ends)) if j != i and (i < j) != (ends[i] < ends[j]))


def fits(panel, i, clue):
    lines = panel["lines"]
    ends = [ln["hook"] for ln in lines]
    what, arg = clue[0], clue[1] if len(clue) > 1 else None
    line = lines[i]
    if what == "braid":
        return line["braid"] == arg
    if what == "not_braid":
        return line["braid"] != arg
    if what == "tag":
        return line["tag"] == arg
    if what == "not_tag":
        return line["tag"] != arg
    if what == "hook_parity":
        return (line["hook"] + 1) % 2 == arg
    if what == "crosses":
        n = _crosses(ends, i)
        return n == 0 if arg == "none" else (n >= 1 if arg == "some" else n >= 2)
    if what == "drift":
        return (ends[i] < i) if arg == "left" else (ends[i] > i if arg == "right" else ends[i] == i)
    if what == "beside":
        return any(0 <= j < len(lines) and lines[j]["braid"] == arg for j in (i - 1, i + 1))
    raise ValueError("unknown clue")


def clue_text(clue):
    what, arg = clue[0], clue[1] if len(clue) > 1 else None
    if what == "braid":
        return "It is a %s line." % arg
    if what == "not_braid":
        return "It is not a %s line." % arg
    if what == "tag":
        return "It carries the {%s} tag." % arg
    if what == "not_tag":
        return "It does not carry the {%s} tag." % arg
    if what == "hook_parity":
        return "It ends on an %s-numbered hook." % ("odd" if arg else "even")
    if what == "crosses":
        return {"none": "It crosses no other line.", "some": "It crosses at least one other line.", "two": "It crosses two or more other lines."}[arg]
    if what == "drift":
        return {"left": "Its hook is to the left of its post (a lower number).", "right": "Its hook is to the right of its post (a higher number).",
                "straight": "Its hook has the same number as its post."}[arg]
    return "A line right next to it, at the posts, is %s." % arg


def _all_clues():
    out = []
    for b in words.BRAIDS:
        out += [("braid", b), ("not_braid", b), ("beside", b)]
    for t in words.TAGS:
        out += [("tag", t), ("not_tag", t)]
    out += [("hook_parity", 0), ("hook_parity", 1), ("crosses", "none"), ("crosses", "some"), ("crosses", "two"), ("drift", "left"),
            ("drift", "right"), ("drift", "straight")]
    return out


ALL_CLUES = _all_clues()


def solve(panel, manual):
    return [str(i + 1) for i in range(len(panel["lines"])) if all(fits(panel, i, c) for c in manual["clues"])]


def generate(rng):
    while True:
        n = rng.randint(4, 6)
        ends = rng.shuffled(range(n))
        panel = {"lines": [{"braid": rng.choice(words.BRAIDS), "tag": rng.choice(words.TAGS), "hook": ends[i]} for i in range(n)]}
        target = rng.below(n)
        pool = rng.shuffled([c for c in ALL_CLUES if fits(panel, target, c)])
        chosen, left = [], list(range(n))
        for clue in pool:
            kept = [i for i in left if fits(panel, i, clue)]
            if len(kept) < len(left):
                chosen.append(clue)
                left = kept
            if len(left) == 1:
                break
        if len(left) != 1:
            continue
        for clue in list(chosen):                              # drop any clue that turned out not to be needed
            rest = [c for c in chosen if c != clue]
            if rest and len(solve(panel, {"clues": rest})) == 1:
                chosen = rest
        if 2 <= len(chosen) <= 4:
            manual = {"clues": [list(c) for c in chosen]}
            return {"kind": KIND, "panel": panel, "manual": manual, "answer": solve(panel, manual)[0]}


def view_panel(m):
    return {"lines": [dict(ln) for ln in m["panel"]["lines"]]}


def view_manual(m):
    return [{"title": "Letting go of a line", "lines": ["Exactly one line is safe to let go. It fits every one of these:"],
             "list": [clue_text(c) for c in m["manual"]["clues"]]},
            {"title": "Reading the tangle", "lines": ["Posts are numbered from the left, hooks too. A line starts at its post and ends at its hook. "
                                                     "Two lines cross when their order at the hooks is swapped."], "list": []}]


def entry(m):
    return {"type": "pick", "label": "Which line do you let go?", "options": [{"value": str(i), "text": "Line %d" % i} for i in range(1, 7)]}


def answer_words(answer):
    return "Let go of the line from post %s." % answer


def parts_right(answer, given):
    return int(answer == given), 1


def describe_line(panel, i):
    ln = panel["lines"][i]
    n = _crosses([x["hook"] for x in panel["lines"]], i)
    return "the %s one with the {%s} tag, down to hook %d, %s" % (
        ln["braid"], ln["tag"], ln["hook"] + 1, "crossing nothing" if n == 0 else "crossing %d other%s" % (n, "" if n == 1 else "s"))


def questions(m, seat):
    """[(id, question, Pim's reply)] for a player sitting in `seat` (Pim holds the other half)."""
    out = []
    if seat == "manual":                                       # Pim reads the panel
        p = m["panel"]
        n = len(p["lines"])
        out.append(("count", "How many lines are there?", "I count %d lines. %d posts, %d hooks, one tangle." % (n, n, n)))
        for i in range(n):
            out.append(("line%d" % (i + 1), "What is line %d like?" % (i + 1), "Post %d: %s." % (i + 1, describe_line(p, i))))
    else:                                                      # Pim reads the manual
        for i, clue in enumerate(m["manual"]["clues"]):
            out.append(("clue%d" % (i + 1), "Read me clue %d." % (i + 1), "The sheet says: %s" % clue_text(clue)))
        out.append(("howmany", "How many clues does the sheet have?", "%d clues. All of them, at once, please." % len(m["manual"]["clues"])))
    return out


def hints(m, seat, pair):
    clues = m["manual"]["clues"]
    nudge = "Take the clues one at a time and cross lines off." if seat == "manual" else "Ask for every clue. Each one crosses some lines off."
    hint = "Start with this clue: %s" % clue_text(clues[0])
    target = int(m["answer"]) - 1
    if not pair:
        return nudge, hint, [answer_words(m["answer"]), "It is %s." % describe_line(m["panel"], target)]
    if seat == "panel":
        return nudge, "Tell your partner the braid, tag and hook of every line, one line at a time.", [
            "Your half: tell your partner that line %s is %s." % (m["answer"], describe_line(m["panel"], target))]
    return nudge, hint, ["Your half: ask for a line that fits all of these: %s" % " ".join(clue_text(c) for c in clues)]
