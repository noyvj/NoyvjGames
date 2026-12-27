"""Assembly Line -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All are read from the facts in the save. None is hidden, none needs luck or speed, every one shows a number and none can be lost."""

import floors
import parts

GRAND = floors.chapter_ids(6)

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_toy", "First Delivery", "Deliver your first toy.", "toys", 1),
    ("six_toys", "Shelf Started", "Deliver six different toys.", "toys", 6),
    ("full_shelf", "Full Shelf", "Deliver all 36 toys.", "toys", floors.TOTAL),
    ("first_medal", "First Ribbon", "Earn any medal.", "medals", 1),
    ("lean_ten", "Lean Hand", "Earn ten Lean medals.", "parts", 10),
    ("compact_ten", "Tidy Floor", "Earn ten Compact medals.", "space", 10),
    ("thrifty_ten", "Careful Purse", "Earn ten Thrifty medals.", "cost", 10),
    ("triple", "Three Ribbons", "Hold all three medals on one order.", "triple", 1),
    ("all_medals", "Master of the Works", "Earn all 108 medals.", "medals", 3 * floors.TOTAL),
    ("three_ways", "Three Ways", "Keep three different designs for one order.", "ways", 3),
    ("thick_book", "Thick Design Book", "Keep 25 designs in the Design Book.", "designs", 25),
    ("cabinet", "Every Shape", "Make every shape in the Parts Cabinet.", "shapes", len(parts.SHAPES)),
    ("own_work", "Own Work", "Deliver ten toys without taking a suggestion.", "own", 10),
    ("grand", "Grand Works", "Deliver all six Grand toys.", "grand", len(GRAND)),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def facts(medals, own, book, cabinet):
    out = {"toys": len(medals), "medals": sum(len(v) for v in medals.values()), "triple": sum(1 for v in medals.values() if len(v) == 3),
           "ways": max([len(v) for k, v in book.items() if k != floors.FREE_ID] or [0]), "designs": sum(len(v) for v in book.values()),
           "shapes": len(cabinet), "own": len(own), "grand": sum(1 for i in GRAND if i in medals)}
    for metric in floors.METRICS:
        out[metric] = sum(1 for v in medals.values() if metric in v)
    return out


def earned(values):
    """The ids earned right now, in manifest order."""
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if values.get(fact, 0) >= need]


def view(values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def next_goals(values, count=3):
    return [a for a in view(values) if not a["earned"]][:count]


def summary(values):
    n = len(earned(values))
    return {"earned": n, "total": TOTAL, "text": "%d of %d achievements earned" % (n, TOTAL)}
