"""Radio Decode -- the hint ladder. Three rungs, all free, none touching a record, each opened only when the player asks:

  1 Nudge   which kind of decoder this looks like, and why (for a keyword call, also which message holds the key)
  2 Hint    the right decoders are put on the bench, with their settings blank
  3 Answer  the settings are filled in and the first word is shown

Difficulty (the shared picker): Normal is the ladder above; Easy opens the nudge and the hint together on the first press; Hard has no third rung.
A rung changes only the bench of the message it is asked about."""

import bench as benches
import ciphers
import messages
import toolkit

WHY = {
    "bits": "Only ones and zeros, in groups of eight. That is one letter in bits.",
    "hex": "Pairs made of the digits and the letters A to F. That is hex, counting in sixteens.",
    "morse": "Short and long marks with / between words. That is Morse.",
    "shift": "The words have believable lengths but impossible letters, as if every letter had stepped the same number of places along.",
    "mirror": "Common letters seem to have gone to the far end of the alphabet, as if it had been read backwards.",
    "reverse": "Look at a word from its end: these are real words facing the wrong way.",
    "rail": "The letters are the everyday ones, but the spaces have wandered. The order was shuffled, not the letters.",
    "keyword": "No single shift works: the same letter comes out differently in different places, so a key word is doing the moving.",
}


def rung_cap(difficulty):
    return 2 if difficulty == "hard" else 3


def next_rung(rung, difficulty):
    """The rung one press opens from `rung`, or None when there is nothing more. Easy's first press opens rungs 1 and 2 together."""
    if rung >= rung_cap(difficulty):
        return None
    if difficulty == "easy" and rung == 0:
        return 2
    return rung + 1


def first_word(msg):
    return messages.plain_upper(msg).split(" ")[0].strip(",.?'-")


def key_source(msg, filed):
    """-> words naming the message that holds the key of a keyword call, and whether it has been decoded."""
    source = messages.BY_ID[msg["key_from"]]
    where = "%s station %d" % (messages.BANDS[source["band"]]["name"], source["number"])
    if source["id"] in filed:
        return "The key word is in your Logbook: \"%s\" (%s)." % (source["title"], where)
    return "The key word was said in %s, which you have not decoded yet. You can still try a word you think of." % where


def nudge_text(msg, filed):
    steps = messages.solution_steps(msg)
    if len(steps) == 1:
        text = WHY[steps[0][0]]
    else:
        text = "Two steps. First: " + WHY[steps[0][0]] + " What that gives is still coded. Second: " + WHY[steps[1][0]]
    if msg["key_from"]:
        text += " " + key_source(msg, filed)
    return text


def hint_text(msg):
    names = ["step %d: %s" % (i, toolkit.name_of(name)) for i, (name, _s) in enumerate(messages.solution_steps(msg), 1)]
    return "Use " + ", then ".join(names) + ". They are on the bench now, with their settings blank."


def answer_text(msg):
    parts = []
    for name, setting in messages.solution_steps(msg):
        if name == "shift":
            parts.append("Shift wheel at %d." % setting["shift"])
        elif name == "keyword":
            parts.append("Key word %s." % setting["key"])
    parts.append("The first word is %s." % first_word(msg))
    return " ".join(parts)


def apply_rung(msg, bench, rung):
    """Put the rung's help on the bench (rung 2 the decoders, rung 3 their settings and the first word's symbols). -> a new bench."""
    out = {"steps": [[n, dict(s)] for n, s in bench["steps"]], "read": bench["read"]}
    if rung < 2:
        return out
    solved = benches.solved(msg)
    wanted = [name for name, _s in messages.solution_steps(msg)]
    if [n for n, _s in out["steps"]] != wanted:
        out["steps"] = [[n, {"shift": 0} if n == "shift" else ({"key": ""} if n == "keyword" else {})] for n in wanted]
    if rung >= 3:
        out["steps"] = solved["steps"]
        text = messages.reading_text(msg)
        end = text.find(" ")
        end = len(text) if end < 0 else end
        out["read"] = "".join(solved["read"][i] if i < end and i < len(text) and text[i] in ciphers.ALPHABET else c for i, c in enumerate(out["read"]))
    return out


def view(msg, filed, rung, difficulty):
    cap = rung_cap(difficulty)
    rung = max(0, min(rung, cap))
    done = msg is None or msg["id"] in filed
    out = {"rung": 0 if done else rung, "max": cap, "nudge": "", "hint": "", "answer": "", "can_ask": not done and rung < cap, "difficulty": difficulty,
           "shown": not done}
    if done:
        return out
    if rung >= 1:
        out["nudge"] = nudge_text(msg, filed)
    if rung >= 2:
        out["hint"] = hint_text(msg)
    if rung >= 3:
        out["answer"] = answer_text(msg)
    return out
