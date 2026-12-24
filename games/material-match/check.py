"""Material Match -- judging a pick. Pure functions of a brief and the materials table: the same pick always gets the
same verdict.

A brief has one to three parts. Each part has rules and, sometimes, a ranking ("best": (property, "low" or "high")):
among the materials that pass the rules and can take part in a valid set, only the lightest (or stiffest, and so on)
is accepted. A pick of two parts can also carry pair rules:

    ("differ", prop, factor)    one part's figure is at least `factor` times the other's
    ("one_conductor",)          the two must not both conduct electricity
    ("families",)               the two must come from different families"""

import itertools

import materials
import rules


def candidates(part):
    """Every material that passes all of a part's rules, ranking aside."""
    return [m for m in materials.IDS if all(rules.passes(m, r) for r in part["need"])]


def pair_passes(rule, mids):
    a, b = mids[0], mids[1]
    if rule[0] == "differ":
        va, vb = materials.value(a, rule[1]), materials.value(b, rule[1])
        if va is None or vb is None:
            return False
        return va[0] >= rule[2] * vb[1] or vb[0] >= rule[2] * va[1]
    if rule[0] == "one_conductor":
        return not (materials.value(a, "conductivity") and materials.value(b, "conductivity"))
    return materials.BY_ID[a]["family"] != materials.BY_ID[b]["family"]


def pair_words(rule, parts):
    names = " and ".join(p["name"].lower() for p in parts)
    if rule[0] == "differ":
        return "The %s: one's %s at least %s times the other's" % (names, materials.PROPS[rule[1]][0].lower(), materials.number(rule[2]))
    if rule[0] == "one_conductor":
        return "The %s must not both conduct electricity" % names
    return "The %s must come from different families" % names


def valid_sets(brief):
    """Every way to fill the parts that meets all rules and pair rules (rankings not yet applied)."""
    pools = [candidates(p) for p in brief["parts"]]
    out = []
    for combo in itertools.product(*pools):
        if len(combo) == 1 or all(pair_passes(r, combo) for r in brief.get("pair", ())):
            out.append(combo)
    return out


def rank_value(mid, best):
    """The worst-case figure used to order materials: the high end when low is wanted, the low end when high is."""
    pair = materials.value(mid, best[0])
    if pair is None:
        return None
    return pair[1] if best[1] == "low" else pair[0]


def winners(brief):
    """part index -> the best material(s) for each ranked part."""
    sets = valid_sets(brief)
    out = {}
    for i, part in enumerate(brief["parts"]):
        best = part.get("best")
        if not best:
            continue
        scored = {s[i]: rank_value(s[i], best) for s in sets}
        scored = {m: v for m, v in scored.items() if v is not None}
        if scored:
            top = min(scored.values()) if best[1] == "low" else max(scored.values())
            out[i] = sorted(m for m, v in scored.items() if v == top)
    return out


def best_words(best):
    prop = best[0]
    ends = {("density", "low"): "lightest", ("density", "high"): "heaviest", ("stiffness", "high"): "stiffest",
            ("heat", "high"): "takes the most heat", ("strength", "high"): "strongest"}
    return ends.get(best) or "%s %s" % ("lowest" if best[1] == "low" else "highest", materials.PROPS[prop][0].lower())


def judge(brief, picks):
    """picks: part id -> material id. -> {"cleared", "parts": [{id, mid, ok, met, lines}], "pair": [{ok, text}]}"""
    top = winners(brief)
    result, filled = [], []
    for i, part in enumerate(brief["parts"]):
        mid = picks.get(part["id"])
        if mid not in materials.BY_ID:
            result.append({"id": part["id"], "mid": None, "ok": False, "lines": [{"ok": False, "text": "Nothing is on this part yet."}]})
            continue
        filled.append(mid)
        lines = [{"ok": rules.passes(mid, r), "text": rules.reason(mid, r)} for r in part["need"]]
        ok = all(line["ok"] for line in lines)
        if ok and part.get("best"):
            good = mid in top.get(i, [])
            word = best_words(part["best"])
            text = ("%s is the %s that will do." % (materials.name(mid), word) if good else
                    "%s meets every limit, but the brief asks for the %s that will do, and another one beats it." % (materials.name(mid), word))
            lines.append({"ok": good, "text": text})
            ok = good
        result.append({"id": part["id"], "mid": mid, "ok": ok, "lines": lines})
    pair = []
    for rule in brief.get("pair", ()):
        ok = len(filled) == len(brief["parts"]) and pair_passes(rule, filled)
        pair.append({"ok": ok, "text": pair_words(rule, brief["parts"])})
    cleared = all(p["ok"] for p in result) and all(p["ok"] for p in pair)
    return {"cleared": cleared, "parts": result, "pair": pair}
