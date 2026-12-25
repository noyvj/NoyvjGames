"""QA-1 (view modules and page scripts): wording that must follow the unit, the run mode and the real numbers."""


def test_the_spoken_round_summary_uses_the_chosen_unit(game_env):
    m = game_env.module
    m.region.temperature = 5.0
    assert "Region A +5.0 degrees, stable." in m.round_announcement()
    m.set_temp_unit("f")
    assert "Region A +9.0 degrees Fahrenheit" in m.round_announcement()
    m.set_temp_unit("k")
    assert "Region A +5.0 kelvin" in m.round_announcement()


def test_the_compare_overlay_uses_the_chosen_unit(game_env):
    m = game_env.module
    m.set_temp_unit("f")
    svg = m.compare_chart_svg([1.0, 2.0], [1.0, 4.0])
    assert "+18\u00b0F melt threshold" in svg
    assert "They first differ by 1.8\u00b0F or more in round 2." in m.compare_readout([1.0, 2.0], [1.0, 4.0])
    assert "They never differ by as much as 1.8\u00b0F." in m.compare_readout([1.0], [1.5])


def test_a_blind_challenge_does_not_claim_to_be_hard_mode(game_env):
    m = game_env.module
    m.start_challenge("blind_five")
    m.render()
    assert m.hard_mode is False
    title = game_env.elements["advance-round-button"].title
    assert title.startswith("This challenge starts blind") and "Hard mode" not in title
    readout = game_env.elements["planner-readout"].innerText
    assert readout.startswith("This challenge starts blind") and "planner is switched off" in readout


def _rows(m):
    b = m.rate_breakdown(m.region)
    return b, m.rate_breakdown_rows(b)


def _rows_add_up(rows):
    background, raw = rows[0][1], rows[1][1]
    total = background + raw
    for _label, value, sign in rows[2:-1]:
        total += value if sign == "+" else -value
    return abs(total - rows[-1][1]) < 1e-9


def test_the_rate_rows_add_up_with_the_gambler_loadout(game_env):
    m = game_env.module
    m.region.temperature = m.MELT_THRESHOLD + 5
    m.region.capacity["preserve"] = 1
    m.region.loadout_dampening = -0.06
    _b, rows = _rows(m)
    assert any(label.startswith("Loadout's protection gap") and sign == "+" for label, _v, sign in rows)
    assert _rows_add_up(rows)


def test_a_loadout_head_start_is_not_called_a_policy_stance(game_env):
    m = game_env.module
    m.region.temperature = m.MELT_THRESHOLD + 5
    m.region.loadout_dampening = 0.04
    labels = [row[0] for row in _rows(m)[1]]
    assert "Policy stance takes off" not in labels
    assert "Stance, loadout and station upgrades take off" in labels


def test_the_sensor_bonus_is_not_called_an_emergency_rescue(game_env):
    m = game_env.module
    m.region.temperature = m.MELT_THRESHOLD + 5
    m.region.stabilise_rounds_left = 2
    labels = [row[0] for row in _rows(m)[1]]
    assert "Sensor bonus takes off" in labels and "Emergency rescue takes off" not in labels
    m.region.rescue_rounds_left = 2
    assert "Emergency rescue and sensor bonus take off" in [row[0] for row in _rows(m)[1]]


def test_progress_never_reads_as_met_while_the_achievement_is_locked(game_env):
    m = game_env.module
    m.region.funds = 499.6
    m.region.counterfactual_temperature = m.region.temperature + 4.6
    assert m.ACHIEVEMENT_PROGRESS["well_funded"]() == (499, 500)
    assert m.ACHIEVEMENT_PROGRESS["degree_saved_5"]() == (4, 5)
    earned = m.achievement_ids_earned()
    assert "well_funded" not in earned and "degree_saved_5" not in earned
    m.region.capacity["preserve"] = 3  # 24%
    assert m.ACHIEVEMENT_PROGRESS["quarter_dampening"]() == (24, 25)
    m.region.capacity["monitor"] = 1  # 28%, which floats store as 28.000000000000004
    assert m.ACHIEVEMENT_PROGRESS["half_dampening"]() == (28, 50)
