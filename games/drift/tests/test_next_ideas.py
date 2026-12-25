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


# ---- DR-3: community partners ----


def test_each_partner_helps_and_has_its_price(game_env):
    m, region = game_env.module, game_env.region
    game_env.invest("services")
    base_coverage, base_funds = region.coverage_bonus(), region.funds
    assert m.handle_action("partner:sign:faith")
    assert region.funds == base_funds - 50 and region.coverage_bonus() == base_coverage + 6
    assert m.handle_action("partner:sign:faith") == ""
    assert m.handle_action("partner:sign:workers")
    assert region.coverage_bonus() == base_coverage + 1
    assert m.runstate.assisted_run
    assert m.handle_action("partner:end:faith") and region.civics["partners"] == ["workers"]
    assert m.handle_action("partner:sign:nobody") == ""


def test_the_school_board_raises_throughput_and_costs_funds_each_round(game_env):
    m, region = game_env.module, game_env.region
    for _ in range(3):
        game_env.invest("services")
    game_env.advance_round()
    plain = region.integration_this_round()
    m.handle_action("partner:sign:school")
    assert abs(region.integration_this_round() - min(region.pending_population(), plain * 1.15)) < 1e-6
    before = region.funds
    game_env.advance_round()
    assert region.ledger[-1]["income"] == round(region.funds - before, 2)
    assert region.ledger[-1]["income"] < 50 + region.integration_contribution()


def test_reset_round_undoes_a_signing_and_a_save_keeps_it(game_env):
    m, region = game_env.module, game_env.region
    m.handle_action("partner:sign:faith")
    assert m.reset_round() and region.civics["partners"] == [] and region.funds == 300.0
    m.handle_action("partner:sign:faith")
    game_env.advance_round()
    assert m.replay_matches(region)
    saved = m.get_state()
    assert m.load_state(saved) and region.civics["partners"] == ["faith"]
    assert m.load_state(dict(saved, civics={"partners": "faith"})) and region.civics["partners"] == []


# ---- DR-4: who is left behind ----


def test_the_end_screen_splits_wellbeing_by_group_and_names_the_worst(game_env):
    m, region = game_env.module, game_env.region
    assert m.groups_html() == ""
    for _ in range(3):
        game_env.advance_round()
    rows = m.group_scores()
    assert [r[0] for r in rows] == ["Newcomers", "Long-time residents", "Local business owners", "City staff"]
    assert min(rows, key=lambda r: r[1])[0] == "City staff"
    html = m.document.getElementById("coda-groups").innerHTML
    assert "Left furthest behind: City staff" in html
    assert m.document.getElementById("report-groups").innerHTML == html


def test_equal_groups_are_not_ranked(game_env):
    m = game_env.module
    assert "about the same" in m.worst_group_line([("A", 50, ""), ("B", 50.2, "")])
    assert "A and B" in m.worst_group_line([("A", 40, ""), ("B", 40, ""), ("C", 90, "")])


# ---- DR-7: festivals ----


def test_a_festival_is_offered_every_sixth_round_when_on(game_env):
    m, region = game_env.module, game_env.region
    card = m.document.getElementById("decision-card")
    assert m.handle_action("toggle:festivals") and m.runstate.assisted_run
    for _ in range(4):
        game_env.advance_round()
    assert not m.festival_due(region)
    game_env.advance_round()
    assert region.round_number == 6 and m.festival_due(region)
    m.render()
    assert "festival:craft" in card.innerHTML
    funds = region.funds
    assert m.handle_action("festival:craft") and region.funds == funds - 10 + 25
    assert m.handle_action("festival:food") == ""
    saved = m.get_state()
    assert m.load_state(saved) and region.civics["festival"] == {"round": 6, "choice": "craft"}


def test_each_theme_helps_something_different(game_env):
    m, region = game_env.module, game_env.region
    region.civics["festivals"] = True
    region.round_number, region.total_arrivals = 6, 40.0
    coverage = region.coverage_bonus()
    assert m.hold_festival(region, "sport") and region.coverage_bonus() == coverage + 8
    region.round_number = 12
    assert m.hold_festival(region, "food") and region.integrated_population == 6.0
    assert region.coverage_bonus() == coverage
    assert not m.hold_festival(region, "parade")
