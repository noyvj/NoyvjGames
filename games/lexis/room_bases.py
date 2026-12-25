"""Lexis side room -- the tally crates (R4-PX-16): numbers kept in base 5 or base 12, read from tally strokes.

Each crate shows a few stroke groups with the amount they stand for. From those alone the player works out
how much a place is worth and which end comes first, then reads the unlabelled crates. tests/test_room_bases.py
proves that, among every base from 2 to 12 and both place orders, exactly one fits each crate's samples.
"""

from roomkit import clean_done, done_ids, mark_done, merge_done

ID, TITLE, NEEDS = "bases", "Tally crates", "pulse"
BLURB = ("Each crate is labelled in stroke groups. Work out what a place is worth and which end is the big one, "
         "then read the crates with no number.")

# (base, biggest place first?, ((groups, amount) samples), (groups to read))
LEVELS = (
    (5, True, (((2, 3), 13), ((3, 2), 17)), ((3, 1), (3, 0))),
    (5, False, (((3, 2), 13), ((1, 1), 6)), ((0, 2), (2, 2))),
    (12, True, (((10, 2), 122), ((11, 9), 141)), ((4, 0), (3, 9))),
    (12, False, (((2, 9), 110), ((10, 10), 130), ((0, 7), 84)), ((7, 9), (10, 11))),
    (5, True, (((2, 1, 2), 57), ((2, 2, 3), 63)), ((3, 4, 1), (4, 2, 4))),
    (5, False, (((0, 4, 2), 70), ((1, 3, 1), 41), ((2, 2, 2), 62)), ((3, 0, 3), (4, 0, 3))),
    (12, True, (((10, 0, 2), 1442), ((11, 3, 6), 1626)), ((5, 0, 8), (6, 9, 5))),
    (12, False, (((7, 8, 10), 1543), ((10, 10, 1), 274), ((3, 5, 1), 207)), ((11, 1, 8), (1, 11, 10))),
    (5, False, (((0, 3, 1, 2), 290), ((0, 1, 2, 3), 430), ((3, 0, 3, 3), 453)), ((0, 0, 1, 3), (2, 0, 3, 3))),
    (12, False, (((2, 6, 3), 506), ((2, 2, 6), 890), ((6, 8, 3), 534)), ((6, 2, 5), (10, 7, 2))),
)
IDS = tuple("crate%d" % (i + 1) for i in range(len(LEVELS)))


def value(groups, base, big_first):
    total = 0
    for digit in (groups if big_first else groups[::-1]):
        total = total * base + digit
    return total


def fitting(samples):
    """Every (base, biggest first) that reads all the samples correctly."""
    return [(base, big) for base in range(2, 13) for big in (True, False)
            if all(max(g) < base and value(g, base, big) == amount for g, amount in samples)]


def clean(raw):
    return clean_done(raw, IDS)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID)), len(LEVELS)


def view(ctx):
    done = done_ids(ctx, ID)
    levels = []
    for key, (base, big, samples, targets) in zip(IDS, LEVELS):
        entry = {"id": key, "done": key in done,
                 "samples": [{"groups": list(g), "amount": a} for g, a in samples],
                 "targets": [list(g) for g in targets]}
        if entry["done"]:
            entry["solved"] = [value(g, base, big) for g in targets]
            entry["rule"] = "Base %d, %s place first." % (base, "biggest" if big else "smallest")
        levels.append(entry)
    return {"levels": levels}


def act(ctx, op, request):
    """op "check" {level, answers: [int, ...]} -> {level, right, total}. A wrong reading costs nothing."""
    key, answers = str(request.get("level", "")), request.get("answers")
    if op != "check" or key not in IDS or not isinstance(answers, list):
        return None
    base, big, _samples, targets = LEVELS[IDS.index(key)]
    truth = [value(g, base, big) for g in targets]
    right = sum(1 for got, want in zip(answers, truth) if type(got) is int and got == want)
    if right == len(truth) and len(answers) == len(truth):
        mark_done(ctx, ID, key)
    return {"level": key, "right": right, "total": len(truth)}
