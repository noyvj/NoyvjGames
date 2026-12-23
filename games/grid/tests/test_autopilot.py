"""GC-16 autopilot manager: bought in the Automation branch of the upgrade tree, follows a priority list (a plant type or
the cheapest renewable plus a funds reserve), runs up to five rounds and stops at the first disruption, breakdown or offer.
It only builds: never retires, never goes under the reserve."""
import copy
import json
from pathlib import Path

import skill_tree

from .pagefiles import page_text

QUIET_SEED = "GRID-BCDFG"


def _give(game_env, *nodes):
    g = game_env.module
    g.runstate.career["points"] = 50
    g.runstate.career["unlocked"] = list(nodes)
    g._sync_perks()


def test_the_automation_branch_is_in_the_tree_and_needs_the_first_manager(game_env):
    g = game_env.module
    assert skill_tree.validate(g.CAREER_TREE) == []
    assert g.CAREER_UNLOCKS["autopilot_basic"]["branch"] == "automation" and g.CAREER_UNLOCKS["autopilot_basic"]["requires"] == []
    assert g.CAREER_UNLOCKS["autopilot_smart"]["requires"] == ["autopilot_basic"]
    g.runstate.career["points"] = 50
    assert g.unlock_career_perk("autopilot_smart") is False  # needs the first manager
    assert g.unlock_career_perk("autopilot_basic") is True and g.unlock_career_perk("autopilot_smart") is True
    assert game_env.state.autopilot_slots() == 3


def test_without_a_manager_nothing_can_be_set_and_nothing_is_built(game_env):
    s = game_env.state
    assert s.autopilot_slots() == 0
    assert s.set_autopilot_rule(0, "wind", 0) is False
    assert s.autopilot_step() == []
    game_env.module.render()
    assert "No manager hired yet" in game_env.elements["autopilot-text"].innerText
    assert game_env.elements["autopilot-run-button"].disabled is True


def test_the_basic_manager_builds_one_unit_per_rule_and_keeps_the_reserve(game_env):
    _give(game_env, "autopilot_basic")
    s = game_env.state
    assert s.autopilot_slots() == 2
    assert s.set_autopilot_rule(0, "wind", 0) and s.set_autopilot_rule(1, "solar", 400)
    assert s.set_autopilot_rule(2, "gas", 0) is False  # third slot not unlocked
    assert s.set_autopilot_rule(0, "cheapest_renewable", 0) is False  # the smart manager's choice
    s.funds = 500
    assert s.autopilot_step() == ["wind"]  # solar would leave 500-70-80 = 350 < 400
    assert s.funds == 430 and s.plant_counts["wind"] == 1
    assert s.autopilot_step() == ["wind"]  # only one unit per rule, whatever the demand


def test_the_smart_manager_builds_what_demand_needs_and_can_pick_the_cheapest_renewable(game_env):
    _give(game_env, "autopilot_basic", "autopilot_smart")
    s = game_env.state
    assert s.set_autopilot_rule(0, "cheapest_renewable", 0)
    s.funds = 5000
    built = s.autopilot_step()
    assert built == ["wind", "wind", "wind"]  # wind is the cheapest renewable (70); 3 is the cap per round
    assert s.autopilot_step() == ["wind", "wind", "wind"]
    s.plant_counts["wind"] = 50
    assert s.autopilot_step() == []  # capacity already covers next round's demand
    s.cumulative_built["wind"] = 0
    s.cumulative_built["solar"] = 30  # a long-built solar fleet is now the cheapest renewable
    assert s._autopilot_pick("cheapest_renewable") == "solar"


def test_the_manager_never_retires_and_never_builds_into_a_paused_round(game_env):
    _give(game_env, "autopilot_basic")
    s = game_env.state
    s.set_autopilot_rule(0, "wind", 0)
    s.funds = 1000
    s.plant_counts["coal"] = 2
    s.town_protest = True
    assert s.autopilot_step() == [] and s.plant_counts["wind"] == 0 and s.plant_counts["coal"] == 2
    s.town_protest = False
    s.autopilot_step()
    assert s.plant_counts["coal"] == 2


