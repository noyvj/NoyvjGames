"""R4-PS-12: the Mastery web. One point for each achievement ever earned and each world ever visited, spent on five
branches of six small nodes. No refunds. Separate from prestige: nothing here is lost or needs a reset (La62)."""

import sol_runstate as runstate
from sol_achievements import achievement_ids_earned
from sol_ft import add_hook, campaign_only, clean_ids, field, refuse, state, tick_hooks, view
from sol_rules import PLANETS
from sol_story import ACHIEVEMENTS

# branch: (name, hook kind, change per node, words, node names)
BRANCHES = {
    "drill": ("Drills", "yield", 0.02, "+2% production everywhere",
              ["Sharper Bits", "Greased Belts", "Night Shift", "Deep Seams", "Twin Drums", "Master Driller"]),
    "moss": ("Gardens", "restore", 0.03, "Recyclers restore 3% more",
             ["Window Box", "Moss Wall", "Tree Nursery", "Seed Vault", "Wet Meadow", "Old Forest"]),
    "thrift": ("Thrift", "generator_cost", -0.015, "miners 1.5% cheaper",
               ["Spare Parts", "Standard Bolts", "Bulk Order", "Reused Frames", "Patient Buyer", "No Waste"]),
    "cargo": ("Cargo", "route_cost", -0.03, "trade routes 3% cheaper",
              ["Lashing Straps", "Better Manifests", "Shared Holds", "Return Loads", "Known Lanes", "Old Hands"]),
    "bloom": ("Bloom", "terraform", 0.03, "terraforming 3% faster",
              ["Soil Test", "First Lichen", "Cloud Seeding", "Warm Springs", "Green Line", "Open Sky"]),
}
NODE_IDS = [f"{branch}{i + 1}" for branch, info in BRANCHES.items() for i in range(len(info[4]))]

field("mastery_nodes", list, clean_ids(NODE_IDS))
field("mastery_ach", list, clean_ids([a["id"] for a in ACHIEVEMENTS]))
field("mastery_worlds", list, clean_ids(list(PLANETS)))


def taken(branch):
    return sum(1 for i in range(len(BRANCHES[branch][4])) if f"{branch}{i + 1}" in state["mastery_nodes"])


for _branch, (_name, _kind, _step, _words, _nodes) in BRANCHES.items():
    add_hook(_kind, f"Mastery: {_name}", lambda _planet, b=_branch, s=_step: 1 + s * taken(b))


@campaign_only
def collect_points():
    for aid in achievement_ids_earned():
        if aid not in state["mastery_ach"]:
            state["mastery_ach"].append(aid)
    for world in PLANETS:
        if world in runstate.visited_bodies and world not in state["mastery_worlds"]:
            state["mastery_worlds"].append(world)


tick_hooks.append(collect_points)


def points_free():
    return len(state["mastery_ach"]) + len(state["mastery_worlds"]) - len(state["mastery_nodes"])


def _take(node_id):
    collect_points()
    if node_id not in NODE_IDS or node_id in state["mastery_nodes"]:
        return refuse("That node is not open.")
    branch, number = node_id[:-1], int(node_id[-1])
    if number != taken(branch) + 1:
        return refuse("Take the nodes of a branch in order.")
    if points_free() < 1:
        return refuse("No mastery points: earn an achievement or visit a new world.")
    state["mastery_nodes"].append(node_id)
    return f"{BRANCHES[branch][4][number - 1]} learned."


def _mastery_data():
    collect_points()
    return {
        "points": points_free(), "used": len(state["mastery_nodes"]), "total": len(NODE_IDS),
        "branches": [{"id": key, "name": name, "effect": words, "taken": taken(key),
                      "nodes": [{"id": f"{key}{i + 1}", "name": node} for i, node in enumerate(nodes)]}
                     for key, (name, _kind, _step, words, nodes) in BRANCHES.items()],
    }


view("mastery", _mastery_data, take=_take)
