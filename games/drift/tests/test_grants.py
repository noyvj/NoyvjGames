"""GI-7: Grant Applications. Opt-in; a grant asks for added capacity within five rounds and pays when met, or lapses with
no penalty. The schedule is fixed (the templates in order), so nothing is random."""
import json

from systems_helpers import click_act

from drift_rules import GRANT_FIRST_ROUND, GRANT_ROUNDS, GRANT_TEMPLATES  # noqa: E402


def _play_to(env, round_number):
    while env.region.round_number < round_number:
        env.advance_round()


def test_grants_are_off_by_default_and_never_offered(game_env):
    region = game_env.region
    _play_to(game_env, 8)
    assert region.grants_enabled is False and region.grants["active"] is None
    assert game_env.elements["decision-card"].hidden is True


def test_the_first_grant_is_offered_when_round_four_begins(game_env):
    region = game_env.region
    region.grants_enabled = True
    _play_to(game_env, GRANT_FIRST_ROUND - 1)
    assert region.grants["active"] is None
    game_env.advance_round()
    active = region.grants["active"]
    assert active["id"] == GRANT_TEMPLATES[0]["id"] and active["start"] == 4
    assert active["deadline"] == 4 + GRANT_ROUNDS - 1
    card = game_env.elements["decision-card"]
    assert card.hidden is False and "Language Hub Grant" in card.innerHTML and "lapses" in card.innerHTML


def test_meeting_the_goal_pays_the_reward_when_the_round_ends(game_env):
    region = game_env.region
    region.grants_enabled = True
    _play_to(game_env, 4)
    assert region.grant_met() is False
    for _ in range(2):
        region.invest("services")  # 2 x 8 = 16 units
    assert region.grant_met() is True
    assert "pays out when this round ends" in game_env.module.grant_card_text()
    funds = region.funds
    income = region.integration_contribution() + 50.0 * (1 - region.strain_fraction())
    game_env.advance_round()
    assert round(region.funds - funds - income, 6) == 70.0
    assert region.grants["done"] == 1 and region.grants["active"] is None
    assert region.grants["last"]["result"] == "paid"
    assert "Grant paid" in game_env.elements["decision-card"].innerHTML


def test_a_missed_grant_lapses_with_no_penalty_and_the_next_one_follows(game_env):
    region = game_env.region
    region.grants_enabled = True
    _play_to(game_env, 4)
    deadline = region.grants["active"]["deadline"]
    _play_to(game_env, deadline)  # the deadline round has not been completed yet
    assert region.grants["active"] is not None
    funds = region.funds
    game_env.advance_round()  # completes the deadline round
    assert region.grants["lapsed"] == 1 and region.grants["active"] is None
    assert region.funds - funds < 70.0  # only the round's own income, no reward and nothing taken away
    assert "lapsed" in game_env.elements["decision-card"].innerHTML
    _play_to(game_env, region.round_number + 2)
    assert region.grants["active"]["id"] == GRANT_TEMPLATES[1]["id"]  # the fixed order


def test_the_gain_is_counted_from_the_offer_not_from_what_was_already_built(game_env):
    region = game_env.region
    region.capacity["services"] = 40.0
    region.grants_enabled = True
    _play_to(game_env, 4)
    assert region.grant_progress()["services"] == (0.0, 16.0)
    region.invest("services")
    assert region.grant_progress()["services"] == (8.0, 16.0)


def test_the_balanced_grant_needs_both_capacities(game_env):
    region = game_env.region
    region.grants_enabled = True
    region.grants["offers"] = 3
    region.grants["next_round"] = 1
    region.advance_round()
    assert region.grants["active"]["id"] == "balanced_growth"
    region.capacity["housing"] += 20.0
    assert region.grant_met() is False
    region.capacity["services"] += 16.0
    assert region.grant_met() is True


def test_the_toggle_button_and_the_status_line(game_env):
    assert "Grant Applications: OFF" in game_env.elements["extras-body"].innerHTML
    click_act(game_env, "extras-body", "toggle:grants")
    assert game_env.region.grants_enabled is True
    assert "Grants paid: 0" in game_env.elements["extras-body"].innerHTML


def test_grants_round_trip_through_a_save_and_old_saves_load(game_env):
    region = game_env.region
    assert "systems" not in game_env.module.get_state()
    region.grants_enabled = True
    _play_to(game_env, 5)
    region.invest("services")
    state = json.loads(json.dumps(game_env.module.get_state()))
    saved = state["systems"]["grants"]
    assert saved["active"]["id"] == "language_hub" and saved["offers"] == 1
    before = dict(region.grants["active"])
    region.grants_enabled = False
    region.grants = region.new_grants()
    assert game_env.module.load_state(state) is True
    assert region.grants_enabled is True and region.grants["active"] == before
    game_env.module.load_state(state)  # loading the same save twice gives the same result
    assert region.grants["active"] == before and region.grants["offers"] == 1
    game_env.module.load_state({"round_number": 3})
    assert region.grants_enabled is False and region.grants["active"] is None


def test_a_damaged_grant_save_falls_back_to_the_default(game_env):
    region = game_env.region
    bad = [
        "junk", {"offers": -3}, {"active": {"id": "nope", "start": 4, "deadline": 8, "base": {}}},
        {"active": {"id": "lifelines", "start": 4, "deadline": 99, "base": {"infrastructure": 0}}},
        {"active": {"id": "lifelines", "start": 4, "deadline": 8, "base": {"infrastructure": "x"}}},
        {"last": {"id": "lifelines", "result": "won", "round": 3}},
    ]
    for raw in bad:
        game_env.module.load_state({"systems": {"grants": raw}})
        assert region.grants["active"] is None and region.grants["last"] is None, raw
        assert region.grants["offers"] == 0, raw
