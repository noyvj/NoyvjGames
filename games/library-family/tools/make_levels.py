"""Write levels.py: seeded names on hand-drawn tree shapes, with records added until exactly one filling fits and none is spare.
Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import kin  # noqa: E402

NAMES = ["Ada", "Bren", "Cole", "Dara", "Elin", "Fen", "Gil", "Hale", "Ivy", "Jory", "Kit", "Lark", "Moss", "Nim", "Oren", "Pia", "Quin",
         "Rue", "Sage", "Tam", "Una", "Vesh", "Wren", "Yara", "Zeb"]

# A person is (married?, [children]). The founder always married.
ONE = (False, [])


def couple(*children):
    return (True, list(children))


# (chapter title, blurb, shapes, how much each kind of record is preferred, [(id, family, quest name, quest)])
CHAPTERS = [
    ("Small households", "Two parents and their children.",
     [couple(ONE, ONE), couple(ONE, ONE, ONE), couple(ONE, ONE), couple(ONE, ONE, ONE), couple(couple(), ONE), couple(couple(), ONE, ONE)],
     {"founder": 3, "married": 4, "child": 5, "older": 5, "sibling": 2, "married_in": 1, "childless": 1, "children": 1, "grandchild": 1, "cousin": 1, "pibling": 1},
     [("a1", "Ashby", "The Ashby kettle", "Find the copper kettle the family left in the stream."),
      ("a2", "Fernley", "The Fernley gate", "Hang the Fernley garden gate again."),
      ("a3", "Oakes", "The Oakes bench", "Carry the long bench back to the hall."),
      ("a4", "Penhallow", "The Penhallow lamp", "Relight the lamp at the Penhallow corner."),
      ("a5", "Rushmere", "The Rushmere nets", "Mend the eel nets by the pond."),
      ("a6", "Thistlewood", "The Thistlewood quilt", "Gather the squares of an unfinished quilt.")]),
    ("A second roof", "One child has a family of their own.",
     [couple(couple(ONE), ONE), couple(ONE, couple(ONE)), couple(couple(ONE, ONE), ONE), couple(ONE, couple(ONE, ONE)), couple(couple(ONE), ONE, ONE),
      couple(ONE, couple(ONE), ONE)],
     {"founder": 2, "married": 3, "child": 4, "older": 4, "sibling": 2, "married_in": 1, "childless": 2, "children": 2, "grandchild": 3, "cousin": 1, "pibling": 3},
     [("b1", "Birchall", "The Birchall seeds", "Sow the jar of old beans in the south bed."),
      ("b2", "Coldwell", "The Coldwell pail", "Sink a new pail in the far well."),
      ("b3", "Dunmore", "The Dunmore cart", "Put a wheel back on the handcart."),
      ("b4", "Elderfield", "The Elderfield press", "Set the cider press turning."),
      ("b5", "Gorse", "The Gorse stile", "Rebuild the stile on the ridge path."),
      ("b6", "Hollins", "The Hollins bell rope", "Twist a new rope for the hall bell.")]),
    ("Cousins", "Two of the children have families.",
     [couple(couple(ONE), couple(ONE)), couple(couple(ONE, ONE), couple(ONE)), couple(couple(ONE), couple(ONE, ONE)),
      couple(couple(ONE), ONE, couple(ONE)), couple(couple(ONE, ONE), couple(ONE)), couple(couple(ONE), couple(ONE, ONE))],
     {"founder": 2, "married": 3, "child": 3, "older": 3, "sibling": 1, "married_in": 1, "childless": 2, "children": 3, "grandchild": 3, "cousin": 4, "pibling": 4},
     [("c1", "Ivesdale", "The Ivesdale bees", "Bring the two hives through the winter."),
      ("c2", "Juniper", "The Juniper smoke house", "Light the smoke house again."),
      ("c3", "Kestrel", "The Kestrel weathervane", "Raise the weathervane over the barn."),
      ("c4", "Larchmont", "The Larchmont sled", "Sand the runners of the winter sled."),
      ("c5", "Mallow", "The Mallow loom", "Thread the loom in the loft."),
      ("c6", "Nettlecombe", "The Nettlecombe ford", "Set new stepping stones at the ford.")]),
    ("A wide table", "Three children, and grandchildren on more than one side.",
     [couple(couple(ONE), ONE, couple(ONE)), couple(couple(ONE, ONE), ONE, couple(ONE)), couple(ONE, couple(ONE), couple(ONE, ONE)),
      couple(couple(ONE), couple(ONE, ONE), ONE), couple(couple(ONE, ONE), ONE, couple(ONE)), couple(couple(ONE), ONE, couple(ONE, ONE))],
     {"founder": 1, "married": 3, "child": 2, "older": 3, "sibling": 2, "married_in": 1, "childless": 2, "children": 3, "grandchild": 4, "cousin": 4, "pibling": 4},
     [("d1", "Orrell", "The Orrell chimes", "Hang the wind chimes where the lost can hear them."),
      ("d2", "Pennywell", "The Pennywell bridge", "Replace the rail on the old bridge."),
      ("d3", "Quarrie", "The Quarrie hearthstone", "Haul the carved hearthstone home."),
      ("d4", "Rowanby", "The Rowanby orchard", "Prune the trees the Rowanbys planted."),
      ("d5", "Sallow", "The Sallow baskets", "Cut willow and weave the winter baskets."),
      ("d6", "Tansy", "The Tansy herb wall", "Restring the drying herbs.")]),
    ("Four generations", "The oldest families, down to the great-grandchildren.",
     [couple(couple(couple(ONE)), ONE), couple(ONE, couple(couple(ONE), ONE)), couple(couple(couple(ONE), ONE), couple()),
      couple(couple(ONE), couple(couple(ONE))), couple(couple(couple(ONE)), ONE, ONE), couple(couple(couple(ONE), ONE), couple(ONE))],
     {"founder": 1, "married": 3, "child": 3, "older": 3, "sibling": 2, "married_in": 2, "childless": 2, "children": 3, "grandchild": 5, "cousin": 3, "pibling": 4},
     [("e1", "Underhill", "The Underhill cellar", "Clear the cellar under the hill."),
      ("e2", "Vellacott", "The Vellacott clock", "Set the long clock going."),
      ("e3", "Wintering", "The Wintering stove", "Black and relight the great stove."),
      ("e4", "Yarrow", "The Yarrow path", "Mark the path to the high meadow."),
      ("e5", "Zellwood", "The Zellwood chest", "Find the key to the founder's chest."),
      ("e6", "Amberly", "The Amberly beacon", "Build the beacon that calls them home.")]),
]


def build(shape):
    tree = []

    def add(person, born):
        here = len(tree)
        tree.append([born, None])
        married, children = person
        if married:
            tree.append([None, here])
        for child in children:
            add(child, here)

    add(shape, None)
    return tree


def candidates(tree, answer):
    where = {name: place for place, name in enumerate(answer)}
    count, out = len(tree), []
    for a in range(count):
        out += [["founder", a], ["married_in", a], ["childless", a]]
        out += [["children", a, n] for n in (1, 2, 3, 4)]
        out += [[kind, a, b] for kind in kin.TWO_NAMES for b in range(count) if b != a and (kind not in ("married", "sibling", "cousin") or a < b)]
    return [r for r in out if kin.holds(tree, r, where)]


def make(rng, tree, weights):
    count = len(tree)
    for _ in range(200):
        answer = list(range(count))
        rng.shuffle(answer)
        pool = candidates(tree, answer)
        by_kind = {}
        for r in pool:
            by_kind.setdefault(r[0], []).append(r)
        chosen = []
        found = kin.solutions(tree, chosen)
        while len(found) > 1:
            kinds = sorted(k for k in by_kind if by_kind[k])
            if not kinds:
                break
            kind = rng.choices(kinds, [weights[k] for k in kinds])[0]
            record = by_kind[kind].pop(rng.randrange(len(by_kind[kind])))
            if sum(r[0] == kind for r in chosen) >= (1 if kind in kin.ONE_NAME else 5):
                continue
            where = [{name: p for p, name in enumerate(s)} for s in found]
            other = next((w for s, w in zip(found, where) if s != answer), None)
            if other is not None and kin.holds(tree, record, other):
                continue                                             # it would not rule out the rival filling
            chosen.append(record)
            found = kin.solutions(tree, chosen)
        if found != [answer]:
            continue
        for record in sorted(chosen, key=lambda r: weights[r[0]] + rng.random()):
            trimmed = [r for r in chosen if r is not record]
            if len(kin.solutions(tree, trimmed)) == 1:
                chosen = trimmed
        if len(chosen) > count + 2:
            continue
        rng.shuffle(chosen)
        return chosen, answer
    raise SystemExit("no records found")


def main():
    rng, out = random.Random(930), []
    for title, blurb, shapes, weights, families in CHAPTERS:
        levels = []
        for shape, (lid, family, quest_name, quest) in zip(shapes, families):
            tree = build(shape)
            records, answer = make(rng, tree, weights)
            names = sorted(rng.sample(NAMES, len(tree)))
            levels.append({"id": lid, "name": "The %s family" % family, "reward": quest_name, "quest": quest, "tree": tree, "names": names,
                           "records": records, "answer": answer})
            print(lid, len(tree), "places", len(records), "records", flush=True)
        out.append({"title": title, "blurb": blurb, "levels": levels})
    lines = ['"""Family Tree\'s families. Generated by tools/make_levels.py: do not edit by hand. The fields are explained in kin.py."""', "", "CHAPTERS = ["]
    for chapter in out:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(chapter["title"]), json.dumps(chapter["blurb"])))
        for lv in chapter["levels"]:
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lv["id"]), json.dumps(lv["name"]), json.dumps(lv["reward"])))
            lines.append('         "quest": %s,' % json.dumps(lv["quest"]))
            for key in ("tree", "names", "records", "answer"):
                text = json.dumps(lv[key]).replace("null", "None")
                lines.append('         "%s": %s%s' % (key, text, "}," if key == "answer" else ","))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
