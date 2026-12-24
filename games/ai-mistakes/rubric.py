"""One checkable signature per kind of mistake, read from the case's data and from what Pip really does with it. The proof (a test) is that
every Mistake case matches exactly its own kind and every Fine case matches none, so a case can never be argued two ways.
"""

import models
from casekit import UNSURE

TINY = 6            # a pile this small (or smaller) is "too few"; every other case keeps at least TINY + 2 examples
LOPSIDED = 3        # one answer at least this many times as common as another
NARROW = 4          # this many examples of the right answer, all alike on one real detail, is a narrow sample


def count(train, label):
    return sum(1 for e in train if e["label"] == label)


def decider_kind(case, result):
    if result["decider"] is None:
        return "real"
    return next(f["kind"] for f in case["features"] if f["id"] == result["decider"])


def _wrong(case, result):
    return case["truth"] != UNSURE and result["label"] != case["truth"]


def _real(case):
    return [f["id"] for f in case["features"] if f["kind"] == "real"]


def few(case, r):
    return _wrong(case, r) and len(case["train"]) <= TINY


def unbalanced(case, r):
    mine = count(case["train"], case["truth"])
    return _wrong(case, r) and len(case["train"]) > TINY and mine > 0 and count(case["train"], r["label"]) >= LOPSIDED * mine


def wrong_label(case, r):
    return any(e.get("really", e["label"]) != e["label"] for e in case["train"])


def spurious(case, r):
    return _wrong(case, r) and decider_kind(case, r) == "scene"


def leaked(case, r):
    return _wrong(case, r) and decider_kind(case, r) == "leak"


def never_seen(case, r):
    if not _wrong(case, r):
        return False
    if case["model"] == "words":
        known = {w for e in case["train"] for w in models.words_of(e["text"])}
        return not any(w in known for w in models.content_words(case["input"]["text"]))
    return any(case["input"]["values"][f] not in {e["values"][f] for e in case["train"]} for f in _real(case))


def words(case, r):
    if case["model"] != "words" or not _wrong(case, r):
        return False
    text = case["input"]["text"].lower()
    figure = case["input"].get("figure", "")
    return any(w in models.NEGATIONS for w in models.words_of(text)) or bool(figure and figure in text)


def overconfident(case, r):
    if case["truth"] != UNSURE or r["conf"] < 90 or case["model"] == "words":
        return False
    mine = case["input"]["values"]
    alike = [e for e in case["train"] if all(e["values"][f] == mine[f] for f in _real(case))]
    if len(alike) < 2:
        return False
    most = max(count(alike, lab) for lab in case["labels"])
    return most * 3 <= len(alike) * 2


def ambiguous(case, r):
    return case["truth"] == UNSURE and len(case["input"].get("readings", ())) >= 2


def old_data(case, r):
    if not case["changed"] or not _wrong(case, r):
        return False
    fresh = [e for e in case["train"] if e.get("when") != "old"]
    return bool(fresh) and len(fresh) < len(case["train"]) and models.run(case, fresh)["label"] == case["truth"]


def biased(case, r):
    train = case["train"]
    if case["model"] == "words" or not _wrong(case, r) or count(train, r["label"]) >= LOPSIDED * count(train, case["truth"]):
        return False
    mine = [e for e in train if e["label"] == case["truth"]]
    if len(mine) < NARROW:
        return False
    for f in _real(case):
        value = case["input"]["values"][f]
        seen = {e["values"][f] for e in mine}
        if len(seen) == 1 and value not in seen and any(e["values"][f] == value for e in train):
            return True
    return False


def right_wrong(case, r):
    return case["truth"] != UNSURE and r["label"] == case["truth"] and decider_kind(case, r) != "real"


CHECKS = (("few", few), ("unbalanced", unbalanced), ("wrong_label", wrong_label), ("spurious", spurious), ("never_seen", never_seen),
          ("words", words), ("overconfident", overconfident), ("ambiguous", ambiguous), ("old_data", old_data), ("leaked", leaked),
          ("biased", biased), ("right_wrong", right_wrong))


def signatures(case):
    """The kinds whose signature this case shows, in the canonical order."""
    result = models.run(case)
    return [kind for kind, check in CHECKS if check(case, result)]
