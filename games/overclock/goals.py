"""Overclock -- three goals that are always in view, in any order: a sector, a medal and an unlock. Read from progress only."""

import skill_tree
from content import CONTENT
from run import MEDALS


def _sector_goal(progress):
    for s in CONTENT.sector_rows:
        if "clear" not in progress.medals.get(s["id"], []):
            done = sum(1 for v in progress.medals.values() if "clear" in v)
            return {"text": "Clear %s" % s["name"], "have": done, "need": len(CONTENT.sector_rows)}
    return {"text": "Every sector is clear", "have": len(CONTENT.sector_rows), "need": len(CONTENT.sector_rows)}


def _medal_goal(progress):
    total = len(CONTENT.sector_rows) * len(MEDALS)
    for medal, words in (("cool", "Cool run: %s"), ("quick", "Quick run: %s")):
        for s in CONTENT.sector_rows:
            have = progress.medals.get(s["id"], [])
            if "clear" in have and medal not in have:
                return {"text": words % s["name"], "have": progress.medal_count(), "need": total}
    return {"text": "Collect every medal", "have": progress.medal_count(), "need": total}


def _unlock_goal(progress):
    open_nodes = [n for n in CONTENT.tree["nodes"]
                  if n["id"] not in progress.nodes and not skill_tree.missing_requirements(CONTENT.tree, progress.nodes, n["id"])]
    if not open_nodes:
        return {"text": "Fire every module once", "have": len(progress.fired), "need": len(CONTENT.module_rows)}
    node = min(open_nodes, key=lambda n: n["cost"])
    left = progress.cores_left()
    return {"text": "Unlock %s" % node["label"], "have": min(left, node["cost"]), "need": node["cost"]}


def goals(progress):
    return [_sector_goal(progress), _medal_goal(progress), _unlock_goal(progress)]
