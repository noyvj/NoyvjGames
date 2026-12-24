"""The Fix step: one change to the training pile (remove, relabel or add one example), then Pip runs again. Pure: the case is never edited.

A change is None or {"op": "remove" | "relabel" | "add", "id": example id, "label": new label (relabel only)}.
"""

import models


def next_label(case, example, current):
    """What the Relabel button does: go to the next answer in the list (from `current`), wrapping round."""
    labels = case["labels"]
    return labels[(labels.index(current) + 1) % len(labels)]


def clean(case, change):
    """A saved or requested change checked against the case; None if it means nothing."""
    if not isinstance(change, dict):
        return None
    op, eid = change.get("op"), change.get("id")
    if op == "add":
        return {"op": op, "id": eid} if any(e["id"] == eid for e in case["spares"]) else None
    example = next((e for e in case["train"] if e["id"] == eid), None)
    if example is None:
        return None
    if op == "remove":
        return {"op": op, "id": eid}
    if op == "relabel":
        label = change.get("label")
        if label in case["labels"] and label != example["label"]:
            return {"op": op, "id": eid, "label": label}
    return None


def apply(case, change):
    """The training pile with the change made (a new list)."""
    change = clean(case, change)
    train = list(case["train"])
    if change is None:
        return train
    if change["op"] == "add":
        return train + [next(e for e in case["spares"] if e["id"] == change["id"])]
    if change["op"] == "remove":
        return [e for e in train if e["id"] != change["id"]]
    return [dict(e, label=change["label"]) if e["id"] == change["id"] else e for e in train]


def run(case, change):
    return models.run(case, apply(case, change))


def stored(case):
    """The case's own proving change in full (relabel gets its label filled in)."""
    fx = case["fix"]
    if not fx:
        return None
    if fx["op"] == "relabel" and "label" not in fx:
        example = next(e for e in case["train"] if e["id"] == fx["id"])
        return dict(fx, label=example.get("really") or next_label(case, example, example["label"]))
    return dict(fx)


def describe(case, change):
    """The change in words."""
    change = clean(case, change)
    if change is None:
        return ""
    pool = case["spares"] if change["op"] == "add" else case["train"]
    name = next(e["name"] for e in pool if e["id"] == change["id"])
    if change["op"] == "add":
        return "add the example '%s'" % name
    if change["op"] == "remove":
        return "remove the example '%s'" % name
    return "change the label on '%s' to %s" % (name, change["label"])
