"""Run every proof over every case and print what fails: python3 tools/check_cases.py (the tests call check())."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cases
import fix
import kinds
import models
import rubric
from casekit import UNSURE


def single_changes(c):
    for e in c["train"]:
        yield {"op": "remove", "id": e["id"]}
    for s in c["spares"]:
        yield {"op": "add", "id": s["id"]}


def check(c):
    bad = []
    r = models.run(c)
    sigs = rubric.signatures(c)
    want = [c["kind"]] if c["kind"] else []
    if sigs != want:
        bad.append("signatures %s, wanted %s (Pip says %s %d%%)" % (sigs, want, r["label"], r["conf"]))
    if not 4 <= len(c["train"]) <= 14:
        bad.append("pile of %d" % len(c["train"]))
    if not c["kind"]:
        if r["label"] != c["truth"]:
            bad.append("fine case but Pip says %s, truth %s" % (r["label"], c["truth"]))
        for e in c["train"]:
            if fix.run(c, {"op": "remove", "id": e["id"]})["label"] != r["label"]:
                bad.append("fine case flips when %s is removed" % e["id"])
        return bad
    if c["kind"] not in c["choices"] or len(set(c["choices"])) != 4 or any(k not in kinds.IDS for k in c["choices"]):
        bad.append("choices %s" % c["choices"])
    fx = fix.stored(c)
    if fx is None or fix.clean(c, fx) is None:
        return bad + ["no usable fix"]
    after = fix.run(c, fx)
    if c["kind"] == "right_wrong":
        if after["label"] == r["label"]:
            bad.append("fix does not change the answer (%s %d%%)" % (after["label"], after["conf"]))
    elif c["truth"] == UNSURE:
        if after["label"] == r["label"] and after["conf"] > r["conf"] - 20:
            bad.append("fix does not shake Pip (%s %d%% -> %s %d%%)" % (r["label"], r["conf"], after["label"], after["conf"]))
    else:
        if r["label"] == c["truth"]:
            bad.append("Pip is already right")
        if after["label"] != c["truth"]:
            bad.append("fix gives %s %d%%, truth %s" % (after["label"], after["conf"], c["truth"]))
    culprits = set(c.get("culprits", [])) | {fx["id"]}
    for change in single_changes(c):
        if change["id"] in culprits:
            continue
        got = fix.run(c, change)
        if c["kind"] == "right_wrong" or c["truth"] == UNSURE:
            if change["op"] == "remove" and got["label"] != r["label"]:
                bad.append("unrelated %s also changes the answer" % (change,))
        elif got["label"] == c["truth"]:
            bad.append("unrelated %s also flips to the truth" % (change,))
    return bad


if __name__ == "__main__":
    total = 0
    for c in cases.ALL:
        for line in check(c):
            total += 1
            print(c["id"], "|", line)
    print(total, "problems in", cases.TOTAL, "cases")
