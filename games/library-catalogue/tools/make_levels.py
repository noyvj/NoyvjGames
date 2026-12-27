"""Write levels.py: seeded random books and records, kept only when exactly one shelf order fits them and no record is spare.
Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from itertools import combinations
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import shelf  # noqa: E402

AUTHORS = ["Ada Fenn", "Orrin Vale", "Tibby Marsh", "Wren Holt", "Joss Pike", "Mara Quill"]
COLOURS = ["red", "green", "blue", "ochre", "grey", "plum", "cream"]
TITLES = {
    "bees": ["The Night Hive", "Smoke and Honey"], "wells": ["The Cold Well", "Sounding Deep"], "lanterns": ["Lantern Care", "A Wick Kept Low"],
    "moss": ["Moss Almanac", "Green on Stone"], "knots": ["Rope and Knot", "The Seventh Hitch"], "salt": ["Salt Winter", "Curing Days"],
    "foxes": ["A Fox in Snow", "Red at the Gate"], "stars": ["Small Skies", "The North Window"], "bread": ["Ash Loaves", "The Slow Oven"],
    "owls": ["Owl Hours", "Three Calls"], "rivers": ["Ford and Ferry", "The Stream Book"], "seeds": ["Saved Seed", "Under Frost"],
}
# (chapter title, blurb, books, how many records may name a place, names)
CHAPTERS = [
    ("The returns cart", "Four books, a few plain records.", 4, 1,
     [("a1", "Returns Cart", "Returns shelf"), ("a2", "Door Shelf", "Doorway shelf"), ("a3", "Stool Height", "Low shelf"),
      ("a4", "Lamp Corner", "Lamp shelf"), ("a5", "Window Seat", "Window shelf")]),
    ("The long wall", "Five books. Some share a colour or an author.", 5, 1,
     [("b1", "Long Wall", "Wall shelf"), ("b2", "Chimney Side", "Chimney shelf"), ("b3", "Ladder Bay", "Ladder shelf"),
      ("b4", "Map Table", "Table shelf"), ("b5", "Back Step", "Step shelf")]),
    ("The upper gallery", "Six books, and records that speak of more than one.", 6, 1,
     [("c1", "Gallery Rail", "Gallery shelf"), ("c2", "Owl Perch", "Rafter shelf"), ("c3", "North Alcove", "Alcove shelf"),
      ("c4", "Reading Desk", "Desk shelf"), ("c5", "Stair Head", "Stair shelf")]),
    ("The locked case", "Seven books. Nothing names its place outright.", 7, 0,
     [("d1", "Locked Case", "Glass shelf"), ("d2", "Founder's Box", "Founder's shelf"), ("d3", "Oak Press", "Oak shelf"),
      ("d4", "Cellar Stair", "Dry shelf"), ("d5", "The Last Bay", "Catalogue shelf")]),
]


def make_books(rng, n):
    subjects = rng.sample(sorted(TITLES), rng.randint(max(3, n - 2), n - 1))
    subjects += [rng.choice(subjects) for _ in range(n - len(subjects))]
    colours = rng.sample(COLOURS, max(3, n - 2))
    colours += [rng.choice(colours) for _ in range(n - len(colours))]
    authors = rng.sample(AUTHORS, max(2, n - 3))
    authors += [rng.choice(authors) for _ in range(n - len(authors))]
    rng.shuffle(colours)
    rng.shuffle(authors)
    used, books = set(), []
    for s, c, a in zip(subjects, colours, authors):
        free = [t for t in TITLES[s] if t not in used]
        if not free:
            return None
        title = rng.choice(free)
        used.add(title)
        books.append({"title": title, "author": a, "colour": c, "subject": s})
    looks = {(b["author"], b["colour"], b["subject"]) for b in books}
    return books if len(looks) == len(books) else None


def selectors(books):
    seen = []
    for attr in shelf.ATTRS:
        for b in books:
            sel = [attr, b[attr]]
            if sel not in seen:
                seen.append(sel)
    return seen


def candidates(rng, books, order):
    sels = selectors(books)
    out = []
    for a in sels:
        out += [["end", a], ["not_end", a]]
        out += [["at", a, p] for p in range(len(order))]
        if a[0] != "title" and len(shelf.places(books, order, a)) > 1:
            out.append(["together", a])
    for a, b in combinations(sels, 2):
        ma, mb = shelf.places(books, order, a), shelf.places(books, order, b)
        if set(ma) & set(mb):
            continue
        out += [["left", a, b], ["left", b, a], ["beside", a, b], ["apart", a, b], ["gap", a, b], ["just_left", a, b], ["just_left", b, a]]
    return [c for c in out if shelf.holds(books, order, c)]


WEIGHT = {"beside": 5, "gap": 4, "just_left": 2, "left": 4, "apart": 2, "together": 3, "end": 2, "not_end": 2, "at": 1}


def level_for(seed, n, max_at):
    rng = random.Random(seed)
    for _ in range(3000):
        books = make_books(rng, n)
        if not books:
            continue
        order = list(range(n))
        rng.shuffle(order)
        pool = candidates(rng, books, order)
        by_kind = {}
        for c in pool:
            by_kind.setdefault(c[0], []).append(c)
        chosen, at = [], 0
        left = [list(p) for p in shelf.completions([None] * n, n)]
        while len(left) > 1:
            kinds = [k for k in by_kind if by_kind[k] and (k != "at" or at < max_at)]
            if not kinds:
                break
            kind = rng.choices(kinds, [WEIGHT[k] for k in kinds])[0]
            clue = by_kind[kind].pop(rng.randrange(len(by_kind[kind])))
            if sum(c[0] == kind for c in chosen) >= (1 if kind in ("at", "end", "not_end") else 3):
                continue
            rest = [o for o in left if shelf.holds(books, o, clue)]
            if len(rest) == len(left) or len(rest) > len(left) * 0.8:
                continue
            chosen.append(clue)
            left = rest
            at += kind == "at"
        if len(left) != 1:
            continue
        for clue in sorted(chosen, key=lambda c: WEIGHT[c[0]]):          # drop any record the others already imply
            trimmed = [c for c in chosen if c is not clue]
            if len(shelf.solutions(books, trimmed)) == 1:
                chosen = trimmed
        if not 3 <= len(chosen) <= n + 2:
            continue
        rng.shuffle(chosen)
        return {"books": books, "clues": chosen, "answer": order}
    raise SystemExit("no level for seed %s" % seed)


def main():
    out, seed = [], 100
    for title, blurb, n, max_at, names in CHAPTERS:
        levels = []
        for lid, name, reward in names:
            seed += 7
            level = {"id": lid, "name": name, "reward": reward}
            level.update(level_for(seed, n, max_at))
            levels.append(level)
        out.append({"title": title, "blurb": blurb, "levels": levels})
    lines = ['"""Catalogue Sort\'s shelves. Generated by tools/make_levels.py: do not edit by hand.', "",
             'A record is [kind, selector, ...]; "answer" lists the book index in each place from left to right."""', "", "CHAPTERS = ["]
    for chapter in out:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(chapter["title"]), json.dumps(chapter["blurb"])))
        for lv in chapter["levels"]:
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lv["id"]), json.dumps(lv["name"]), json.dumps(lv["reward"])))
            lines.append('         "answer": %s,' % json.dumps(lv["answer"]))
            lines.append('         "books": [')
            lines += ["             %s," % json.dumps(b) for b in lv["books"]]
            lines.append("         ],")
            lines.append('         "clues": %s},' % json.dumps(lv["clues"]))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
