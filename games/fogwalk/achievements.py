"""Fogwalk -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All are read from the facts in the save. None is hidden, none needs luck or speed, every one shows a number and none can be lost."""

import landmarks

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_light", "First Find", "Catalogue your first landmark.", "entries", 1),
    ("half_catalogue", "Half the Book", "Catalogue 24 landmarks.", "entries", 24),
    ("full_catalogue", "The Whole Book", "Catalogue all 48 landmarks.", "entries", landmarks.TOTAL),
    ("tall_things", "Looking Up", "Catalogue all 12 tall landmarks.", "tall", landmarks.count("tall")),
    ("wide_eyes", "Wide Eyes", "Catalogue all 8 wide landmarks.", "wide", landmarks.count("wide")),
    ("both_of_them", "Both of Them", "Catalogue all 8 twin landmarks.", "twin", landmarks.count("twin")),
    ("in_the_dark", "Kept in the Dark", "Catalogue all 8 faint landmarks.", "faint", landmarks.count("faint")),
    ("first_valley", "A Valley Known", "Catalogue every landmark of one valley.", "valleys", 1),
    ("every_valley", "Every Valley", "Catalogue every landmark of all 12 valleys.", "valleys", 12),
    ("first_chart", "No Fog Left", "Chart every square of one valley.", "charted", 1),
    ("whole_map", "The Great Map", "Chart every square of all 12 valleys.", "charted", 12),
    ("light_step", "Light Step", "Catalogue three valleys within their lantern mark.", "light", 3),
    ("own_way", "My Own Way", "Catalogue five valleys with no suggestion.", "unaided", 5),
    ("night_walker", "Night Walker", "Finish a Night walk.", "walks", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def facts(catalogue, stars, charted, walks):
    """`catalogue` is a set of landmark ids, `stars` {valley id: {"light", "unaided"}}, `charted` a set of valley ids."""
    out = {rule: sum(1 for i in catalogue if landmarks.BY_ID[i]["rule"] == rule) for rule in landmarks.RULE_WORD}
    out.update(entries=len(catalogue), valleys=len(stars), charted=len(charted), walks=walks,
               light=sum(1 for s in stars.values() if s.get("light")), unaided=sum(1 for s in stars.values() if s.get("unaided")))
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
