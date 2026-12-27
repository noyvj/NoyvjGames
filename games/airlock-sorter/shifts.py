"""Airlock Sorter -- the twelve shifts. All are open from the start. Every line of every card can be reached and every line changes some
answer (tests/test_shifts.py tries every possible parcel)."""

WATCHES = (
    {"id": "early", "title": "Early watch", "shows": (), "blurb": "Kinds and warning marks. The coffee is still hot."},
    {"id": "middle", "title": "Middle watch", "shows": ("stamp",), "blurb": "The dock office starts stamping things. Sometimes."},
    {"id": "night", "title": "Night watch", "shows": ("stamp", "weight"), "blurb": "Lights low, scales on. The heavy freight arrives."},
)


def _shift(sid, watch, title, note, *rules):
    return {"id": sid, "watch": watch, "title": title, "note": note, "rules": tuple(rules)}


SHIFTS = (
    _shift("e1", "early", "First Light", "One thing to look for.",
           ({"mark": "leaking"}, "airlock"),
           ({}, "stores")),
    _shift("e2", "early", "Breakfast Run", "Something in this delivery will not stop humming.",
           ({"mark": "leaking"}, "airlock"),
           ({"mark": "humming"}, "lab"),
           ({}, "stores")),
    _shift("e3", "early", "Cold Chain", "Frozen food is fine. Frozen anything else is a question.",
           ({"kind": "food", "mark": "frozen"}, "stores"),
           ({"mark": "frozen"}, "lab"),
           ({"mark": "glowing"}, "airlock"),
           ({}, "stores")),
    _shift("e4", "early", "Return Day", "The tug is waiting and almost everything goes back on it.",
           ({"mark": "leaking"}, "lab"),
           ({"kind": "seeds"}, "stores"),
           ({"kind": "mail"}, "stores"),
           ({}, "airlock")),
    _shift("m1", "middle", "Dock Stamps", "No stamp, no shelf.",
           ({"stamp": False}, "lab"),
           ({"mark": "leaking"}, "airlock"),
           ({}, "stores")),
    _shift("m2", "middle", "Galley Order", "The cook will not take food on trust.",
           ({"mark": "leaking"}, "airlock"),
           ({"kind": "food", "stamp": False}, "airlock"),
           ({"mark": "glowing"}, "lab"),
           ({}, "stores")),
    _shift("m3", "middle", "Greenhouse Day", "Stamped seeds go straight through, whatever they are doing.",
           ({"kind": "seeds", "stamp": True}, "stores"),
           ({"kind": "seeds"}, "lab"),
           ({"mark": "humming"}, "airlock"),
           ({"stamp": False}, "lab"),
           ({}, "stores")),
    _shift("m4", "middle", "Spare Parts", "Odd parts are the lab's favourite thing.",
           ({"kind": "parts", "mark": "any"}, "lab"),
           ({"mark": "any"}, "airlock"),
           ({"kind": "parts", "stamp": False}, "lab"),
           ({}, "stores")),
    _shift("n1", "night", "Heavy Lifting", "The big ones get opened.",
           ({"over": 20}, "lab"),
           ({"mark": "leaking"}, "airlock"),
           ({}, "stores")),
    _shift("n2", "night", "Thin Envelopes", "Light mail is mail. Heavy mail is a surprise.",
           ({"kind": "mail", "under": 10}, "stores"),
           ({"kind": "mail"}, "lab"),
           ({"mark": "glowing"}, "airlock"),
           ({}, "stores")),
    _shift("n3", "night", "Long Shadow", "The night supervisor wrote this card in a hurry.",
           ({"mark": "leaking"}, "airlock"),
           ({"stamp": False, "over": 20}, "airlock"),
           ({"stamp": False}, "lab"),
           ({"mark": "frozen"}, "lab"),
           ({}, "stores")),
    _shift("n4", "night", "Last Cycle", "Everything you have learned, one more time.",
           ({"kind": "food", "mark": "glowing"}, "airlock"),
           ({"kind": "parts", "over": 30}, "lab"),
           ({"mark": "any", "stamp": True}, "lab"),
           ({"mark": "any"}, "airlock"),
           ({}, "stores")),
)

BY_ID = {s["id"]: s for s in SHIFTS}
WATCH_BY_ID = {w["id"]: w for w in WATCHES}
TOTAL = len(SHIFTS)


def shows(shift):
    return WATCH_BY_ID[shift["watch"]]["shows"]


def number(shift_id):
    return [s["id"] for s in SHIFTS].index(shift_id) + 1
