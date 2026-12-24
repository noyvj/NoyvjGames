import json
import random

from helpers import PLANS, fresh, play_plan, send

import game
import skill_tree
from content import CONTENT

COST = sum(n["cost"] for n in CONTENT.tree["nodes"])


def test_the_whole_tree_is_affordable_from_the_starting_kit_medals():
    """No purchase order can lock you out: the starting kit alone earns more cores (one per medal) than the tree costs."""
    assert skill_tree.validate(CONTENT.tree) == []
    provable = 0
    for sector, kinds in PLANS.items():
        provable += 3 if {"quick", "cool"} <= set(kinds) else 0
    assert provable == 36 and COST == 22 <= provable


def earn(sectors):
    for sector in sectors:
        for kind in ("quick", "cool"):
            play_plan(sector, kind)
            send("chart")


def test_medals_are_cores_and_nodes_unlock_things():
    view = fresh()
    assert view["tree"]["earned"] == 0 and view["tree"]["can_buy"] == 0
    assert "Not enough" in send("buy", node="missile")["message"]
    earn(["s01", "s02"])
    view = send("open")
    assert view["tree"]["earned"] == 6 and view["map"]["total_score"] > 0
    assert "need" in send("buy", node="lance")["message"].lower()
    view = send("buy", node="missile")
    assert view["tree"]["left"] == 4
    assert [m for m in view["hangar"]["modules"] if m["id"] == "missile"][0]["owned"]
    assert send("set", slot=0, module="missile")["hangar"]["ring"][0] == "missile"
    assert "Already" in send("buy", node="missile")["message"]
    send("buy", node="skiff")
    view = send("ship", ship="skiff")
    assert view["hangar"]["ship"] == "skiff" and len(view["hangar"]["ring"]) == 5


def test_presets_need_the_tool():
    fresh()
    assert "Unlock" in send("preset_save", n=0)["message"]
    earn(["s01"])
    send("buy", node="presets")
    for slot, module in enumerate(CONTENT.ships["wren"]["default"]):
        send("set", slot=slot, module=module)
    send("move", a=0, b=5)
    kept = send("preset_save", n=1)["hangar"]["ring"]
    send("move", a=0, b=5)
    view = send("preset_load", n=1)
    assert view["hangar"]["ring"] == kept and view["hangar"]["presets"][0] is None
    assert "empty" in send("preset_load", n=2)["message"]


def test_save_round_trip_mid_fight_and_no_mutation():
    fresh()
    earn(["s01"])
    send("buy", node="decoy")
    send("start", sector="s04")
    send("engage")
    send("swap", slot=2)
    send("fire", overclock=True)
    before = send("open")
    saved = game.get_state()
    assert saved == game.get_state(), "serialising changes nothing"
    text = json.dumps(saved)
    fresh()
    game.load_state(json.loads(text))
    after = send("open")
    assert after["run"] == dict(before["run"], log=[], log_targets=[])
    assert after["tree"] == before["tree"] and after["map"] == before["map"]
    assert game.get_state() == saved


def test_old_partial_and_tampered_saves_load():
    for data in ({}, None, {"version": 9}, {"progress": 3, "run": []}, {"progress": {"medals": {"zz": ["clear"], "s01": "x"}}}):
        game.load_state(data)
        assert send("open")["phase"] == "map"
    game.load_state({"progress": {"nodes": ["mirror", "scanner", "heron"], "medals": {"s01": ["clear", "junk"]},
                                  "stats": {"turns": -4, "runs": True}, "best": {"s01": {"normal": 500, "silly": 9}},
                                  "rings": {"wren": ["mirror"] * 6}},
                     "run": {"sector": "s01", "ship": "heron", "ring": CONTENT.ships["heron"]["default"]}})
    view = send("open")
    assert view["tree"]["owned"] == [], "nodes that cost more than the medals are dropped"
    assert view["phase"] == "map" and view["map"]["total_score"] == 500 and view["stats"]["turns"] == 0
    assert view["hangar"]["ring"] == CONTENT.ships["wren"]["default"]


def test_random_requests_never_break_it():
    rng = random.Random(7)
    fresh()
    earn(["s01", "s02", "s03", "s04", "s05", "s06", "s07", "s08"])
    for node in CONTENT.tree["nodes"]:
        send("buy", node=node["id"])
    assert send("open")["tree"]["left"] == 24 - COST
    modules = [m["id"] for m in CONTENT.module_rows]
    for _ in range(4000):
        action = rng.choice(["start", "ship", "set", "move", "engage", "swap", "fire", "fire", "fire", "fire", "retry", "leave",
                             "reset_turn", "preset_save", "preset_load"])
        send(action, sector="s%02d" % rng.randint(1, 12), ship=rng.choice(["wren", "skiff", "heron"]), slot=rng.randint(0, 8),
             module=rng.choice(modules), a=rng.randint(0, 8), b=rng.randint(0, 8), overclock=rng.random() < 0.5, n=rng.randint(0, 2))
        run = game.GAME.run
        if run and run.fight:
            assert 0 <= run.fight.heat <= 10 and 0 <= run.fight.hull <= run.fight.hull_max
    saved = game.get_state()
    game.load_state(json.loads(json.dumps(saved)))
    assert game.get_state() == saved
