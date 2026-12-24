"""Dev tool (never loaded by the page): writes rounds_1.py .. rounds_5.py by seeded search, keeping only rounds that pass the checks below. The seed makes
the result the same every run. Run `python3 games/housing-board/tools/make_rounds.py`, then the tests. To redo single rounds so that a household who is
in no accepted plan gets one: `... make_rounds.py redo 3.6=hobb 2.6=wren` (chapter.round=household).

A round is kept when: every home could be taken by someone and the best plan fills every home that need not be held; a plan with at least three Pleased voices exists (and, for all but the last round of chapters 2 to 5, one where all five are);
accepted plans are a small share of all plans; the obvious plan leaves a voice Concerned (all rounds but the very first); Money Is Tight rounds are
changed by the spare bedroom limit; Access rounds have two or more step-free households and homes."""

import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import homes  # noqa: E402
import people  # noqa: E402
import rules  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assign import all_assignments  # noqa: E402

NAMES = (
    ("Three keys", "Rowan Row morning", "The level door", "Near the school gate", "Last train home", "A street of three"),
    ("The long list", "Tonight and next month", "Five for three", "The patient queue", "Winter letters", "Who goes first"),
    ("Step by step", "No stairs, please", "Wide doorways", "The one bungalow", "Two walking frames", "Level ground"),
    ("The rent book", "Empty windows", "Spare rooms", "A thin budget", "The repair bill", "Every bed counted"),
    ("The whole estate", "Five sets of keys", "Board night", "The big allocation", "Streets and ties", "Common ground"),
)
SHAPE = ((3, 3, 3), (3, 5, 6), (4, 6, 25), (4, 7, 35), (5, 8, 120))       # homes, households, most accepted plans
SEED = 20261224


def candidate(rng, chapter, usage, must=None):
    n_homes, n_people, _limit = SHAPE[chapter]
    chosen = rng.sample(homes.IDS, n_homes)
    weighted = sorted(people.IDS, key=lambda h: usage[h] + rng.random() * 3.0)
    who = rng.sample(weighted[:n_people + 6], n_people)
    if must and must not in who:
        who[rng.randrange(n_people)] = must
    tonight = rng.choice([1, 1, 1, 0, 2 if chapter else 0])
    high = rng.choice([0, 1, 1, 2])
    needs = [3] * tonight + [2] * high
    needs += [1] * max(0, n_people - len(needs))
    rng.shuffle(needs)
    spread = (1, 30) if chapter else (2, 14)
    data = {"homes": chosen, "households": [(h, needs[i], rng.randint(*spread)) for i, h in enumerate(who)], "held": [], "spare": 0}
    if chapter and rng.random() < 0.3:
        data["held"] = [rng.choice(chosen)]
    if chapter >= 3:
        data["spare"] = rng.choice([0, 1, 1, 2])
    return data


def runtime(data, chapter):
    return {"chapter": chapter, "homes": [homes.HOMES[h] for h in data["homes"]], "held": frozenset(data["held"]), "spare": data["spare"],
            "households": [dict(people.PEOPLE[h], need=n, months=m) for h, n, m in data["households"]]}


def check(data, chapter, want_common, first):
    r = runtime(data, chapter)
    if chapter == 2 and (sum(h["step"] for h in r["households"]) < 2 or sum(x["step"] for x in r["homes"]) < 2):
        return None
    if not first and rules.judge(r, rules.obvious(r))["stamp"] != 0:
        return None
    if not all(any(rules.can_take(x, h) for h in r["households"]) for x in r["homes"]):
        return None                                     # no home nobody on the list could live in
    limit = SHAPE[chapter][2]
    accepted, best = 0, None
    top = 0
    for a in all_assignments(r):
        stamp = rules.judge(r, a)["stamp"]
        if stamp:
            accepted += 1
            if accepted > limit:
                return None
            if stamp > top or (stamp == top and len(a) > len(best)):
                top, best = stamp, a
    if best is not None and len(best) < len(r["homes"]) - len(r["held"]):
        return None                                     # the best plan fills every home that may not be held
    if best is None or top < (rules.COMMON if want_common else rules.GOOD_FIT) or (not want_common and top == rules.COMMON):
        return None
    if chapter == 3:
        loose = dict(r, spare=99)
        if sum(1 for a in all_assignments(loose) if rules.judge(loose, a)["stamp"]) == accepted:
            return None
    return {"best": best, "star": not first}


def make():
    rng = random.Random(SEED)
    usage = Counter()
    out = []
    for chapter in range(5):
        found = []
        for i, name in enumerate(NAMES[chapter]):
            want_common = chapter == 0 or i < 5
            tries = 0
            while True:
                tries += 1
                data = candidate(rng, chapter, usage)
                result = check(data, chapter, want_common, chapter == 0 and i == 0)
                if result:
                    break
                if tries > 40000:
                    raise SystemExit("no round found for %s" % name)
            data.update(result, name=name)
            usage.update(result["best"].values())
            found.append(data)
            print(chapter + 1, i + 1, name, "tries", tries, flush=True)
        out.append(found)
    print("housed:", len(usage), "of", len(people.IDS), "missing", [p for p in people.IDS if p not in usage])
    return out


def redo(pairs):
    """Replace single rounds, keeping the others as they are."""
    import importlib
    chapters = [list(importlib.import_module("rounds_%d" % n).ROUNDS) for n in range(1, 6)]
    usage = Counter(who for found in chapters for data in found for who in data["best"].values())
    for pair in pairs:
        where, must = pair.split("=")
        chapter, i = (int(x) - 1 for x in where.split("."))
        rng = random.Random("%d %s" % (SEED, pair))
        for tries in range(1, 40000):
            data = candidate(rng, chapter, usage, must)
            result = check(data, chapter, chapter == 0 or i < 5, chapter == 0 and i == 0)
            if result and must in result["best"].values():
                break
        else:
            raise SystemExit("no round found for %s" % pair)
        data.update(result, name=NAMES[chapter][i])
        usage.update(result["best"].values())
        chapters[chapter][i] = data
        print(where, must, "tries", tries, flush=True)
    return chapters


def literal(data):
    lines = ['    {"name": %r, "star": %r,' % (data["name"], data["star"])]
    lines.append('     "homes": %s,' % list(data["homes"]))
    lines.append('     "households": %s,' % [tuple(t) for t in data["households"]])
    if data.get("held"):
        lines.append('     "held": %s,' % list(data["held"]))
    if data.get("spare"):
        lines.append('     "spare": %d,' % data["spare"])
    lines.append('     "best": %s},' % data["best"])
    return "\n".join(lines).replace("'", '"')


def write(chapters):
    for i, found in enumerate(chapters):
        text = ('"""Housing Board -- round data for chapter %d, written by tools/make_rounds.py. households: (id, need 1-3, months waiting); best: one '
                'plan with the highest stamp."""\n\nROUNDS = (\n%s\n)\n' % (i + 1, "\n".join(literal(d) for d in found)))
        (HERE / ("rounds_%d.py" % (i + 1))).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    write(redo(sys.argv[2:]) if sys.argv[1:2] == ["redo"] else make())