def test_the_run_button_plays_up_to_five_rounds_and_stops_at_a_disruption(game_env):
    _give(game_env, "autopilot_basic")
    s = game_env.state
    s.set_autopilot_rule(0, "wind", 0)
    s.funds = 3000
    game_env.elements["autopilot-run-button"].dispatch("click", None)
    assert s.round_number == 6 and s.plant_counts["wind"] == 5  # five rounds, one wind each
    assert "Auto-advanced 5 round(s)" in game_env.elements["auto-advance-status"].innerText
    t = game_env.module.state
    t.last_event = None
    # a disruption stops the run early
    game_env.module.runstate.auto_advance_message = ""
    t.plant_counts["coal"] = 40  # high emissions make a disruption certain in a few rounds
    t.emissions = 100000
    for _ in range(3):
        game_env.elements["autopilot-run-button"].dispatch("click", None)
        if t.last_event is not None:
            break
    assert t.last_event is not None
    assert "Stopped: a disruption hit" in game_env.elements["auto-advance-status"].innerText


def test_the_run_button_needs_a_rule_and_waits_for_open_offers(game_env):
    _give(game_env, "autopilot_basic")
    m = game_env.module
    m.render()
    assert game_env.elements["autopilot-run-button"].disabled is True  # no rule yet
    game_env.state.set_autopilot_rule(0, "wind", 0)
    m.render()
    assert game_env.elements["autopilot-run-button"].disabled is False
    game_env.state.policy_lever_available = True
    m.render()
    assert game_env.elements["autopilot-run-button"].disabled is True


def test_the_rule_buttons_cycle_the_plant_and_the_reserve(game_env):
    _give(game_env, "autopilot_basic")
    el = game_env.elements
    m = game_env.module
    m.render()
    assert el["autopilot-rule-1-plant"].hidden is False and el["autopilot-rule-3-plant"].hidden is True
    assert el["autopilot-rule-1-plant"].innerText == "Rule 1: (empty)"
    el["autopilot-rule-1-plant"].dispatch("click", None)
    assert game_env.state.autopilot_rules == [{"plant": "coal", "reserve": 0}]
    el["autopilot-rule-1-plant"].dispatch("click", None)
    assert game_env.state.autopilot_rules[0]["plant"] == "gas"
    el["autopilot-rule-1-reserve"].dispatch("click", None)
    assert game_env.state.autopilot_rules[0]["reserve"] == 100
    assert el["autopilot-rule-1-reserve"].innerText == "keep 100 back"
    assert "1. Build gas while funds stay above 100." in el["autopilot-text"].innerText
    assert el["autopilot-summary"].innerText == "Autopilot: 1 rule(s)"


def test_rules_save_only_when_set_and_round_trip_validated(game_env):
    _give(game_env, "autopilot_basic")
    m = game_env.module
    assert "autopilot_rules" not in m.get_state()
    game_env.state.set_autopilot_rule(0, "wind", 200)
    data = m.get_state()
    assert data["autopilot_rules"] == [{"plant": "wind", "reserve": 200}]
    game_env.state.autopilot_rules = []
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert m.state.autopilot_rules == [{"plant": "wind", "reserve": 200}]
    bad = copy.deepcopy(data)
    bad["autopilot_rules"] = [{"plant": "lava", "reserve": 0}, {"plant": "gas", "reserve": 7}, "x", {"plant": "gas", "reserve": 400}] * 3
    m.load_state(bad)
    assert m.state.autopilot_rules == [{"plant": "gas", "reserve": 400}] * 3
    bad["autopilot_rules"] = "no"
    m.load_state(bad)
    assert m.state.autopilot_rules == []


def test_the_sandbox_has_every_manager(game_env):
    m = game_env.module
    m.sandbox_enter()
    assert game_env.state.autopilot_slots() == 3
    m.sandbox_leave()


def test_markup_and_pc_config():
    html = page_text("index.html")
    ids = ["autopilot-panel", "autopilot-summary", "autopilot-text", "autopilot-run-button"]
    ids += [f"autopilot-rule-{i}-{k}" for i in (1, 2, 3) for k in ("plant", "reserve")]
    for id_ in ids:
        assert f'id="{id_}"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert any(c["id"] == "pc-autopilot-panel" and "#autopilot-panel" in c["members"] for c in config["composites"])
