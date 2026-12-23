"""Teach the Machine -- the lesson kit: turns a lesson's stored tables into cases and scores a set of switched-on features.

No frozen data is imported here, so the dev tools (tools/build_lessons.py, tools/subsets.py) can use it to prove a lesson before it is frozen.
"""

import learner


def need_for(lesson):
    """Whole cases Pip must get right on the unseen table to clear the lesson (the target percent, rounded up)."""
    return -((-lesson["target"] * len(lesson["test"])) // 100)


def _cases(rows, fids, prefix):
    """A row is (name, values, label) and, in the Fair Treatment lessons, a fourth item: the index of the group the case belongs to."""
    out = []
    for i, row in enumerate(rows):
        case = {"id": "%s%d" % (prefix, i + 1), "name": row[0], "v": dict(zip(fids, row[1])), "label": row[2]}
        if len(row) > 3:
            case["group"] = row[3]
        out.append(case)
    return out


def prepare(raw, shelf, number):
    """A lesson dict with its cases built, ready to train on."""
    lesson = dict(raw)
    fids = [f["id"] for f in lesson["features"]]
    lesson["shelf"] = shelf
    lesson["number"] = number
    lesson["fids"] = fids
    lesson["by_id"] = {f["id"]: f for f in lesson["features"]}
    lesson["train_cases"] = _cases(lesson["train"], fids, "T")
    lesson["test_cases"] = _cases(lesson["test"], fids, "U")
    lesson["need"] = need_for(lesson)
    lesson.setdefault("mislabelled", [])
    lesson.setdefault("shortcuts", [])
    lesson.setdefault("groups", [])
    lesson["can_aside"] = bool(lesson["mislabelled"])
    return lesson


def aside_indexes(lesson, ids):
    """The training-table positions of the case ids (like "T3") that really are training cases of this lesson; anything else is ignored."""
    wanted = {i for i in ids if isinstance(i, str)}
    return {i for i, c in enumerate(lesson["train_cases"]) if c["id"] in wanted}


def order_set(lesson, ids):
    """The ids as a list in the lesson's feature order, unknown ids dropped."""
    wanted = set(ids)
    return [f for f in lesson["fids"] if f in wanted]


def fit(lesson, on, drop_flagged=False, drop=()):
    """Pip's tree for these switched-on features, trained on the lesson's training table, without the examples at the positions in `drop`
    (the ones the player set aside) and, if asked, without the mislabelled examples as well."""
    cases = lesson["train_cases"]
    gone = set(drop) | (set(lesson["mislabelled"]) if drop_flagged else set())
    if gone:
        cases = [c for i, c in enumerate(cases) if i not in gone]
    return learner.train(lesson["features"], set(on), cases, len(lesson["bins"]))


def score(lesson, on, tree=None, drop=()):
    """(right answers on the unseen table, size of the table, the tree)."""
    tree = tree if tree is not None else fit(lesson, on, drop=drop)
    right = sum(1 for c in lesson["test_cases"] if learner.predict(tree, c) == c["label"])
    return right, len(lesson["test_cases"]), tree


def train_score(lesson, tree, drop=()):
    cases = [c for i, c in enumerate(lesson["train_cases"]) if i not in set(drop)]
    return sum(1 for c in cases if learner.predict(tree, c) == c["label"]), len(cases)


def group_scores(lesson, tree):
    """[(right, total)] on the unseen table for each group of the lesson (empty for a lesson without groups)."""
    out = [[0, 0] for _ in lesson["groups"]]
    for c in lesson["test_cases"]:
        g = c.get("group", 0)
        out[g][1] += 1
        if learner.predict(tree, c) == c["label"]:
            out[g][0] += 1
    return [(r, t) for r, t in out]
