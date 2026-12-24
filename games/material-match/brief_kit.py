"""Material Match -- the small constructors the brief files are written with."""


def part(pid, name, need, best=None, art="block"):
    out = {"id": pid, "name": name, "need": tuple(need), "art": art}
    if best:
        out["best"] = best
    return out


def view(who, says, source):
    """One point of view: who is speaking, what they care about here, and the source of the fact they lean on."""
    return {"who": who, "says": says, "source": source}


def brief(bid, title, story, parts, answer, nudge, pair=(), views=()):
    out = {"id": bid, "title": title, "story": story, "parts": tuple(parts), "answer": dict(answer), "nudge": nudge}
    if pair:
        out["pair"] = tuple(pair)
    if views:
        out["views"] = tuple(views)
    return out
