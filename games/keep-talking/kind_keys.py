"""Stamp Keys: four stamped keys that must be pressed in the right order.

Panel: which four stamps are on the keys (and whether one is cracked). Manual: which stamp comes before which, as a scattered chain of notes, and what to do with a
cracked key. Answer: the four stamp ids in pressing order, comma-joined."""

import words

KIND = "keys"
NAME = "Stamp Keys"
CRACK_RULES = ("last", "first")


def order_from_facts(facts):
    """The single chain the facts describe (the reader's job, done here for the solver)."""
    after = {a: b for a, b in facts}
    start = [a for a, _b in facts if a not in after.values()]
    if len(start) != 1:
        return []
    chain = [start[0]]
    while chain[-1] in after and len(chain) <= len(facts):
        chain.append(after[chain[-1]])
    return chain


def solve(panel, manual):
    order = order_from_facts(manual["facts"])
    if not order or any(k not in order for k in panel["keys"]):
        return []
    picked = sorted(panel["keys"], key=order.index)
    crack = panel.get("cracked")
    if crack:
        picked.remove(crack)
        picked = picked + [crack] if manual["crack_rule"] == "last" else [crack] + picked
    return [",".join(picked)]


def generate(rng):
    keys = rng.sample(words.KEY_IDS, 4)
    cracked = rng.choice(keys) if rng.chance(0.5) else None
    order = rng.shuffled(words.KEY_IDS)
    facts = rng.shuffled([[order[i], order[i + 1]] for i in range(len(order) - 1)])
    panel = {"keys": keys, "cracked": cracked}
    manual = {"facts": facts, "crack_rule": rng.choice(CRACK_RULES)}
    return {"kind": KIND, "panel": panel, "manual": manual, "answer": solve(panel, manual)[0]}


def view_panel(m):
    return {"keys": list(m["panel"]["keys"]), "cracked": m["panel"]["cracked"]}


def _fact_text(fact):
    return "The {%s} is stamped before the {%s}." % (fact[0], fact[1])


def crack_text(rule):
    return "A cracked key is always pressed %s, whatever the notes say." % rule


def view_manual(m):
    return [{"title": "Stamp notes", "lines": ["These notes were stamped in one long line. Put the keys on the panel in that order."],
             "list": [_fact_text(f) for f in m["manual"]["facts"]]},
            {"title": "Cracks", "lines": [crack_text(m["manual"]["crack_rule"])], "list": []}]


def entry(m):
    return {"type": "sequence", "label": "Press the keys in which order?", "slots": 4,
            "options": [{"value": k, "text": words.name(k), "glyph": k} for k in words.KEY_IDS]}


def answer_words(answer):
    return "Press %s." % ", then ".join("{%s}" % k for k in answer.split(","))


def parts_right(answer, given):
    a, b = answer.split(","), (given or "").split(",")
    return sum(1 for x, y in zip(a, b) if x == y), len(a)


def questions(m, seat):
    out = []
    if seat == "manual":
        p = m["panel"]
        for i, k in enumerate(p["keys"]):
            out.append(("key%d" % (i + 1), "What is on key %d?" % (i + 1), "Key %d has the %s stamp, {%s}." % (i + 1, words.name(k), k)))
        out.append(("crack", "Is any key cracked?", "Yes, there is a crack right across the {%s} key." % p["cracked"] if p["cracked"]
                    else "No cracks. All four keys are sound."))
    else:
        man = m["manual"]
        for k in words.KEY_IDS:
            after = [b for a, b in man["facts"] if a == k]
            before = [a for a, b in man["facts"] if b == k]
            bits = []
            if before:
                bits.append("the {%s} is stamped just before it" % before[0])
            if after:
                bits.append("it is stamped just before the {%s}" % after[0])
            out.append(("about_" + k, "What do the notes say about the %s?" % words.name(k), "About the {%s}: %s." % (k, ", and ".join(bits))))
        out.append(("crack", "Anything about cracked keys?", crack_text(man["crack_rule"])))
    return out


def hints(m, seat, pair):
    order = order_from_facts(m["manual"]["facts"])
    nudge = "Line the notes up into one long chain, or only compare the four stamps you have."
    hint = "The chain starts with the {%s}. %s" % (order[0], crack_text(m["manual"]["crack_rule"]))
    if not pair:
        return nudge, hint, ["The whole chain: %s." % ", ".join("{%s}" % k for k in order), answer_words(m["answer"])]
    if seat == "panel":
        p = m["panel"]
        return nudge, "Name all four stamps and say whether one is cracked.", [
            "Your half: tell your partner you have %s.%s" % (words.joined(["{%s}" % k for k in p["keys"]]),
                                                             " The {%s} key is cracked." % p["cracked"] if p["cracked"] else " None is cracked.")]
    return nudge, hint, ["Your half: the chain is %s. %s" % (", ".join("{%s}" % k for k in order), crack_text(m["manual"]["crack_rule"]))]
