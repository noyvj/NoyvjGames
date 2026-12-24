"""Teach the Machine -- the hint ladder. Three rungs, each opened only when the player presses for it ("Would you like a suggestion?"), all
free, none touching a clear, the notebook or any record:

  1 Nudge   one sentence about what Pip might be fooled by (no feature or case is named)
  2 Hint    one switch to turn on or off, or (when the training table itself is wrong) the one example to look at, marked on the page
  3 Answer  the best set of switches, and the mislabelled examples to set aside, with a button that sets them for you (the page asks first)

What is suggested depends only on the lesson and on the switches and set-aside examples as they are NOW, so the same state always gives the
same words, and following the hints one at a time ends on a set that clears the lesson (a test proves it for every lesson). The rungs are
worked out when the player presses, kept until anything changes, and then thrown away: the next press starts again at the nudge.
"""

RUNG_LABELS = {1: "Nudge", 2: "Hint", 3: "Answer"}
TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}   # AN-17: the highest rung the ladder opens at each difficulty (Hard has no answer step)


def situation(lesson, on, aside_ids):
    """What is wrong with the current choice: (needed features that are off, features that are on but not needed, flagged examples still in)."""
    on = set(on)
    needs = set(lesson["needs"])
    missing = [f for f in lesson["fids"] if f in needs and f not in on]
    extra = [f for f in lesson["fids"] if f in on and f not in needs]
    left = [lesson["train_cases"][i] for i in lesson["mislabelled"] if lesson["train_cases"][i]["id"] not in set(aside_ids)]
    return missing, extra, left


def nudge_text(lesson, on, aside_ids):
    missing, extra, left = situation(lesson, on, aside_ids)
    if missing and lesson["kind"] == "group":
        return "Can Pip tell which group each case belongs to? A rule that works on average can still be wrong for a small group."
    if missing:
        return "Is there something about a %s that Pip cannot see yet? A switch that is off may matter." % lesson["noun"].lower()
    if extra and set(extra) & set(lesson["shortcuts"]):
        if lesson["kind"] == "fair":
            return "Pip may be leaning on something that only holds for one group. Does the line for each group after a test look fair?"
        return "Pip may be leaning on something that only lined up with the answer by habit in the training cases. Would it still hold for a case Pip has never seen?"
    if extra:
        return "Pip is looking at something that may have nothing to do with the answer. More to look at is not always better."
    if left:
        return "Pip may be believing a training case with the wrong answer. Open a Why: does one of the cases that looked alike seem out of place?"
    return "Pip is looking at the right things. Press Train and Test, and open a Why on anything still wrong to see where the training cases fell short."


def hint_pick(lesson, on, aside_ids):
    """(words, mark) for the second rung: mark is {"feature": id, "turn": "on" or "off"}, {"case": id} or None."""
    missing, extra, left = situation(lesson, on, aside_ids)
    by_id = lesson["by_id"]
    if missing:
        return "Switch on %s." % by_id[missing[0]]["label"], {"feature": missing[0], "turn": "on"}
    if extra:
        pick = ([f for f in extra if f in lesson["shortcuts"]] or extra)[0]
        return "Switch off %s." % by_id[pick]["label"], {"feature": pick, "turn": "off"}
    if left:
        c = left[0]
        return ("Look at %s. Its answer looks out of place next to the training cases that are like it. Set it aside, then Train again." % c["name"],
                {"case": c["id"]})
    return "No switch needs turning: Pip is looking at the right things.", None


def answer_text(lesson, on, aside_ids):
    """(words, can_apply) for the third rung."""
    by_id = lesson["by_id"]
    best = lesson["best"]
    flagged = [lesson["train_cases"][i] for i in lesson["mislabelled"]]
    words = "The best features are %s." % ", ".join(by_id[f]["label"] for f in best)
    if flagged:
        words += " Set aside %s." % ", ".join(c["name"] for c in flagged)
    same = set(on) == set(best) and {c["id"] for c in flagged} <= set(aside_ids)
    if same:
        return words + " They are already set: press Train, then Test.", False
    return words + " The button sets them for you; then press Train.", True


def button_label(rung_now):
    """The words on the suggestion button for the press that opens the next rung."""
    if rung_now == 0:
        return "Would you like a suggestion?"
    return "Another hint" if rung_now == 1 else "Another hint: show the answer"
