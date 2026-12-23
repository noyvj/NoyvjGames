"""GH-4 Loop Lab: patents from finished chains, the skill tree, the options a chain may opt into, and their saves."""
import copy
import json

import skill_tree


def close_a_chain(env):
    """A chain with enough circular supply to run one fully closed cycle."""
    chain = env.chain
    chain.funds = 1000
    for _ in range(11):
        env.invest_circularity("recycle")
    env.advance_cycle()
    assert env.chain.first_loop_closed_cycle == 1


def confirm(env):
    env.module._confirm_dialog_ask = lambda **kw: kw["on_confirm"]()


def click(env, element_id):
    env.elements[element_id].dispatch("click", None)


def unlock_all(env):
    env.module.career_lab["patents"] = 16
    for node in ("seed_1", "seed_2", "seed_3", "modular", "depot", "bay"):
        env.module.on_lab_buy(node)


def test_the_tree_is_well_formed_and_costs_sixteen(game_env):
    tree = game_env.module.LAB_TREE
    assert skill_tree.validate(tree) == []
    assert skill_tree.totals(tree, [])["total_cost"] == 16


def test_a_closed_chain_earns_patents_when_it_is_finished(game_env):
    m = game_env.module
    confirm(game_env)
    close_a_chain(game_env)
    assert m.career_lab["patents"] == 0  # only a FINISHED chain pays
    game_env.reset_chain()
    assert m.career_lab["patents"] == 3  # closed early on a standard chain
    game_env.reset_chain()  # an empty chain files nothing
    assert m.career_lab["patents"] == 3


def test_what_each_kind_of_chain_earns(game_env):
    m, chain = game_env.module, game_env.chain
    assert m.patents_for(chain) == 0
    chain.circular_fraction_log = [0.1, 0.2, 0.3, 0.4, 0.5]
    assert m.patents_for(chain) == 1
    chain.first_loop_closed_cycle = 30
    assert m.patents_for(chain) == 2
    chain.first_loop_closed_cycle = 3
    assert m.patents_for(chain) == 3
    chain.assist_used = True
    assert m.patents_for(chain) == 1
    chain.assist_used, chain.tuning = False, {"funds": 500}
    assert m.patents_for(chain) == 0


def test_buying_nodes_spends_patents_in_order(game_env):
    m = game_env.module
    m.career_lab["patents"] = 3
    m.on_lab_buy("seed_2")  # needs seed_1 first
    assert m.career_lab["owned"] == []
    m.on_lab_buy("seed_1")
    m.on_lab_buy("seed_2")
    assert m.career_lab["owned"] == ["seed_1", "seed_2"] and m.lab_points_left() == 0
    m.on_lab_buy("modular")
    assert "modular" not in m.career_lab["owned"]
    assert "0 patents" in game_env.elements["lab-summary"].innerText


def test_nothing_is_offered_until_it_is_unlocked(game_env):
    el, chain = game_env.elements, game_env.chain
    for element_id in ("lab-funds-button", "lab-variant-repair-button", "lab-variant-recycle-button", "lab-bay-button"):
        assert el[element_id].hidden is True
    click(game_env, "lab-variant-repair-button")
    click(game_env, "lab-funds-button")
    click(game_env, "lab-bay-button")
    assert chain.lab_used() is False and chain.funds == 300


def test_starting_funds_and_variants_are_chosen_before_the_first_purchase(game_env):
    m, chain = game_env.module, game_env.chain
    unlock_all(game_env)
    click(game_env, "lab-funds-button")
    assert chain.funds == 450 and chain.lab_funds == 150
    click(game_env, "lab-funds-button")
    assert chain.funds == 300 and chain.lab_funds == 0
    click(game_env, "lab-variant-repair-button")
    assert chain.unit_cost("repair") == 30 and chain.supply_per_unit("repair") == 5.5
    game_env.invest_circularity("repair")
    assert chain.funds == 270 and chain.measure_supply("repair") == 5.5
    click(game_env, "lab-variant-repair-button")  # too late: something is bought
    assert chain.lab_variants == ["repair"] and game_env.elements["lab-variant-repair-button"].disabled
    click(game_env, "lab-funds-button")
    assert chain.lab_funds == 0
    assert m.best_key("electronics") == "electronics:lab"


def test_the_fourth_slot_stops_at_three_and_counts_with_reuse(game_env):
    chain = game_env.chain
    unlock_all(game_env)
    chain.funds = 500
    for _ in range(4):
        click(game_env, "lab-bay-button")
    assert chain.lab_bay == 3 and chain.funds == 500 - 3 * 55
    assert chain.measure_supply("reuse") == 30.0 == chain.internal_circular_supply()
    assert game_env.elements["lab-bay-button"].disabled


def test_a_custom_chain_takes_no_starting_funds(game_env):
    chain = game_env.chain
    unlock_all(game_env)
    click(game_env, "lab-funds-button")
    assert chain.set_tuning({"funds": 500, "target": 50, "cap": 2.5, "cost": 1.0})
    assert chain.lab_funds == 0 and chain.funds == 500
    assert chain.set_lab_funds(150) is False


def test_saves_round_trip_and_old_saves_load_unchanged(game_env):
    m = game_env.module
    plain = m.get_state()
    assert not {"lab_funds", "lab_variants", "lab_bay", "career"} & set(plain)
    unlock_all(game_env)
    click(game_env, "lab-funds-button")
    click(game_env, "lab-variant-recycle-button")
    click(game_env, "lab-bay-button")
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["lab_funds"] == 150 and saved["lab_variants"] == ["recycle"] and saved["lab_bay"] == 1
    assert saved["career"]["lab"]["patents"] == 16
    m.load_state(copy.deepcopy(plain))
    assert m.chain.lab_used() is False and m.career_lab == {"patents": 0, "owned": []}
    m.load_state(copy.deepcopy(saved))
    assert m.get_state() == saved and m.load_report == []


def test_bad_lab_values_are_dropped(game_env):
    m = game_env.module
    data = m.get_state()
    data.update(lab_funds=999, lab_variants="repair", lab_bay=9, career={"lab": {"patents": 2, "owned": ["bay", "seed_1", 4]}})
    m.load_state(data)
    assert m.chain.lab_used() is False
    assert m.career_lab == {"patents": 2, "owned": ["seed_1"]}
    assert any("Loop Lab" in name or "Bay" in name for name, _ in m.load_report)
