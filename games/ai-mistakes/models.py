"""Pip's five tiny ways of thinking. Each one is real: it is run on the case's own training pile, and its answer, how sure it says it is
and its working in words all come from that run. Plain Python, exact fractions, no clock, no random source.

  closest   looks at the three closest examples (ties at the edge all vote)
  copycat   copies the single closest example and always says it is 100% sure
  one_rule  picks the one feature that sorts its pile best and looks at nothing else
  counting  multiplies how often each feature value turned up with each answer
  words     counts which answers each word of a sentence has turned up with; skips little words

`run(case, train)` returns {"label", "conf", "decider", "used", "working"}: `decider` is the feature a one_rule answer rests on (else None),
`used` the ids of the examples that voted, `working` plain sentences.
"""

import re
from fractions import Fraction

NEGATIONS = ("not", "no", "never", "hardly", "without")
SKIP = ("a", "an", "the", "is", "it", "its", "this", "that", "and", "of", "to", "in", "on", "my", "i", "are", "was", "be", "at", "for",
        "with", "so", "very", "there", "some", "one", "we", "you", "me", "up", "all", "has", "have", "today") + NEGATIONS

MODEL_NAMES = {
    "closest": "Closest examples", "copycat": "Copy the closest one", "one_rule": "One rule", "counting": "Counting", "words": "Word counting",
}
MODEL_ABOUT = {
    "closest": "I find the three examples most like the new one and let them vote.",
    "copycat": "I find the single example most like the new one and copy its answer.",
    "one_rule": "I pick the one thing that sorted my examples best, and I look at nothing else.",
    "counting": "I count how often each detail turned up with each answer, then multiply.",
    "words": "I count which answers each word has turned up with. I skip little words such as a, the and not.",
}


def pct(part, whole):
    """A whole percentage, half rounded up, in exact arithmetic."""
    if not whole:
        return 0
    return int(Fraction(part) * 100 / Fraction(whole) + Fraction(1, 2))


def words_of(text):
    return re.findall(r"[a-z']+", text.lower())


def content_words(text):
    out = []
    for w in words_of(text):
        if w not in SKIP and w not in out:
            out.append(w)
    return out


def _counts(train, labels):
    out = {lab: 0 for lab in labels}
    for e in train:
        out[e["label"]] += 1
    return out


def _top(scores, labels):
    """The label with the biggest score; a tie goes to the label listed first."""
    best = labels[0]
    for lab in labels[1:]:
        if scores[lab] > scores[best]:
            best = lab
    return best


def _result(label, conf, working, used=(), decider=None):
    return {"label": label, "conf": conf, "working": list(working), "used": list(used), "decider": decider}


def _distance(case, a, b):
    return sum(1 for f in case["features"] if a["values"][f["id"]] != b["values"][f["id"]])


def _ranked(case, train):
    return sorted(((_distance(case, e, case["input"]), i, e) for i, e in enumerate(train)), key=lambda t: (t[0], t[1]))


def _closest(case, train, k):
    ranked = _ranked(case, train)
    cut = ranked[min(k, len(ranked)) - 1][0]
    return [t for t in ranked if t[0] <= cut]


def run_closest(case, train):
    near = _closest(case, train, 3)
    labels = case["labels"]
    votes = _counts([t[2] for t in near], labels)
    most = max(votes.values())
    winner = next(t[2]["label"] for t in near if votes[t[2]["label"]] == most)
    working = ["The closest examples are: " + ", ".join("%s (%s, %d different)" % (e["name"], e["label"], d) for d, _i, e in near) + ".",
               "Votes: " + ", ".join("%s %d" % (lab, votes[lab]) for lab in labels if votes[lab]) + "."]
    return _result(winner, pct(votes[winner], len(near)), working, [t[2]["id"] for t in near])


