"""Pattern Match -- the three-goals strip: the next three achievements not yet earned, each with its count and bar."""

import achievements


def next_goals(facts, count=3):
    open_ones = [a for a in achievements.view(facts) if not a["earned"]]
    # The nearest first (by share done), ties in manifest order, so the strip shows things within reach.
    open_ones.sort(key=lambda a: -a["have"] / a["need"])
    return [{"id": a["id"], "label": a["label"], "description": a["description"], "have": a["have"], "need": a["need"]} for a in open_ones[:count]]
