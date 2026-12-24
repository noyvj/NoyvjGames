"""Achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All computed from facts about the player's progress, never stored separately, so a loaded save and a played one can never disagree and the
saved list is a write-only projection that load never reads. All are reachable by plain play (a test plays them), none is hidden, none is
timed or luck-based, and each shows a number so the player can see how close they are.
"""

import cases
import kinds

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_check", "First Check", "Check your first case.", "cleared", 1),
    ("ten_cases", "Ten Cases", "Check 10 cases.", "cleared", 10),
    ("chapter_checked", "Chapter Checked", "Check every case in one chapter.", "chapters", 1),
    ("whole_lab", "The Whole Lab", "Check all %d cases." % cases.TOTAL, "cleared", cases.TOTAL),
    ("sharp_eye", "Sharp Eye", "Get the verdict right first time on 10 cases.", "sharp", 10),
    ("right_reason", "Right Reason", "Name the kind of mistake right first time on 10 cases.", "reason", 10),
    ("thirty_clean", "Thirty Clean", "Earn the Clean mark on 30 cases (checking a case again can raise its mark).", "clean", 30),
    ("fixer", "Fixer", "Use the Fix step 10 times.", "fixes", 10),
    ("fixed_it", "Fixed It", "Turn Pip's mistake into the right answer with one change, on 10 cases.", "fixed", 10),
    ("kinds_half", "Six Kinds", "Spot 6 different kinds of mistake.", "kinds", 6),
    ("kinds_full", "All Twelve", "Spot all %d kinds of mistake." % len(kinds.IDS), "kinds", len(kinds.IDS)),
    ("honest_pip", "Honest Pip", "Find 5 cases where Pip was fine.", "fine", 5),
    ("wrong_reason", "Right for the Wrong Reason", "Catch Pip being right for the wrong reason.", "lucky", 1),
    ("second_opinion", "Second Opinion", "Open all three suggestion rungs on one case.", "second", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
# the order goals are offered in, so the three on show are different kinds of thing
GOAL_ORDER = ("first_check", "kinds_half", "chapter_checked", "fixed_it", "ten_cases", "sharp_eye", "honest_pip", "right_reason", "fixer",
              "second_opinion", "wrong_reason", "kinds_full", "thirty_clean", "whole_lab")


def facts_of(p):
    checked = [cases.BY_ID[cid] for cid in p.best]
    return {
        "cleared": len(p.best),
        "chapters": sum(1 for ch in cases.CHAPTERS if all(c["id"] in p.best for c in ch["cases"])),
        "sharp": len(p.sharp),
        "reason": len(p.reason),
        "clean": sum(1 for m in p.best.values() if m == 3),
        "fixes": p.tally.get("fixes", 0),
        "fixed": len(p.fixed),
        "kinds": len({c["kind"] for c in checked if c["kind"]}),
        "fine": sum(1 for c in checked if not c["kind"]),
        "lucky": 1 if any(c["kind"] == "right_wrong" for c in checked) else 0,
        "second": 1 if 3 in p.rungs.values() else 0,
    }


def earned(facts):
    """The ids earned right now, in manifest order."""
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if facts.get(fact, 0) >= need]


def view(facts):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(facts.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def goals(facts):
    """The queue for the three-goals strip: unearned ones first in GOAL_ORDER, then the earned ones."""
    items = {a["id"]: a for a in view(facts)}
    out = [{"id": a["id"], "label": "%s: %s" % (a["label"], a["description"].rstrip(".")), "current": a["have"], "target": a["need"],
            "done": a["earned"]} for a in (items[i] for i in GOAL_ORDER)]
    return [g for g in out if not g["done"]] + [g for g in out if g["done"]]
