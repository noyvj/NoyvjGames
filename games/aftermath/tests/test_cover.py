"""GE-12: insurance and a double-down bet between events (opt-in, priced from the preview range, refundable)."""

import pytest


def _press(game_env, kind):
    game_env.elements[f"cover-{kind}-button"].dispatch("click", None)


def test_prices_come_from_the_shown_range(game_env):
    m = game_env.module
    run = m.RunState(run_number=2)
    low, high = m.expected_damage_range(run)
    quote = run.cover_quote()
    assert (quote["low"], quote["high"]) == (low, high)
    assert quote["premium"] == m.insurance_premium(low, high) == int(-(-0.5 * (low + high) / 2 // 1))
    assert quote["stake"] == m.BET_STAKE == 20
    assert quote["limit"] == m.bet_limit(low, high) == round(0.85 * (low + high) / 2, 1)


def test_insurance_pays_the_premium_now_and_returns_sixty_percent_of_the_damage(game_env):
    m = game_env.module
    run = m.RunState(run_number=2)
    quote = run.cover_quote()
    start = run.resources
    assert run.set_cover("insurance") is True and run.resources == start - quote["premium"]
    preview, _sev = m.expected_next_event_damage(run)
    run.resolve_next_event()
    entry = run.event_log[0]
    assert abs(entry["damage"] - preview) < 1e-9
    assert entry["cover"] == {"kind": "insurance", "paid": quote["premium"], "back": round(entry["damage"] * 0.6, 1)}
    assert abs(run.resources - (start - quote["premium"] - entry["damage"] + entry["cover"]["back"])) < 1e-9
    assert run.cover is None and run.damage_taken == entry["damage"]  # the damage itself is still recorded in full


def test_a_won_bet_returns_one_and_a_half_times_the_stake(game_env):
    m = game_env.module
    run = m.RunState(run_number=2)
    run.set_cover("bet")
    limit = run.cover["limit"]
    start = run.resources
    run.resilience_capacity = 17  # invest until the damage is far under the limit
    run.resolve_next_event()
    entry = run.event_log[0]
    assert entry["damage"] <= limit
    assert entry["cover"] == {"kind": "bet", "paid": 20, "back": 30.0}
    assert abs(run.resources - (start - entry["damage"] + 30)) < 1e-9


def test_a_lost_bet_spends_only_the_stake(game_env):
    m = game_env.module
    run = m.RunState(run_number=2)
    run.set_cover("bet")
    limit = run.cover["limit"]
    start = run.resources
    run.resolve_next_event()  # nothing invested: the damage is at the shown midpoint, over the 85% limit
    entry = run.event_log[0]
    assert entry["damage"] > limit
    assert entry["cover"] == {"kind": "bet", "paid": 20, "back": 0}
    assert abs(run.resources - (start - entry["damage"])) < 1e-9
    assert m.cover_text(entry["cover"]) == "bet lost (stake 20)"


def test_the_player_can_invest_after_betting_to_reach_the_limit(game_env):
    m = game_env.module
    run = m.RunState(run_number=2)
    run.set_cover("bet")
    assert m.expected_next_event_damage(run)[0] > run.cover["limit"]
    while m.expected_next_event_damage(run)[0] > run.cover["limit"] and run.invest_resilience():
        pass
    assert m.expected_next_event_damage(run)[0] <= run.cover["limit"]
    run.resolve_next_event()
    assert run.event_log[0]["cover"]["back"] == 30.0


def test_one_cover_at_a_time_and_cancelling_refunds_the_full_price(game_env):
    run = game_env.module.RunState(run_number=2)
    start = run.resources
    assert run.set_cover("insurance") is True
    assert run.set_cover("bet") is False and run.set_cover("insurance") is False
    assert run.clear_cover() is True and run.resources == start and run.cover is None
    assert run.clear_cover() is False
    assert run.set_cover("bet") is True and run.set_cover("nonsense") is False


def test_cover_needs_the_resources_and_closes_with_the_run_and_for_challenge_runs(game_env):
    m = game_env.module
    run = m.RunState(run_number=2)
    run.resources = 5
    assert run.set_cover("insurance") is False and run.set_cover("bet") is False and run.cover is None
    assert m.RunState(normalised=True, draw=3).cover_quote() is None
    done = m.RunState(run_number=2)
    for _ in range(7):
        done.resolve_next_event()
    assert done.cover_quote() is None and done.set_cover("bet") is False


def test_emergency_action_and_cover_can_be_held_together(game_env):
    m = game_env.module
    game_env.skill_tree.unlocked.add("reinforced_infrastructure")
    run = m.RunState(run_number=2)
    run.arm_emergency("deploy_crews")
    assert run.set_cover("insurance") is True
    run.resolve_next_event()
    assert run.event_log[0]["emergency"] == "deploy_crews" and run.event_log[0]["cover"]["kind"] == "insurance"


def test_the_buttons_show_price_and_effect_and_toggle(game_env):
    m = game_env.module
    m.run = m.RunState(run_number=2)
    m.render()
    quote = m.run.cover_quote()
    insure, bet = game_env.elements["cover-insurance-button"], game_env.elements["cover-bet-button"]
    assert f"pay {quote['premium']}, get back 60% of the damage" in insure.innerText
    assert f"stake 20, get 30 back if the damage is {quote['limit']:.0f} or less" in bet.innerText
    _press(game_env, "insurance")
    assert m.run.cover["kind"] == "insurance" and insure.getAttribute("aria-pressed") == "true"
    assert bet.disabled is True and insure.innerText.startswith("\U0001F6E1️ Insured (paid")
    assert game_env.elements["event-actions-status"].innerText == "Armed for the next event: insurance."
    _press(game_env, "insurance")
    assert m.run.cover is None and bet.disabled is False
    _press(game_env, "bet")
    assert m.run.cover["kind"] == "bet" and "Bet placed: stake 20" in bet.innerText
    game_env.resolve_event()
    assert "bet" in m.cover_text(m.run.event_log[-1]["cover"])
    assert insure.disabled is False and bet.getAttribute("aria-pressed") == "false"


def test_a_buy_with_too_few_resources_is_refused_and_the_button_is_disabled(game_env):
    m = game_env.module
    m.run = m.RunState(run_number=2)
    m.run.resources = 10
    m.render()
    assert game_env.elements["cover-insurance-button"].disabled is True and game_env.elements["cover-bet-button"].disabled is True
    _press(game_env, "bet")
    assert m.run.cover is None and m.run.resources == 10


def test_cover_text_for_past_runs(game_env):
    m = game_env.module
    assert m.cover_text({"kind": "insurance", "paid": 20, "back": 24.0}) == "insured (paid 20, got back 24)"
    assert m.cover_text({"kind": "bet", "paid": 20, "back": 30}) == "bet won (stake 20, got back 30)"
    assert m.cover_text({"kind": "x"}) == "" and m.cover_text(None) == ""


def test_past_runs_lines_mention_what_happened(game_env):
    m = game_env.module
    m.run = m.RunState(run_number=2)
    m.run.set_cover("insurance")
    m.runstate.highest_awarded_run = 1
    for _ in range(7):
        game_env.resolve_event()
    holder = m.document.createElement("div")
    m._render_event_breakdown_lines(holder, m.run_log_history[-1]["event_log"])
    assert holder.children[0].innerText.count("insured (paid ") == 1


def test_cover_round_trips_through_a_save_and_bad_values_are_dropped(game_env):
    m = game_env.module
    m.run = m.RunState(run_number=2)
    m.run.set_cover("bet")
    saved = m.get_state()
    assert saved["cover"] == {"kind": "bet", "paid": 20, "limit": m.run.cover["limit"]}
    resources = m.run.resources
    m.run = m.RunState()
    m.load_state(saved)
    assert m.run.cover == saved["cover"] and m.run.resources == resources
    assert m.run.clear_cover() is True and m.run.resources == resources + 20
    for bad in ({"kind": "free", "paid": 1, "limit": 1}, {"kind": "bet", "paid": -5, "limit": 1}, {"kind": "bet", "paid": "20"},
                {"kind": "bet", "paid": float("nan")}, "bet", 7, {"kind": "insurance", "paid": True}):
        m.load_state({**saved, "cover": bad})
        assert m.run.cover is None, bad
    m.load_state({k: v for k, v in saved.items() if k != "cover"})
    assert m.run.cover is None


@pytest.mark.parametrize("kind", ["insurance", "bet"])
def test_the_cover_buttons_are_built_and_wired(game_env, kind):
    button = game_env.elements[f"cover-{kind}-button"]
    assert button.getAttribute("data-kind") == "cover" and button._listeners["click"]
