"""Ohm's diary, written from templates (the fake model). One entry per wake, plain markdown, appended to diary.md.

Ohm's voice: short literal sentences, tallies of its own mistakes, a little apologetic, hates being wrong.
Rules the templates keep (a test checks them over many seeds and moods):
  * it never mentions the owner being away, how long it has been, or being missed; it just gets on with its own things;
  * no streak talk of any kind;
  * a poor fit is a mild complaint about the mode, never a reproach to anyone.
The wording is chosen by a seeded random, so the same wake always writes the same entry.
"""

import json
import os
import random
import re
import zlib

FILE_NAME = "diary.md"
RECORDS_FILE = "diary.jsonl"  # the same entries as structured records (id, date, text, mood), what the owner-notes sync reads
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


def tally_line(ctx):
    """The numbers of the day, always written by code so they are right whoever writes the prose."""
    sig, hist = ctx["signals"], ctx["history"]
    return "Tallies: pings %d, par %d, moves %d, mistakes today %d, mistakes so far %d, wins %d, losses %d." % (
        sig["pings_used"], sig["par"], ctx["moves"], ctx["mistakes_today"], hist["mistakes_total"], hist["wins"], hist["losses"])


def facts_lines(ctx):
    """The same wake as plain facts, for a real model to write from."""
    sig = ctx["signals"]
    mode_text = MODE_WORDS.get(ctx["mode"], ctx["mode"])
    how = "solved it" if sig["won"] else ("gave up" if sig["gave_up"] else "got it wrong")
    out = ["You chose %s. Reason: %s" % (mode_text, ctx["pick_reason"]),
           "You %s after %s (par %d)." % (how, _plural(sig["pings_used"], "ping"), sig["par"]),
           "How well it suited careful play (0 to 1): %.2f." % ctx["fit"]["fit"]]
    out += ["You met %s (your %s)." % (label, kind) for label, kind in ctx["triggers"]]
    if ctx.get("memory_text"):
        out.append("You will remember: %s" % ctx["memory_text"])
    out += ctx.get("news") or []
    out.append("Mood now: boredom %s, curiosity %s, attachment %s." % tuple(
        mood_word(ctx["moods"][k]) for k in ("boredom", "curiosity", "attachment")))
    return out


def model_entry(ctx, body):
    """An entry around prose a model wrote: the heading, the prose, then the news and tallies that code vouches for."""
    lines = ["## %s, wake %d of %d" % (ctx["day"], ctx["wake_of_day"], ctx["max_wakes"]), "", body]
    lines.extend(ctx.get("news") or [])
    lines.append(tally_line(ctx))
    lines.append("")
    return "\n".join(lines)


def build_entry(ctx, seed=0):
    """The diary entry text (markdown) for one wake. ``ctx`` keys: day, wake_of_day, max_wakes, mode, pick_reason, signals,
    fit (a fit.session_fit result), triggers (a list of (label, "dislike"|"grudge")), moods, history, memory_text, mistakes_today, calls, moves."""
    rng = random.Random(int(seed))
    sig = ctx["signals"]
    fit = ctx["fit"]
    moods = ctx["moods"]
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

    lines.append(tally_line(ctx))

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
    lines.extend(ctx.get("news") or [])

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


def entry_body(entry):
    """The entry text without its '## date, wake n of m' heading line."""
    lines = entry.strip("\n").split("\n")
    if lines and lines[0].startswith("## "):
        lines = lines[1:]
    return "\n".join(lines).strip("\n")


def entry_id(day, wake_of_day, body):
    """A stable id: the day, the wake number and a short checksum of the text, so two machines never collide."""
    return "%s-w%d-%08x" % (day, int(wake_of_day), zlib.crc32(body.encode("utf-8")) & 0xFFFFFFFF)


def append_record(folder, day, wake_of_day, entry, moods, mode=None):
    """Append one structured record for ``entry`` to diary.jsonl (one JSON line). Returns the record."""
    body = entry_body(entry)
    record = {"id": entry_id(day, wake_of_day, body), "date": day, "wake": int(wake_of_day), "text": body,
              "mood": dict((k, round(float(v), 4)) for k, v in sorted(moods.items())), "mode": mode}
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, RECORDS_FILE), "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")
    return record


_HEADING = re.compile(r"^## (\d{4}-\d{2}-\d{2}), wake (\d+) of \d+\s*$")


def read_records(folder):
    """Every diary entry in ``folder`` as records, oldest first: diary.jsonl, plus any entry that only exists in diary.md
    (older wakes) with ``mood`` None. Unreadable lines are skipped; a missing folder gives []."""
    records = []
    seen = set()
    try:
        with open(os.path.join(folder, RECORDS_FILE), "r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                if isinstance(rec, dict) and isinstance(rec.get("id"), str) and isinstance(rec.get("text"), str):
                    records.append(rec)
                    seen.add((rec.get("date"), rec.get("wake")))
    except (OSError, UnicodeDecodeError):
        pass
    try:
        with open(os.path.join(folder, FILE_NAME), "r", encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        text = ""
    current = None
    chunks = []
    for line in text.split("\n"):
        m = _HEADING.match(line)
        if m:
            current = [m.group(1), int(m.group(2)), []]
            chunks.append(current)
        elif current is not None:
            current[2].append(line)
    for day, wake_of_day, lines in chunks:
        if (day, wake_of_day) in seen:
            continue
        body = "\n".join(lines).strip("\n")
        if body:
            records.append({"id": entry_id(day, wake_of_day, body), "date": day, "wake": wake_of_day, "text": body,
                            "mood": None, "mode": None})
    records.sort(key=lambda r: (str(r.get("date")), int(r.get("wake") or 0), r["id"]))
    return records
