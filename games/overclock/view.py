"""Overclock -- builds the one JSON view the page draws. Reads the game; changes nothing."""

import skill_tree
from content import CONTENT
from engine import CHARGE, ID, MELT_LIMIT, OFF, Fight
from run import COOL_LIMIT, MAX_COPIES, MEDAL_NAMES, MEDALS
from words import intent_long, intent_text, name_of, turn_lines, turn_targets


def slot_rows(slots, fight=None):
    """One row per ring slot, top first. `slots` are engine slot lists."""
    rows = []
    n = len(slots)
    for i, slot in enumerate(slots):
        spec = CONTENT.modules[slot[ID]]
        before = slots[i - 1]
        amp = before[ID] == "amplifier" and not before[OFF]
        cheap = any(o[ID] == "coolant" and not o[OFF] for o in (before, slots[(i + 1) % n]))
        notes = []
        if amp:
            notes.append("boosted by Amp")
        if cheap and spec["oc_heat"]:
            notes.append("cheaper overclock")
        if spec["id"] == "capacitor" and fight is not None:
            notes.append("%d charge" % slot[CHARGE])
        if slot[OFF]:
            notes.append("offline")
        rows.append({"id": slot[ID], "name": spec["name"], "kind": spec["kind"], "text": spec["text"], "off": slot[OFF],
                     "amp": amp, "cheap": cheap, "charge": slot[CHARGE], "notes": notes,
                     "oc_heat": max(0, spec["oc_heat"] - (1 if cheap else 0))})
    return rows


def forecast(fight, overclock):
    """What firing right now would do: the numbers and one plain sentence."""
    trial = fight.clone()
    trial.peak_heat = trial.heat                # so that afterwards it holds the highest heat of this turn alone
    log = []
    trial.fire(overclock, log)
    dealt = sum(number for kind, number, _d in log if kind == "hit")
    taken = fight.hull - trial.hull + sum(number for kind, number, _d in log if kind == "heal")
    melt = trial.meltdowns > fight.meltdowns
    peak = max([fight.heat] + [trial.heat])
    parts = []
    if trial.outcome == "won":
        parts.append("Wins the fight")
    else:
        parts.append("Hits %d" % dealt)
        parts.append("you take %d" % taken)
    parts.append("heat ends at %d" % trial.heat)
    if melt:
        parts.append("MELTDOWN")
    if trial.outcome == "lost":
        parts.append("you lose")
    return {"text": ", ".join(parts) + ".", "dealt": dealt, "taken": taken, "heat": trial.heat, "peak": peak, "top": trial.peak_heat,
            "melt": melt, "wins": trial.outcome == "won", "loses": trial.outcome == "lost"}


def run_view(run, intents_shown):
    spec = run.spec
    fight = run.fight
    ship = CONTENT.ships[run.ship]
    if fight is None:                       # refit: show the fight that is coming
        preview = Fight(run.ring, run.current["enemy"], run.difficulty, ship["swaps"], run.hull, run.current["hp"])
    else:
        preview = fight
    enemy = CONTENT.enemies[preview.enemy]
    out = {
        "sector": {"id": run.sector, "name": spec["name"], "intro": spec["intro"], "log": spec["log"], "par": spec["par"]},
        "difficulty": run.difficulty, "ship": run.ship, "ship_name": ship["name"],
        "fight_no": run.index + 1, "fight_count": len(run.fights),
        "enemy": {"id": enemy["id"], "name": enemy["name"], "text": enemy["text"], "hp": preview.enemy_hp,
                  "hp_max": preview.enemy_hp_max, "shield": preview.enemy_shield, "armour": enemy["armour"]},
        "hull": preview.hull if run.phase != "cleared" else run.hull, "hull_max": preview.hull_max,
        "heat": preview.heat, "heat_max": MELT_LIMIT, "cool_limit": COOL_LIMIT, "shield": preview.shield,
        "mark": preview.mark, "decoy": preview.decoy,
        "turns": run.turns + (fight.turn if fight and run.phase == "fight" else 0),
        "peak_heat": max(run.peak_heat, fight.peak_heat if fight else 0),
        "meltdowns": run.meltdowns + (fight.meltdowns if fight and run.phase == "fight" else 0),
        "slots": slot_rows(preview.ring, fight),
        "swaps_left": preview.swaps_max - preview.swaps_used, "swaps_max": preview.swaps_max,
        "can_undo": run.phase == "fight" and bool(run.swapped),
        "intents": [{"kind": k, "value": v, "text": intent_text(k, v, preview.ring), "long": intent_long(k, v)}
                    for k, v in preview.intents(intents_shown)],
        "log": turn_lines(run.log), "log_targets": turn_targets(run.log),
    }
    if run.phase == "fight":
        top = preview.ring[0]
        out["can_overclock"] = not top[OFF]
        out["overclock_heat"] = preview.overclock_heat(0) + CONTENT.modules[top[ID]].get("self_heat", 0) * 2
        out["forecast"] = {"plain": forecast(preview, False), "over": forecast(preview, True) if not top[OFF] else None}
    return out


