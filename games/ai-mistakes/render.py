"""Builds the view the page draws. It never changes anything, and until a case is solved the view says nothing about its truth or kind."""

import achievements
import cases
import fieldguide
import fix
import info
import kinds
import models
import progress
from casekit import UNSURE


def sure_words(conf):
    if conf >= 90:
        return "very sure", 3
    if conf >= 70:
        return "sure", 2
    if conf >= 55:
        return "fairly sure", 2
    return "not sure", 1


def answer(result):
    words, lights = sure_words(result["conf"])
    return {"label": result["label"], "conf": result["conf"], "words": words, "lights": lights}


def chips(case, item):
    if case["model"] == "words":
        return []
    return [{"label": f["label"], "value": item["values"][f["id"]]} for f in case["features"]]


def when_words(item):
    return {"old": "logged before the change", "new": "logged after the change"}.get(item.get("when", ""), "")


def answer_text(case):
    if not case["kind"]:
        return "Fine. Pip's answer holds up: take any one example away and nothing changes."
    lead = "Mistake (the answer is right, the reason is not)" if case["kind"] == "right_wrong" else "Mistake"
    return "%s, and the kind is %s. Try this: %s." % (lead, kinds.NAME[case["kind"]], fix.describe(case, fix.stored(case)))


def tile(case, item, change, hinted):
    removed = bool(change and change["op"] == "remove" and change["id"] == item["id"])
    relabelled = bool(change and change["op"] == "relabel" and change["id"] == item["id"])
    return {"id": item["id"], "name": item["name"], "chips": chips(case, item), "label": change["label"] if relabelled else item["label"],
            "was": item["label"] if relabelled else "", "removed": removed, "when": when_words(item), "hinted": item["id"] in hinted}


def case_view(p, top=3):
    c, a = p.case, p.attempt
    base = models.run(c)
    change = a["change"]
    rung = min(a["rung"], top)
    hinted = c["look"] if rung >= 2 else []
    idx = cases.ORDER.index(c["id"])
    chapter = cases.CHAPTERS[cases.CHAPTER_OF[c["id"]]]
    shown = None
    if change:
        after = fix.run(c, change)
        shown = dict(answer(after), changed=after["label"] != base["label"], text=fix.describe(c, change), op=change["op"], id=change["id"],
                     working=after["working"])
    added = change["id"] if change and change["op"] == "add" else ""
    view = {
        "id": c["id"], "title": c["title"], "story": c["story"], "question": c["question"], "note": c["note"],
        "number": chapter["cases"].index(c) + 1, "chapter": chapter["name"], "position": idx + 1, "of": cases.TOTAL,
        "model": models.MODEL_NAMES[c["model"]], "model_about": models.MODEL_ABOUT[c["model"]], "text": c["model"] == "words",
        "input": {"name": c["input"]["name"], "chips": chips(c, c["input"])},
        "labels": list(c["labels"]), "answer": answer(base), "working": base["working"], "after": shown,
        "train": [tile(c, e, change, hinted) for e in c["train"]],
        "spares": [dict(tile(c, e, None, []), added=e["id"] == added) for e in c["spares"]],
        "verdict_ok": a["verdict_ok"], "solved": a["solved"], "best": p.best.get(c["id"], 0),
        "best_name": progress.MARKS.get(p.best.get(c["id"], 0), ""),
        "choices": [], "rung": rung, "can_show": rung >= 3 and bool(c["kind"]),
        "hints": {"nudge": c["nudge"], "hint": c["hint"], "answer": answer_text(c)},
        "result": None,
    }
    if a["verdict_ok"]:
        view["choices"] = [{"id": k, "name": kinds.NAME[k], "about": kinds.ABOUT[k], "tried": k in a["kinds_tried"]} for k in kinds.ordered(c["choices"])]
    if a["solved"]:
        truth = "Nobody could tell from this pile" if c["truth"] == UNSURE else c["truth"]
        view["result"] = {"mark": a["mark"], "mark_name": progress.MARKS[a["mark"]], "mark_why": progress.MARK_WHY[a["mark"]],
                          "fine": not c["kind"], "truth": truth, "kind": c["kind"] or "",
                          "kind_name": kinds.NAME.get(c["kind"], "No mistake"), "why": c["why"],
                          "try_fix": fix.describe(c, fix.stored(c)) if c["kind"] else ""}
    return view


def wall(p):
    out = []
    for chapter in cases.CHAPTERS:
        done = sum(1 for c in chapter["cases"] if c["id"] in p.best)
        entries = [{"id": c["id"], "number": n + 1, "title": c["title"], "mark": p.best.get(c["id"], 0),
                    "mark_name": progress.MARKS.get(p.best.get(c["id"], 0), ""), "current": c["id"] == p.current}
                   for n, c in enumerate(chapter["cases"])]
        out.append({"name": chapter["name"], "blurb": chapter["blurb"], "done": done, "total": len(chapter["cases"]), "cases": entries})
    return out


def extras(p):
    facts = achievements.facts_of(p)
    return {"info": info.view(), "guide": fieldguide.view(known_kinds(p)), "achievements": achievements.view(facts), "goals": achievements.goals(facts)}


def totals(p):
    return {"checked": len(p.best), "cases": cases.TOTAL, "spotted": sum(1 for c in cases.MISTAKES if c["id"] in p.best),
            "mistakes": len(cases.MISTAKES), "kinds": len(known_kinds(p)), "kinds_total": len(kinds.IDS), "fixes": p.tally["fixes"],
            "clean": sum(1 for m in p.best.values() if m == 3), "percent": models.pct(len(p.best), cases.TOTAL)}


def known_kinds(p):
    return kinds.ordered({cases.BY_ID[cid]["kind"] for cid in p.best if cases.BY_ID[cid]["kind"]})
