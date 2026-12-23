"""GG-16: optional research-grant notes (take 30 now, or gamble for 60 if no region tips next round)."""

import json

from .test_difficulty import _Event


def _click(env, action, container="station-desk"):
    env.elements[container].dispatch("click", _Event(action))


def _due_round(m, start=2):
    n = start
    while not m.event_roll("grant", n) < m.GRANT_CHANCE:
        n += 1
    return n


def _play_to(env, round_number):
    """Advance until the game is about to play `round_number` (the round whose note the last advance rolls)."""
    while env.region.round_number < round_number:
        env.advance_round()


def test_off_by_default_nothing_in_the_save_and_no_note(game_env):
    m = game_env.module
    assert m.grants["on"] is False
    assert "grants" not in m.get_state()
    for _ in range(25):
        game_env.advance_round()
    assert m.grants["offer"] is None
    assert m.unranked_reasons() == []


def test_the_toggle_works_only_before_round_one_and_marks_the_run_unranked(game_env):
    m = game_env.module
    _click(game_env, "grants-toggle", "run-setup-body")
    assert m.grants["on"] is True
    assert m.unranked_reasons() == ["research grants"]
    game_env.advance_round()
    assert m.set_grants(False) is False
    assert m.grants["on"] is True


def test_notes_follow_a_fixed_schedule_with_no_randomness(game_env):
    m = game_env.module
    rolls_a = [m.event_roll("grant", n) for n in range(1, 60)]
    rolls_b = [m.event_roll("grant", n) for n in range(1, 60)]
    assert rolls_a == rolls_b
    due = [n for n in range(2, 60) if rolls_a[n - 1] < m.GRANT_CHANCE]
    assert 4 <= len(due) <= 25  # occasional, not constant and not never


def test_a_note_appears_in_its_round_and_stays_until_answered(game_env):
    m = game_env.module
    m.set_grants(True)
    target = _due_round(m)
    _play_to(game_env, target)
    assert m.grants["offer"] == target
    desk = game_env.elements["station-desk"]
    assert desk.hidden is False
    for action in ("grant:safe", "grant:gamble", "grant:pass"):
        assert f'data-action="{action}"' in desk.innerHTML
    assert "Odds right now" in desk.innerHTML
    game_env.advance_round()
    assert m.grants["offer"] == target  # not lost and not replaced while it waits


def test_the_safe_pick_pays_now(game_env):
    m = game_env.module
    m.set_grants(True)
    _play_to(game_env, _due_round(m))
    before = game_env.region.funds
    _click(game_env, "grant:safe")
    assert game_env.region.funds == before + m.GRANT_SAFE
    assert m.grants["offer"] is None and m.grants["safe"] == 1


def test_passing_costs_nothing(game_env):
    m = game_env.module
    m.set_grants(True)
    _play_to(game_env, _due_round(m))
    before = game_env.region.funds
    _click(game_env, "grant:pass")
    assert game_env.region.funds == before
    assert m.grants["offer"] is None and m.grants["safe"] == 0


def test_the_gamble_pays_when_no_region_goes_critical(game_env):
    m = game_env.module
    m.set_grants(True)
    _play_to(game_env, _due_round(m))
    assert m.projected_to_tip() == []
    assert "it pays out" in m.gamble_odds_text()
    _click(game_env, "grant:gamble")
    assert m.grants["gamble"] is not None
    assert "Grant gamble waiting" in game_env.elements["station-desk"].innerHTML
    before = game_env.region.funds
    income = game_env.region.capacity["output"] * m.output_income_per_unit()
    game_env.advance_round()
    assert game_env.region.funds == before + income + m.GRANT_GAMBLE
    assert m.grants["won"] == 1 and m.grants["gamble"] is None


def test_the_gamble_pays_nothing_when_a_region_goes_critical_and_the_odds_said_so(game_env):
    m = game_env.module
    m.set_grants(True)
    m.grants["offer"] = 5
    game_env.region.temperature = m.MELT_THRESHOLD + 12  # deep in the critical tier
    assert game_env.region.is_critical()
    assert m.projected_to_tip() == ["A"]
    assert "would not pay out" in m.gamble_odds_text()
    assert m.take_grant("gamble")
    before = game_env.region.funds
    game_env.advance_round()
    assert game_env.region.funds == before + game_env.region.capacity["output"] * m.output_income_per_unit()
    assert m.grants["lost"] == 1 and m.grants["won"] == 0
    assert any("did not pay" in e["text"] for e in m.science_log)


def test_no_second_note_while_one_waits_or_a_gamble_is_pending(game_env):
    m = game_env.module
    m.set_grants(True)
    m.grants["offer"] = 3
    assert m.grant_note_due(_due_round(m, 10)) is False
    m.grants["offer"], m.grants["gamble"] = None, 3
    assert m.grant_note_due(_due_round(m, 10)) is False


def test_taking_a_grant_with_no_note_open_does_nothing(game_env):
    m = game_env.module
    m.set_grants(True)
    assert m.take_grant("safe") is False
    assert m.take_grant("bogus") is False


def test_save_round_trip_old_save_and_corrupt_block(game_env):
    m = game_env.module
    m.set_grants(True)
    _play_to(game_env, _due_round(m))
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["grants"]["on"] is True and saved["grants"]["offer"] == m.grants["offer"]
    m.runstate.grants = m.new_grants()
    m.load_state(saved)
    assert m.grants["on"] and m.grants["offer"] == saved["grants"]["offer"]
    del saved["grants"]
    m.load_state(saved)
    assert m.grants["on"] is False
    saved["grants"] = {"on": True, "offer": "soon", "safe": -4}
    m.load_state(saved)
    assert m.grants["on"] is False and "research grants" in m.load_problems


def test_undo_restores_the_grant_state(game_env):
    m = game_env.module
    m.set_grants(True)
    _play_to(game_env, _due_round(m) - 1)
    game_env.region.funds += 500
    game_env.advance_round()
    assert m.grants["offer"] is not None
    assert m.undo_last_round()
    assert m.grants["offer"] is None


def test_the_round_announcement_mentions_a_new_note(game_env):
    m = game_env.module
    m.set_grants(True)
    _play_to(game_env, _due_round(m) - 1)
    game_env.advance_round()
    assert "research grant note" in game_env.elements["sr-announcer"].innerText
