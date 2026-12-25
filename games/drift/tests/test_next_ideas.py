"""The R4-DR and R4-PD items from planning/TODO-NEXT.md."""

# ---- DR-6: arrival shapes ----


def test_the_arrival_shapes_change_only_the_arrivals(game_env):
    m, region = game_env.module, game_env.region
    base = region.arrivals_this_round()
    assert region.civics["shape"] == "steady"
    assert m.handle_action("shape:surge")
    assert region.arrivals_this_round() == base * 2.5 and region.funds == 300.0
    assert m.handle_action("shape:trickle")
    assert region.arrivals_this_round() == base * 0.6
    assert m.handle_action("shape:waves")
    assert region.arrivals_this_round() == base * 0.7
    assert m.handle_action("shape:nonsense") == ""


def test_the_shape_is_chosen_only_before_round_one_and_survives_a_save(game_env):
    m, region = game_env.module, game_env.region
    m.handle_action("shape:surge")
    m.render()
    assert "Sudden surge" in m.document.getElementById("shape-picker").innerHTML
    game_env.advance_round()
    assert m.handle_action("shape:steady") == ""
    assert "Arrival shape: Sudden surge" in m.document.getElementById("shape-picker").innerHTML
    saved = m.get_state()
    assert saved["civics"] == {"shape": "surge"}
    assert m.load_state(saved) and region.civics["shape"] == "surge"
    old = dict(saved)
    del old["civics"]
    assert m.load_state(old) and region.civics["shape"] == "steady"
    assert m.load_state(dict(saved, civics={"shape": ["x"]})) and region.civics["shape"] == "steady"


def test_a_shaped_region_keeps_no_personal_best_and_the_projections_follow_it(game_env):
    m, region = game_env.module, game_env.region
    m.personal_best["wellbeing_score"] = 0.0
    m.handle_action("shape:surge")
    m.render()
    assert m.personal_best["wellbeing_score"] == 0.0
    assert m.forecast_arrivals(region)[0] == region.arrivals_this_round()
    for _ in range(3):
        game_env.advance_round()
    control = m._simulate_control_region(region.round_number, False, arrival_shape="surge")
    assert abs(control.total_arrivals - region.total_arrivals) < 1e-6
    assert m.replay_region(region)[0].total_arrivals == region.total_arrivals


# ---- DR-2: voices ----


def test_four_voices_appear_after_a_round_and_react_to_what_was_funded(game_env):
    m, region = game_env.module, game_env.region
    m.render()
    assert m.voices() == [] and m.document.getElementById("voices-box").hidden
    game_env.invest("services")
    game_env.advance_round()
    lines = dict(m.voices())
    assert list(lines) == ["Newcomers", "Long-time residents", "Local business owners", "City staff"]
    assert "classes" in lines["Newcomers"]
    body = m.document.getElementById("voices-body").innerHTML
    assert all(who in body for who in lines) and not m.document.getElementById("voices-box").hidden


def test_voices_change_with_strain(game_env):
    m, region = game_env.module, game_env.region
    for _ in range(4):
        game_env.advance_round()
    lines = dict(m.voices())
    assert "full" in lines["Long-time residents"] and "places short" in lines["City staff"]
