"""Orbit Maths -- the hint ladder. Three rungs, all free, none counted against you, each opened only when the player asks ("Would you like a suggestion?"):

  1 Nudge   which of the given numbers matter
  2 Hint    the first step of the method
  3 Answer  the full worked method and the number, with a Fill in button. The item still ticks.

Difficulty (the shared picker): Normal is the ladder above; Easy opens the nudge and the hint together on the first press; Hard has no third rung."""

import units


def rung_cap(difficulty):
    return 2 if difficulty == "hard" else 3


def next_rung(rung, difficulty):
    """The rung one press opens from `rung`, or None when there is nothing more. Easy's first press opens rungs 1 and 2 together."""
    if rung >= rung_cap(difficulty):
        return None
    if difficulty == "easy" and rung == 0:
        return 2
    return rung + 1


def view(sheet, ticked, rung, difficulty):
    cap = rung_cap(difficulty)
    rung = max(0, min(rung, cap))
    out = {"rung": 0 if ticked else rung, "max": cap, "nudge": "", "hint": "", "answer": [], "fill": "", "option": None,
           "can_ask": not ticked and rung < cap, "shown": not ticked}
    if ticked:
        return out
    if rung >= 1:
        out["nudge"] = sheet["nudge"]
    if rung >= 2:
        out["hint"] = sheet["first"]
    if rung >= 3:
        answer = sheet["answer"] if sheet["kind"] == "pick" else units.with_word(sheet["answer"], sheet["unit"])
        out["answer"] = list(sheet["method"]) + ["Answer: " + answer + "."]
        if sheet["kind"] == "pick":
            out["option"] = [o[0] for o in sheet["options"]].index(sheet["answer"])
        else:
            out["fill"] = sheet["answer"]
    return out
