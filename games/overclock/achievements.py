"""Overclock -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save) and the collection.

Everything is computed from the progress (medals, unlocks, what has fired and been beaten), never stored separately, so a loaded save and a played one
can never disagree. None is hidden, none rewards time or how often you come back, none needs luck, every one shows a number and none can be lost."""

import json
import os

from content import CONTENT

NEED_BIG_HIT = 30
REGION_SIZE = 3


def manifest():
    """[(id, label, description)] in the order of achievements.json."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "achievements.json"), encoding="utf-8") as handle:
        return [(a["id"], a["label"], a["description"]) for a in json.load(handle)["achievements"]]


def facts(progress):
    """id -> (how far, how much is needed)."""
    cleared = [s for s, m in progress.medals.items() if "clear" in m]
    best_region = max(sum(1 for s in region["sectors"] if s["id"] in cleared) for region in CONTENT.region_rows)
    sectors = len(CONTENT.sector_rows)
    medals = progress.medal_count()
    nodes = len(CONTENT.tree["nodes"])
    return {
        "first_clear": (len(cleared), 1), "region_clear": (best_region, REGION_SIZE), "gate_open": (len(cleared), sectors),
        "medals_12": (medals, 12), "medals_24": (medals, 24), "full_chart": (medals, sectors * 3),
        "cold_reactor": (int("no_overclock" in progress.feats), 1),
        "meltdown_survivor": (int("survived_meltdown" in progress.feats), 1),
        "perfect_rotation": (int("full_rotation" in progress.feats), 1),
        "big_bang": (progress.stats["best_hit"], NEED_BIG_HIT),
        "engineer": (len(progress.nodes), 1), "fully_rigged": (len(progress.nodes), nodes),
        "every_module": (len(progress.fired), len(CONTENT.module_rows)),
        "field_guide": (len(progress.beaten), len(CONTENT.enemy_rows)),
        "fleet": (len(progress.ships_cleared), len(CONTENT.ship_rows)),
    }


def view(progress):
    values = facts(progress)
    out = []
    for aid, label, description in manifest():
        have, need = values[aid]
        out.append({"id": aid, "label": label, "description": description, "earned": have >= need, "have": min(have, need), "need": need})
    return out


def earned(progress):
    return [a["id"] for a in view(progress) if a["earned"]]


def collection(progress):
    """What there is to collect and how much of it you have."""
    modules = [{"id": m["id"], "name": m["name"], "kind": m["kind"], "text": m["text"], "fired": m["id"] in progress.fired}
               for m in CONTENT.module_rows]
    enemies = [{"id": e["id"], "name": e["name"], "text": e["text"], "beaten": e["id"] in progress.beaten,
                "pattern": [_step(step) for step in e["script"]]} for e in CONTENT.enemy_rows]
    parts = [("Medals", progress.medal_count(), len(CONTENT.sector_rows) * 3), ("Unlocks", len(progress.nodes), len(CONTENT.tree["nodes"])),
             ("Modules fired", len(progress.fired), len(modules)), ("Enemies beaten", len(progress.beaten), len(enemies))]
    have = sum(p[1] for p in parts)
    need = sum(p[2] for p in parts)
    return {"percent": have * 100 // need, "parts": [{"name": n, "have": h, "need": t} for n, h, t in parts],
            "modules": modules, "enemies": enemies}


def _step(step):
    words = {"attack": "Attack %d", "flare": "Flare %d", "jam": "Jam %d", "heal": "Repair %d", "guard": "Shield %d", "charge": "Charge", "idle": "Rest"}
    return words[step[0]] % step[1] if len(step) > 1 else words[step[0]]
