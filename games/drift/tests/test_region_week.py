"""GI-12: the Region of the Week."""

from datetime import date, timedelta

from fakes import FakeStorage


def _weeks(m, count):
    return [m.WEEK_PREFIX + m.week_key(date(2026, 1, 5) + timedelta(weeks=i)) for i in range(count)]


def _plan_round(game_env):
    region = game_env.region
    if region.brace_target() is not None:
        region.brace()
    for _ in range(30):
        total = region.total_capacity()
        kind = "services" if total == 0 or region.capacity["services"] / total < 0.5 else "housing"
        if region.funds < 60 or not region.invest(kind):
            break
    game_env.advance_round()


def test_a_week_is_the_same_every_time_and_weeks_differ(game_env):
    m = game_env.module
    week = "week:2026-W52"
    first = dict(m.week_profile(week))
    m._week_profiles.clear()
    assert m.week_profile(week) == first
    assert len({str(m.week_profile(w)["events"]) + str(m.week_profile(w)["funds"]) for w in _weeks(m, 12)}) > 6
    assert m.is_week_id(week) and not m.is_week_id("week:2026-W60") and not m.is_week_id("coastal_port")


def test_joining_sets_the_start_and_leaving_restores_it(game_env):
    m = game_env.module
    region = game_env.region
    assert m.toggle_region_week()[0]
    profile = m.start_profile(region.atlas_region)
    assert region.funds == profile["funds"] and region.base_income == profile["income"]
    assert region.calendar_event(4)["kind"] == profile["events"][4]
    assert region.calendar_event(28)["kind"] == "boss" and region.calendar_event(5) is None
    assert region.total_invested() == 0
    assert m.toggle_region_week()[0]
    assert region.atlas_region is None and region.funds == 300 and region.calendar_enabled is False


def test_it_cannot_be_joined_after_round_one(game_env):
    m = game_env.module
    game_env.advance_round()
    ok, message = m.toggle_region_week()
    assert not ok and "before round 1" in message


def test_the_schedule_cannot_be_switched_off(game_env):
    m = game_env.module
    m.toggle_region_week()
    m.on_toggle_calendar()
    assert game_env.region.calendar_event(4) is not None


def test_every_week_for_two_years_reaches_thriving(game_env):
    m = game_env.module
    worst = 0
    for week in _weeks(m, 104):
        game_env.region.__init__()
        game_env.region.apply_atlas(week)
        for _ in range(m.WEEK_ROUNDS):
            _plan_round(game_env)
        assert game_env.region.thriving_round is not None, week
        worst = max(worst, game_env.region.thriving_round)
    assert worst <= m.WEEK_ROUNDS


def test_the_best_of_the_week_is_kept_and_only_improves(game_env, monkeypatch):
    m = game_env.module
    storage = FakeStorage()
    import js
    monkeypatch.setattr(js, "localStorage", storage, raising=False)
    m.week_bests.clear()
    m.toggle_region_week()
    for _ in range(m.WEEK_ROUNDS):
        _plan_round(game_env)
    key = game_env.region.atlas_region[len(m.WEEK_PREFIX):]
    score = m.week_bests[key]["score"]
    assert abs(score - m.week_score()) < 0.01 and m.load_week_bests()[key]["score"] == score
    m.week_bests[key]["score"] = 99.9
    assert "stays 99.9" in m.record_week_best(m.WEEK_ROUNDS)
    m.week_bests.clear()
    m.assisted_run = True
    assert "assisted" in m.record_week_best(m.WEEK_ROUNDS) and m.week_bests == {}


def test_the_save_keeps_the_week(game_env):
    m = game_env.module
    m.toggle_region_week()
    week = game_env.region.atlas_region
    state = m.get_state()
    game_env.region.__init__()
    assert m.load_state(state)
    assert game_env.region.atlas_region == week and game_env.region.base_income == m.start_profile(week)["income"]
    assert m.load_state({**state, "atlas_region": "week:nonsense"}) and game_env.region.atlas_region is None


def test_the_button_and_the_status_text(game_env):
    game_env.elements["region-week-button"].dispatch("click", None)
    assert game_env.elements["region-week-button"].innerText == "Leave Region of the Week"
    assert "average wellbeing over rounds 1 to 30" in game_env.elements["atlas-status"].innerText
    game_env.advance_round()
    assert game_env.elements["region-week-button"].hidden is True
