"""Assembly Line -- the 36 orders and the Free Floor, looked up by id."""

import line
import orders
import parts

FREE_ID = "free"
ORDERS = {o["id"]: o for o in orders.ORDERS}
IDS = tuple(o["id"] for o in orders.ORDERS)
TOTAL = len(IDS)
METRICS = ("parts", "space", "cost")
MEDALS = {"parts": "Lean", "space": "Compact", "cost": "Thrifty"}
UNITS = {"parts": "pieces", "space": "squares", "cost": "coins"}

# The Free Floor: every raw stock, every piece, and anything may go to the dock.
FREE = {"id": FREE_ID, "name": "Free Floor", "target": None, "w": 7, "h": 6, "dock": 20, "pillars": (),
        "feeders": ((0, 1, "block"), (7, 1, "sheet"), (28, 1, "wire"), (35, 1, "cloth")), "tools": parts.TOOL_IDS, "targets": None, "refs": None}


def known(fid):
    return isinstance(fid, str) and (fid == FREE_ID or fid in ORDERS)


def get(fid):
    return FREE if fid == FREE_ID else ORDERS[fid]


def floor(fid):
    o = get(fid)
    return {"w": o["w"], "h": o["h"], "feeders": o["feeders"], "dock": o["dock"], "pillars": set(o["pillars"])}


def decode(fid, code):
    return line.decode(floor(fid), code, get(fid)["tools"])


def run(fid, layout):
    o = get(fid)
    return line.run(floor(fid), layout, o["target"], free=fid == FREE_ID)


def medals_of(fid, layout):
    """The medals a working design reaches, in METRICS order."""
    targets = get(fid)["targets"]
    if not targets:
        return []
    return [m for m, have, want in zip(METRICS, line.figures(layout), targets) if have <= want]


def chapter_of(fid):
    return 0 if fid == FREE_ID else int(fid[1])


def chapter_ids(number):
    return tuple(i for i in IDS if chapter_of(i) == number)
