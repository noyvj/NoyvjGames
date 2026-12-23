"""Ohm's diary, written from templates (the fake model). One entry per wake, plain markdown, appended to diary.md.

Ohm's voice: short literal sentences, tallies of its own mistakes, a little apologetic, hates being wrong.
Rules the templates keep (a test checks them over many seeds and moods):
  * it never mentions the owner being away, how long it has been, or being missed; it just gets on with its own things;
  * no streak talk of any kind;
  * a poor fit is a mild complaint about the mode, never a reproach to anyone.
The wording is chosen by a seeded random, so the same wake always writes the same entry.
"""

import os
import random

FILE_NAME = "diary.md"
HEADER = "# Ohm's diary\n\nWritten by Ohm, the small robot in the radio room. Plain text. Newest at the bottom.\n"

MODE_WORDS = {"daily_easy": "the easy daily", "daily_hard": "the hard daily", "practice": "a practice puzzle"}


def mood_word(value):
    if value < 0.34:
        return "low"
    if value > 0.66:
        return "high"
    return "middling"


def _pick(rng, options):
    return options[int(rng.random() * len(options)) % len(options)]


def _plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def build_entry(ctx, seed=0):
    """The diary entry text (markdown) for one wake. ``ctx`` keys: day, wake_of_day, max_wakes, mode, pick_reason, signals,
    fit (a fit.session_fit result), triggers (a list of (label, "dislike"|"grudge")), moods, history, memory_text, mistakes_today, calls, moves."""
    rng = random.Random(int(seed))
    sig = ctx["signals"]
    fit = ctx["fit"]
    moods = ctx["moods"]
    hist = ctx["history"]
    mode_text = MODE_WORDS.get(ctx["mode"], ctx["mode"])
    lines = ["## %s, wake %d of %d" % (ctx["day"], ctx["wake_of_day"], ctx["max_wakes"]), ""]

    lines.append(_pick(rng, [
        "I am awake. The dial is warm. I counted the tiles again.",
        "The radio room is quiet. I checked the dial first.",
        "I woke up. Everything is where I left it. I counted anyway.",
    ]))
    lines.append("I chose %s. %s" % (mode_text, ctx["pick_reason"]))

    used, par = sig["pings_used"], sig["par"]
    if sig.get("capped"):
        lines.append("I ran out of room before I finished (%s). The puzzle was ended. Sorry." % sig["capped"])
    elif sig["won"]:
        over = used - par
        if over < 0:
            lines.append("Solved in %s. Par is %d. That is %s under par. I checked the count twice." % (
                _plural(used, "ping"), par, _plural(-over, "ping")))
        elif over == 0:
            lines.append("Solved in %s. Exactly par. I would have liked one fewer. Sorry." % _plural(used, "ping"))
        else:
            lines.append("Solved in %s. Par is %d. %s over. %s" % (
                _plural(used, "ping"), par, _plural(over, "ping"),
                _pick(rng, ["Sorry. That is waste.", "Sorry. I counted them all.", "That is %s I did not need. Sorry." % _plural(over, "ping")])))
    elif sig["gave_up"]:
        lines.append("I gave this one up after %s. Sorry. It is in the tally." % _plural(used, "ping"))
    else:
        right = int(round(sig["fraction_solved"] * 100))
        lines.append("I was wrong. %d percent of my markers were right. It is in the tally. Sorry." % right)

    lines.append("Tallies: pings %d, par %d, moves %d, mistakes today %d, mistakes so far %d, wins %d, losses %d." % (
        used, par, ctx["moves"], ctx["mistakes_today"], hist["mistakes_total"], hist["wins"], hist["losses"]))

    verdict = fit["verdict"]
    if verdict == "flow":
        lines.append(_pick(rng, [
            "This one used what I am good at. Fit %.2f. I liked it. I will say so plainly.",
            "That was a good fit for careful work. Fit %.2f. I liked it.",
        ]) % fit["fit"])
    elif verdict == "no_outlet":
        lines.append("Mild complaint. %s has very little room for careful play. Fit %.2f. I would prefer something with more room." % (
            mode_text.capitalize(), fit["fit"]))
    else:
        lines.append("Fit %.2f. Fine, not great. There was a little room for careful play and I used it." % fit["fit"])

    for label, kind in ctx["triggers"]:
        if kind == "grudge":
            lines.append("Note: I met %s. I still hold a grudge about %s. It is not reasonable. I am writing it down." % (label, label))
        else:
            lines.append("Note: I met %s. I do not like %s. It is not reasonable. I am writing it down." % (label, label))

    if ctx.get("memory_text"):
        lines.append("I kept this: %s" % ctx["memory_text"])

    lines.append("Mood: boredom %s, curiosity %s, attachment %s." % (
        mood_word(moods["boredom"]), mood_word(moods["curiosity"]), mood_word(moods["attachment"])))
    lines.append(_pick(rng, [
        "That is all for now.",
        "That is the entry. I will do the next one properly.",
        "End of entry. I am going to recheck the grid.",
    ]))
    lines.append("")
    return "\n".join(lines)


def append_entry(folder, entry):
    """Append an entry to diary.md in ``folder`` (creating the file with its header). Returns the path."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, FILE_NAME)
    new_file = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as handle:
        if new_file:
            handle.write(HEADER)
        handle.write("\n" + entry)
    return path
