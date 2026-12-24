"""Material Match -- the rules a part of a brief can ask for, each a small tuple, and how each one judges a material.

    ("min", prop, limit)    the whole of the material's figure is at least the limit
    ("max", prop, limit)    the whole of the material's figure is at most the limit
    ("family", ids)         the material belongs to one of these families
    ("clear",)              a source calls it see-through
    ("insulator",)          a source calls it an electrical insulator

A figure given as a range only passes when the whole range passes. A material with no listed figure does not pass:
the workshop will not promise what it has not read."""

import materials


def at_least(prop, limit):
    return ("min", prop, limit)


def at_most(prop, limit):
    return ("max", prop, limit)


def family(*ids):
    return ("family", ids)


CLEAR = ("clear",)
INSULATOR = ("insulator",)


def passes(mid, rule):
    kind = rule[0]
    if kind == "family":
        return materials.BY_ID[mid]["family"] in rule[1]
    if kind in ("clear", "insulator"):
        return materials.flag(mid, kind)
    pair = materials.value(mid, rule[1])
    if pair is None:
        return False
    return pair[0] >= rule[2] if kind == "min" else pair[1] <= rule[2]


def words(rule):
    """The rule in plain words, as the brief card shows it."""
    kind = rule[0]
    if kind == "family":
        return "Made of: " + " or ".join(materials.FAMILIES[f][0].lower() for f in rule[1])
    if kind == "clear":
        return "See-through"
    if kind == "insulator":
        return "An electrical insulator"
    label = materials.PROPS[rule[1]][0]
    return "%s %s %s" % (label, "at least" if kind == "min" else "at most", materials.amount(rule[2], rule[2], rule[1]))


def reason(mid, rule):
    """What the material's own figure says about one rule: the sentence shown in the verdict."""
    kind, who = rule[0], materials.name(mid)
    if kind == "family":
        return "%s is in the %s family." % (who, materials.FAMILIES[materials.BY_ID[mid]["family"]][0].lower())
    if kind == "clear":
        return "%s is listed as see-through." % who if materials.flag(mid, "clear") else "No source on the shelf calls %s see-through." % who
    if kind == "insulator":
        if materials.flag(mid, "insulator"):
            return "%s is listed as an insulator." % who
        if materials.value(mid, "conductivity"):
            return "%s conducts electricity (%s)." % (who, materials.shown(mid, "conductivity"))
        return "No source on the shelf calls %s an insulator." % who
    prop = rule[1]
    if materials.value(mid, prop) is None:
        return "No listed figure for the %s of %s, so the workshop cannot promise it." % (materials.PROPS[prop][0].lower(), who)
    bound = "%s %s" % ("at least" if kind == "min" else "at most", materials.amount(rule[2], rule[2], prop))
    verdict = "meets the limit" if passes(mid, rule) else ("is under the limit" if kind == "min" else "is over the limit")
    return "%s: %s, which %s (%s)." % (who, materials.shown(mid, prop), verdict, bound)
