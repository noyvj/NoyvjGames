"""Lexis side room -- unpack the crate (R4-PX-24): put each thing where the labels say, reading the signs.

Every spot in the lab carries a label in a world's own writing. A planet 2 label names one thing; a planet 3
label can ask for several, or for nothing at all. A check says how many spots are right, never which.
"""

from bridge import Stock, react
from roomkit import clean_done, done_ids, drawn, mark_done, merge_done

ID, TITLE, NEEDS = "crate", "Unpack the crate", "compound"
BLURB = "Read each label in the lab and put the right things there. Nothing is timed and nothing breaks."

SPOTS = ("Top shelf", "Middle shelf", "Bottom shelf", "Workbench", "Window ledge", "Floor mat")
CRATES = (
    ("ko", "mu", "tu"),
    ("to", "ku", "mo", "mu"),
    ("tu", "ko", "to", "ku"),
    ("mu", "tu", "mo", "ko", "ku"),
    ("ku p 0011", "mo", "tu n"),
    ("to p 0010", "mu n", "ko p 0101", "tu"),
    ("mo p 0100", "ku", "to n", "mu p 0010", "ko"),
    ("tu p 0110", "ko n", "mu p 0011", "to", "mo n", "ku p 0010"),
)
IDS = tuple("crate%d" % (i + 1) for i in range(len(CRATES)))
THINGS = ("small water", "big water", "small grain", "big grain", "small fire", "big fire")


def wanted(label):
    """(thing, how many) a label asks for: ("", 0) for an empty spot."""
    items = react(label, Stock()).stock.items
    return (items[0][0], items[0][1]) if items else ("", 0)


def _is_bridge(crate):
    return any(" " in label for label in CRATES[crate])


def clean(raw):
    return clean_done(raw, IDS)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID)), len(CRATES)


def view(ctx):
    done = done_ids(ctx, ID)
    crates = []
    for i, (key, labels) in enumerate(zip(IDS, CRATES)):
        if _is_bridge(i) and not ctx.state.contact.get("bridge"):
            continue
        entry = {"id": key, "done": key in done, "counted": _is_bridge(i),
                 "spots": [{"name": SPOTS[n], "label": [drawn(w) for w in label.split()]} for n, label in enumerate(labels)]}
        if entry["done"]:
            for spot, label in zip(entry["spots"], labels):
                thing, count = wanted(label)
                spot["holds"] = "%d %s" % (count, thing) if thing else "nothing"
        crates.append(entry)
    return {"crates": crates, "things": list(THINGS)}


def act(ctx, op, request):
    """op "place" {crate, placed: [[thing or "", count], ...]} -> {crate, right, total}."""
    key, placed = str(request.get("crate", "")), request.get("placed")
    if op != "place" or key not in IDS or not isinstance(placed, list):
        return None
    index = IDS.index(key)
    if _is_bridge(index) and not ctx.state.contact.get("bridge"):
        return None
    labels = CRATES[index]
    right = 0
    for label, got in zip(labels, placed):
        thing, count = wanted(label)
        if isinstance(got, list) and len(got) == 2 and got[0] == thing and (not thing or not _is_bridge(index) or got[1] == count):
            right += 1
    if right == len(labels) == len(placed):
        mark_done(ctx, ID, key)
    return {"crate": key, "right": right, "total": len(labels)}
