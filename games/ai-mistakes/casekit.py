"""How a case is written. Data only: no rules live here.

A case is a dict: id, chapter, title, story, question, model, labels, features, train, input, truth ("unsure" when a careful person could
not say), kind (None for a case where Pip is fine), choices (the kinds offered), fix (the one change that shows the cause), spares (examples
the player may add), nudge, hint, look (ids the hint highlights), why. Feature kinds: "real" is part of the thing itself, "scene" is about
the photo or place, "leak" was written by someone who already knew the answer. The player is never told which is which.
"""

UNSURE = "unsure"


def feat(fid, label, kind="real"):
    return {"id": fid, "label": label, "kind": kind}


def ex(eid, name, values, label, **extra):
    """An example with feature values given in feature order."""
    out = {"id": eid, "name": name, "values": values, "label": label}
    out.update(extra)
    return out


def said(eid, text, label, **extra):
    """A sentence example for the word counter."""
    out = {"id": eid, "name": text, "text": text, "label": label}
    out.update(extra)
    return out


def thing(name, values, **extra):
    """The new input: name and feature values in order."""
    out = {"name": name, "values": values}
    out.update(extra)
    return out


def sentence(text, **extra):
    out = {"name": text, "text": text}
    out.update(extra)
    return out


def case(cid, title, **kw):
    """Turn value tuples into {feature id: value} and fill the optional fields."""
    features = kw.get("features", [])
    ids = [f["id"] for f in features]

    def named(item):
        if "values" not in item:
            return item
        if len(item["values"]) != len(ids):
            raise ValueError("%s: %s has %d values for %d features" % (cid, item["name"], len(item["values"]), len(ids)))
        return dict(item, values=dict(zip(ids, item["values"])))

    out = {"id": cid, "title": title, "features": features, "kind": None, "fix": None, "spares": [], "changed": "", "note": "", "look": []}
    out.update(kw)
    out["train"] = [named(e) for e in out["train"]]
    out["spares"] = [named(e) for e in out["spares"]]
    out["input"] = named(out["input"])
    return out
