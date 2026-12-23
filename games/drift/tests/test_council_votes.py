"""GI-23: Council votes. Opt-in; when funds pay for Housing or Integration Services but not both, a two-button vote backs
one path and refunds 15% of the cost of its next purchase this round. One vote a round, Reset this round undoes it."""
import json

from systems_helpers import acts_in, click_act


def _enable(env):
    env.region.votes_enabled = True


def test_votes_are_off_by_default_and_never_offered(game_env):
    region = game_env.region
    region.funds = 25.0
    assert region.vote_available() is False
    game_env.module.render()
    assert game_env.elements["decision-card"].hidden is True


def test_a_vote_is_offered_only_when_funds_cover_one_purchase_but_not_both(game_env):
    region = game_env.region
    _enable(game_env)
    for funds, expected in ((19.0, False), (20.0, True), (39.0, True), (40.0, False), (300.0, False)):
        region.funds = funds
        assert region.vote_available() is expected, funds
    region.funds = 30.0
    game_env.module.render()
    assert acts_in(game_env, "decision-card") == ["vote:housing", "vote:services"]
    assert "not both" in game_env.elements["decision-card"].innerHTML


def test_backing_a_path_refunds_a_share_of_its_next_purchase_only(game_env):
    region = game_env.region
    _enable(game_env)
    region.funds = 30.0
    game_env.module.render()
    click_act(game_env, "decision-card", "vote:services")
    assert region.vote == {"round": 1, "choice": "services"}
    assert "backed Integration Services" in game_env.elements["decision-card"].innerHTML
    assert acts_in(game_env, "decision-card") == []  # one vote a round
    region.invest("housing")  # a different path: no refund
    assert region.funds == 10.0
    region.funds = 30.0
    region.invest("services")
    assert round(region.funds, 6) == round(30.0 - 20.0 + 3.0, 6)  # 15% of 20 back
    assert region.rebate == {}  # used once
    assert region.spend_by_type["services"] == 17.0  # the ledger records the net cost
    assert region.cumulative_services_investment == 20.0  # the payback target still counts the full cost


def test_the_vote_and_an_unused_rebate_end_with_the_round(game_env):
    region = game_env.region
    _enable(game_env)
    region.funds = 30.0
    region.cast_vote("housing")
    assert region.rebate == {"housing": 0.15}
    game_env.advance_round()
    assert region.rebate == {}
    region.funds = 30.0
    assert region.vote_available() is True  # a new round, a new vote


def test_reset_this_round_takes_the_vote_back_with_the_funds(game_env):
    region = game_env.region
    _enable(game_env)
    region.funds = 30.0
    game_env.module._reset_undo_state()
    region.cast_vote("housing")
    region.invest("housing")
    assert game_env.module.reset_round() is True
    assert region.vote is None and region.rebate == {} and region.funds == 30.0
    assert region.vote_available() is True


def test_the_toggle_button_and_status(game_env):
    assert "Council votes: OFF" in game_env.elements["extras-body"].innerHTML
    click_act(game_env, "extras-body", "toggle:votes")
    assert game_env.region.votes_enabled is True
    assert "A vote appears above Advance Round" in game_env.elements["extras-body"].innerHTML


def test_a_vote_that_cannot_be_cast_does_nothing(game_env):
    region = game_env.region
    _enable(game_env)
    region.funds = 300.0
    assert region.cast_vote("housing") is False and region.cast_vote("nonsense") is False
    assert game_env.module.cast_vote_action("housing") == ""
    assert region.vote is None


def test_the_vote_rides_the_save_while_on(game_env):
    region = game_env.region
    assert "systems" not in game_env.module.get_state()
    _enable(game_env)
    assert game_env.module.get_state()["systems"] == {"votes": {}}
    region.funds = 30.0
    region.cast_vote("services")
    state = json.loads(json.dumps(game_env.module.get_state()))
    assert state["systems"]["votes"] == {"vote": {"round": 1, "choice": "services"}, "rebate": {"services": 0.15}}
    region.votes_enabled, region.vote, region.rebate = False, None, {}
    game_env.module.load_state(state)
    game_env.module.load_state(state)
    assert region.votes_enabled is True and region.vote["choice"] == "services" and region.rebate == {"services": 0.15}
    game_env.module.load_state({"round_number": 2})
    assert region.votes_enabled is False and region.vote is None and region.rebate == {}
    game_env.module.load_state({"systems": {"votes": {"vote": {"round": 0, "choice": "x"}, "rebate": {"housing": 9, "services": "a"}}}})
    assert region.votes_enabled is True and region.vote is None and region.rebate == {}
