"""GI-26: Emergency Response. Opt-in and needs the Crisis Calendar: in a surge round three responses with different prices
and effects are offered above Advance Round, each lasting two rounds; advancing without one is always allowed."""
import json

from systems_helpers import acts_in, click_act

# The calendar's first event is round 8 (a bumper harvest), then an Arrivals surge at round 12; round 25 is a Surge Test.


def _surge_setup(env, round_number=12):
    region = env.region
    region.calendar_enabled = True
    region.emergency_enabled = True
    region.round_number = round_number
    region.funds = 200.0
    return region


def test_the_calendar_has_a_surge_at_round_twelve_and_a_surge_test_at_twenty_five(game_env):
    region = _surge_setup(game_env)
    assert region.calendar_event()["kind"] == "surge"
    region.round_number = 25
    assert region.calendar_event()["kind"] == "boss"


def test_it_is_off_by_default_and_needs_the_calendar_and_a_surge_round(game_env):
    region = game_env.region
    region.round_number = 12
    region.calendar_enabled = True
    assert region.emergency_available() is False  # not switched on
    region.emergency_enabled = True
    region.calendar_enabled = False
    assert region.emergency_available() is False  # no calendar, no scheduled surge
    region.calendar_enabled = True
    region.round_number = 8  # a bumper harvest is not a surge
    assert region.emergency_available() is False
    region.round_number = 12
    assert region.emergency_available() is True


def test_the_three_responses_are_shown_with_their_prices(game_env):
    _surge_setup(game_env)
    game_env.module.render()
    assert acts_in(game_env, "decision-card") == ["emergency:shelter", "emergency:mutual_aid", "emergency:ration"]
    html = game_env.elements["decision-card"].innerHTML
    assert "30 funds" in html and "10 funds" in html and "free" in html and "press Advance Round without one" in html


def test_a_response_you_cannot_afford_is_disabled_but_the_free_one_is_not(game_env):
    region = _surge_setup(game_env)
    region.funds = 5.0
    game_env.module.render()
    assert acts_in(game_env, "decision-card") == ["emergency:ration"]
    assert game_env.module.emergency_action("shelter") == ""
    assert region.emergency is None and region.funds == 5.0


def test_shelter_costs_funds_and_adds_coverage_for_two_rounds(game_env):
    region = _surge_setup(game_env)
    base = region.coverage_bonus()
    game_env.module.render()
    click_act(game_env, "decision-card", "emergency:shelter")
    assert region.funds == 170.0 and region.emergency == {"round": 12, "choice": "shelter"}
    assert region.coverage_bonus() == base + 16.0
    assert acts_in(game_env, "decision-card") == []  # one response a round
    assert "Response in force: Open temporary shelter" in game_env.elements["decision-card"].innerHTML
    region.round_number = 13
    assert region.coverage_bonus() == base + 16.0  # still in force the round after
    region.round_number = 14
    assert region.coverage_bonus() == base and region.emergency_active() is None


def test_mutual_aid_is_cheap_and_lighter(game_env):
    region = _surge_setup(game_env)
    assert region.respond_emergency("mutual_aid") is True
    assert region.funds == 190.0 and region.coverage_bonus() == 8.0


def test_rationing_is_free_but_halves_integration_while_it_lasts(game_env):
    region = _surge_setup(game_env)
    region.capacity["services"] = 40.0
    region.total_arrivals = 500.0
    full = region.integration_this_round()
    assert region.respond_emergency("ration") is True
    assert region.funds == 200.0 and region.coverage_bonus() == 10.0
    assert region.integration_this_round() == full / 2
    region.round_number = 14
    assert region.integration_this_round() == full


def test_a_response_changes_what_the_surge_does_to_strain(game_env):
    strain = {}
    for name, response in (("plain", None), ("answered", "shelter")):
        r = game_env.module.RegionState()  # two fresh regions in the same surge round, the same buildings
        r.calendar_enabled = r.emergency_enabled = True
        r.round_number, r.funds = 12, 200.0
        r.capacity["housing"], r.total_arrivals = 100.0, 100.0
        if response:
            assert r.respond_emergency(response) is True
        r.advance_round()
        strain[name] = r.strain_fraction()
    assert strain["plain"] > 0 and strain["answered"] < strain["plain"]


def test_reset_this_round_takes_the_response_back(game_env):
    region = _surge_setup(game_env)
    game_env.module._reset_undo_state()
    region.respond_emergency("shelter")
    assert game_env.module.reset_round() is True
    assert region.emergency is None and region.funds == 200.0


def test_play_five_rounds_stops_before_a_surge_round_that_wants_a_response(game_env):
    region = _surge_setup(game_env, round_number=12)
    region.braced_rounds = [12]  # braced, so only the response is left for the player to choose
    advanced, reason = game_env.module.play_rounds(5)
    assert advanced == 0 and "pick a response" in reason and region.round_number == 12


def test_the_toggle_and_a_status_that_says_the_calendar_is_needed(game_env):
    click_act(game_env, "extras-body", "toggle:emergency")
    assert game_env.region.emergency_enabled is True
    assert "Crisis Calendar is off" in game_env.elements["extras-body"].innerHTML


def test_the_response_rides_the_save_while_it_matters(game_env):
    region = _surge_setup(game_env)
    region.respond_emergency("mutual_aid")
    state = json.loads(json.dumps(game_env.module.get_state()))
    assert state["systems"]["emergency"] == {"response": {"round": 12, "choice": "mutual_aid"}}
    region.emergency_enabled, region.emergency = False, None
    game_env.module.load_state(state)
    game_env.module.load_state(state)
    assert region.emergency_enabled is True and region.emergency == {"round": 12, "choice": "mutual_aid"}
    region.round_number = 15  # long past its two rounds: the save keeps only the switch
    assert game_env.module.get_state()["systems"]["emergency"] == {}
    game_env.module.load_state({"round_number": 4})
    assert region.emergency_enabled is False and region.emergency is None
    game_env.module.load_state({"systems": {"emergency": {"response": {"round": 12, "choice": "teleport"}}}})
    assert region.emergency_enabled is True and region.emergency is None
