"""LA-13 / GF-2: the legacy tree, its requirements, the new perks and the early goals."""
import json


def test_new_perks_need_their_branch_first(game_env):
    m = game_env.module
    m.legacy_points = 10
    assert m.buy_legacy_perk("capture_start") is False
    assert m.buy_legacy_perk("mentor_methods") is True and m.buy_legacy_perk("capture_start") is True
    assert m.legacy_points == 6 and game_env.farm.decoupling_investment["capture"] == 1


def test_inherited_capture_and_the_heritage_line(game_env):
    m = game_env.module
    m.legacy_perks = {"mentor_methods": 1, "capture_start": 1, "heritage_line": 1}
    game_env.farm.funds = 500
    game_env.farm.invest_genetics()
    assert game_env.farm.genetics_pending == [2]


def test_without_the_heritage_line_breeding_takes_three_rounds(game_env):
    game_env.farm.funds = 500
    game_env.farm.invest_genetics()
    assert game_env.farm.genetics_pending == [3]


def test_second_opinion_once_per_generation(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.policy_offer_pending = True
    farm.policy_offer = farm.draw_policy_offer()
    first = list(farm.policy_offer)
    assert farm.ask_second_opinion() is False  # no perk yet
    m.legacy_perks = {"heritage_flock": 1, "second_opinion": 1}
    assert farm.ask_second_opinion() is True and farm.policy_offer != first and len(farm.policy_offer) == 2
    assert farm.ask_second_opinion() is False


def test_early_certification_is_a_goal_worth_a_point(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.certified = True
    farm.certified_round = 12
    assert m.handover_points() == 2
    assert m.generation_goals()[0][1] is True
    farm.certified_round = 16
    assert m.handover_points() == 1 and m.generation_goals()[0][1] is False


def test_the_new_fields_save_only_when_set(game_env):
    m = game_env.module
    state = m.get_state()
    assert "certified_round" not in state and "second_opinion_used" not in state
    game_env.farm.certified, game_env.farm.certified_round, game_env.farm.second_opinion_used = True, 9, True
    m.load_state(m.get_state())
    assert game_env.farm.certified_round == 9 and game_env.farm.second_opinion_used is True


def test_a_bad_certified_round_in_a_save_is_dropped(game_env):
    m = game_env.module
    state = m.get_state()
    state["certified"] = True
    state["certified_round"] = "soon"
    m.load_state(state)
    assert game_env.farm.certified is True and game_env.farm.certified_round is None
    state["certified"] = False
    state["certified_round"] = 7
    m.load_state(state)
    assert game_env.farm.certified_round is None


def test_the_tree_matches_the_perks(game_env):
    m = game_env.module
    data = json.loads(m.legacy_tree_json())
    nodes = {n["id"]: n for n in data["tree"]["nodes"]}
    assert len(nodes) == 9
    assert nodes["family_savings_2"]["requires"] == ["family_savings_1"]
    assert nodes["capture_start"]["requires"] == ["mentor_methods"]
    assert data["owned"] == [] and data["earned"] == 0


def test_buying_through_the_tree(game_env):
    m = game_env.module
    m.legacy_points = 3
    data = json.loads(m.buy_legacy_node("family_savings_2"))
    assert data["owned"] == []
    data = json.loads(m.buy_legacy_node("family_savings_1"))
    assert data["owned"] == ["family_savings_1"] and data["earned"] == 3 and m.legacy_points == 2


def test_goals_and_locks_show(game_env):
    m = game_env.module
    m.render()
    game_env.farm.certified = True
    m.render()
    assert "○ Certified by round 15" in game_env.elements["succession-goals"].innerHTML
    assert game_env.elements["perk-capture-start-button"].disabled is True
    assert "Needs Mentor's Methods" in game_env.elements["perk-capture-start-button"].title
    assert m.barn_card_state(m.barn_by_id("farmhouse"))[2] == "Buy the Heritage Farmhouse legacy perk."


def test_the_buttons_buy_and_ask(game_env):
    m = game_env.module
    m.legacy_points = 4
    game_env.farm.certified = True
    m.render()
    game_env.elements["perk-mentor-methods-button"].dispatch("click")
    game_env.elements["perk-capture-start-button"].dispatch("click")
    assert game_env.farm.decoupling_investment["capture"] == 1 and m.legacy_points == 0


def test_the_farmhouse_perk_unlocks_the_barn(game_env):
    m = game_env.module
    m.legacy_points = 5
    for name in ("heritage_flock", "second_opinion", "heritage_farmhouse"):
        assert m.buy_legacy_perk(name) is True
    assert "farmhouse" in m.barns_unlocked and m.barn_is_unlocked("farmhouse")


def test_a_new_generation_keeps_every_inherited_perk(game_env):
    m = game_env.module
    m.legacy_perks = {"mentor_methods": 1, "capture_start": 1, "heritage_flock": 1, "second_opinion": 1}
    game_env.farm.certified = True
    assert m.hand_over_farm() is not None
    assert game_env.farm.decoupling_investment["capture"] == 1 and game_env.farm.decoupling_investment["feed"] == 1
    assert game_env.farm.second_opinion_used is False


def test_second_opinion_button_shows_only_while_an_offer_is_open(game_env):
    m = game_env.module
    m.legacy_perks = {"heritage_flock": 1, "second_opinion": 1}
    farm = game_env.farm
    farm.certified = True
    m.render()
    assert game_env.elements["policy-second-opinion-button"].hidden is True
    farm.policy_offer_pending = True
    farm.policy_offer = farm.draw_policy_offer()
    m.render()
    assert game_env.elements["policy-second-opinion-button"].hidden is False
    game_env.elements["policy-second-opinion-button"].dispatch("click")
    assert farm.second_opinion_used is True and game_env.elements["policy-second-opinion-button"].hidden is True