def run_copycat(case, train):
    d, _i, e = _ranked(case, train)[0]
    working = ["The closest example is %s (%d different). It says %s, so I say %s." % (e["name"], d, e["label"], e["label"]),
               "I only looked at one, and it agreed with itself. That is why I say 100%."]
    return _result(e["label"], 100, working, [e["id"]])


def _rule_table(train, fid, labels):
    table = {}
    for e in train:
        row = table.setdefault(e["values"][fid], {lab: 0 for lab in labels})
        row[e["label"]] += 1
    return table


def _rule_errors(table):
    return sum(sum(row.values()) - max(row.values()) for row in table.values())


def run_one_rule(case, train):
    labels = case["labels"]
    best = None
    for f in case["features"]:
        table = _rule_table(train, f["id"], labels)
        errors = _rule_errors(table)
        if best is None or errors < best[0]:
            best = (errors, f, table)
    errors, feature, table = best
    value = case["input"]["values"][feature["id"]]
    working = ["I look only at one thing: %s. It sorts my %d examples with %d wrong." % (feature["label"].lower(), len(train), errors)]
    row = table.get(value)
    if row is None:
        total = _counts(train, labels)
        winner = _top(total, labels)
        working.append("I have never seen '%s' there, so I say the answer I saw most: %s." % (value, winner))
        return _result(winner, pct(total[winner], len(train)), working, [], feature["id"])
    winner = _top(row, labels)
    working.append("When %s was '%s' I saw: %s. So I say %s." % (
        feature["label"].lower(), value, ", ".join("%s %d" % (lab, row[lab]) for lab in labels if row[lab]), winner))
    used = [e["id"] for e in train if e["values"][feature["id"]] == value]
    return _result(winner, pct(row[winner], sum(row.values())), working, used, feature["id"])


def run_counting(case, train):
    labels = case["labels"]
    total = _counts(train, labels)
    scores = {}
    working = []
    for lab in labels:
        if not total[lab]:
            scores[lab] = Fraction(0)
            continue
        score = Fraction(total[lab], len(train))
        bits = ["%d of %d examples" % (total[lab], len(train))]
        for f in case["features"]:
            fid = f["id"]
            value = case["input"]["values"][fid]
            seen = {e["values"][fid] for e in train} | {value}
            hits = sum(1 for e in train if e["label"] == lab and e["values"][fid] == value)
            score *= Fraction(hits + 1, total[lab] + len(seen))
            bits.append("%s '%s' seen %d times" % (f["label"].lower(), value, hits))
        scores[lab] = score
        working.append("For %s: %s." % (lab, "; ".join(bits)))
    winner = _top(scores, labels)
    return _result(winner, pct(scores[winner], sum(scores.values())), working, [e["id"] for e in train])


def run_words(case, train):
    labels = case["labels"]
    scores = {lab: 0 for lab in labels}
    working = []
    used = []
    for word in content_words(case["input"]["text"]):
        hits = {lab: 0 for lab in labels}
        for e in train:
            if word in words_of(e["text"]):
                hits[e["label"]] += 1
                if e["id"] not in used:
                    used.append(e["id"])
        if any(hits.values()):
            working.append("'%s' turned up with: %s." % (word, ", ".join("%s %d" % (lab, hits[lab]) for lab in labels if hits[lab])))
            for lab in labels:
                scores[lab] += hits[lab]
        else:
            working.append("'%s': never seen it." % word)
    if not any(scores.values()):
        total = _counts(train, labels)
        winner = _top(total, labels)
        working.append("I know none of these words, so I say the answer I saw most: %s." % winner)
        return _result(winner, pct(total[winner], len(train)), working, used)
    winner = _top(scores, labels)
    return _result(winner, pct(scores[winner], sum(scores.values())), working, used)


RUNNERS = {"closest": run_closest, "copycat": run_copycat, "one_rule": run_one_rule, "counting": run_counting, "words": run_words}


def run(case, train=None):
    train = case["train"] if train is None else train
    if not train:
        return _result(case["labels"][0], 0, ["I have no examples left at all."])
    return RUNNERS[case["model"]](case, train)