def map_view(progress):
    regions = []
    following = None
    for region in CONTENT.region_rows:
        sectors = []
        for s in region["sectors"]:
            have = progress.medals.get(s["id"], [])
            if following is None and "clear" not in have:
                following = s["id"]
            sectors.append({"id": s["id"], "name": s["name"], "par": s["par"], "intro": s["intro"],
                            "medals": [{"id": m, "name": MEDAL_NAMES[m], "earned": m in have} for m in MEDALS],
                            "best": progress.best_of(s["id"]),
                            "enemies": [CONTENT.enemies[f["enemy"]]["name"] for f in s["fights"]]})
        regions.append({"id": region["id"], "name": region["name"], "sectors": sectors})
    return {"regions": regions, "medals": progress.medal_count(), "medals_total": len(CONTENT.sector_rows) * len(MEDALS),
            "cleared": sum(1 for v in progress.medals.values() if "clear" in v), "sectors_total": len(CONTENT.sector_rows),
            "total_score": progress.total_score(), "next": following}


def hangar_view(progress, run):
    ship_id = run.ship if run else progress.ship
    ring = run.ring if run else progress.ring_for(ship_id)
    owned = progress.owned_modules()
    ships = progress.owned_ships()
    return {
        "ship": ship_id,
        "ships": [{"id": s["id"], "name": s["name"], "text": s["text"], "owned": s["id"] in ships} for s in CONTENT.ship_rows],
        "ring": list(ring),
        "slots": slot_rows([[mid, 0, False, False] for mid in ring]),
        "modules": [{"id": m["id"], "name": m["name"], "kind": m["kind"], "text": m["text"], "oc_heat": m["oc_heat"],
                     "owned": m["id"] in owned, "used": ring.count(m["id"]), "max": MAX_COPIES} for m in CONTENT.module_rows],
        "presets": [[name_of(m) for m in r] if r else None for r in progress.presets_for(ship_id)] if progress.has_presets() else None,
    }


def tree_view(progress):
    return {"tree": CONTENT.tree, "owned": list(progress.nodes), "earned": progress.cores_earned(), "left": progress.cores_left(),
            "can_buy": sum(1 for n in CONTENT.tree["nodes"] if skill_tree.can_buy(CONTENT.tree, progress.nodes, n["id"], progress.cores_earned()))}


def result_view(run, new_medals, new_best):
    earned = run.medals()
    return {"sector": run.spec["name"], "log": run.spec["log"], "score": run.score(), "difficulty": run.difficulty,
            "lines": [{"label": label, "points": points} for label, points in run.score_lines()],
            "turns": run.turns, "par": run.spec["par"], "peak_heat": run.peak_heat, "meltdowns": run.meltdowns,
            "medals": [{"id": m, "name": MEDAL_NAMES[m], "earned": m in earned, "new": m in new_medals} for m in MEDALS],
            "new_best": new_best}


__all__ = ["map_view", "run_view", "hangar_view", "tree_view", "result_view", "name_of"]
