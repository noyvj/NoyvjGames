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


# ---- DR-9: volunteer hours ----


def test_hours_grow_with_cohesion_and_buy_what_money_cannot(game_env):
    m, region = game_env.module, game_env.region
    assert not m.run_programme(region, "buddy")
    m.handle_action("toggle:volunteers")
    for _ in range(3):
        game_env.invest("services")
    for _ in range(8):
        game_env.advance_round()
    hours = region.civics["hours"]
    assert hours >= 10 and m.hours_per_round(region) > 1
    funds = region.funds
    plain = region.integration_this_round()
    assert m.handle_action("volunteer:cafe") and region.funds == funds
    assert region.civics["hours"] == hours - 10
    assert region.integration_this_round() >= plain
    assert m.handle_action("volunteer:cafe") == ""
    m.render()
    assert "Language café (running)" in m.document.getElementById("decision-card").innerHTML
    assert m.replay_matches(region)
    saved = m.get_state()
    kept = dict(region.civics)
    assert m.load_state(saved) and region.civics == kept


def test_helpers_add_capacity_and_the_buddy_programme_moves_people(game_env):
    m, region = game_env.module, game_env.region
    region.civics.update(volunteers=True, hours=20)
    region.total_arrivals = 30.0
    m.round_start_snapshot = m._take_round_start_snapshot()
    coverage = region.coverage_bonus()
    assert m.run_programme(region, "helpers") and region.coverage_bonus() == coverage + 8
    assert m.run_programme(region, "buddy") and region.integrated_population == 8.0
    assert region.civics["hours"] == 6
    assert m.reset_round() and region.integrated_population == 0.0 and region.civics["hours"] == 20


def test_reset_round_leaves_the_systems_and_the_shape_as_chosen(game_env):
    m, region = game_env.module, game_env.region
    m.handle_action("shape:waves")
    m.handle_action("toggle:volunteers")
    game_env.invest("housing")
    assert m.reset_round()
    assert region.civics["volunteers"] and region.civics["shape"] == "waves"


# ---- DR-8: the opportunity line ----


def test_after_a_purchase_a_line_names_what_the_money_could_have_bought(game_env):
    m, region = game_env.module, game_env.region
    line = m.document.getElementById("opportunity-line")
    m.render()
    assert line.hidden
    game_env.invest("infrastructure")
    assert line.innerText.startswith("The 25 funds just spent on Infrastructure could instead have bought 1 Housing")
    assert "1 Integration Services (+8 capacity)" in line.innerText
    game_env.advance_round()
    assert line.hidden
    game_env.invest("housing")
    assert m.reset_round()
    m.render()
    assert line.hidden
    region.last_spend = ("realloc", 10.0)
    assert "could not have paid" in m.opportunity_text()


# ---- PD-2: three goals ----


def test_three_goals_are_always_on_show_and_a_met_one_is_replaced(game_env):
    m, region = game_env.module, game_env.region
    m.render()
    body = m.document.getElementById("goals-body")
    assert body.innerHTML.count("<li>") == 3 and "Integration Services to 60" in body.innerHTML
    assert "0 of 12 goals met" in body.innerHTML
    region.capacity["services"] = 64.0
    m.render()
    assert region.civics["goals_done"] == ["services60"]
    assert body.innerHTML.count("<li>") == 3 and "Integration Services to 60" not in body.innerHTML
    region.capacity["services"] = 0.0
    saved = m.get_state()
    assert m.load_state(saved) and region.civics["goals_done"] == ["services60"]
    old = dict(saved)
    del old["civics"]
    assert m.load_state(old) and region.civics["goals_done"] == []


def test_every_goal_can_be_listed_as_met(game_env):
    m, region = game_env.module, game_env.region
    region.civics["goals_done"] = [goal[0] for goal in m.GOALS]
    assert "Every goal is met" in m.goals_html()


# ---- PD-3: Night watch ----


def test_night_watch_lights_windows_as_capacity_grows_and_runs_the_autopilot(game_env):
    m, region = game_env.module, game_env.region
    overlay = m.document.getElementById("night-watch")
    body = m.document.getElementById("night-watch-body")
    assert overlay.hidden
    game_env.invest("housing")
    m.on_toggle_night()
    assert not overlay.hidden
    assert body.innerHTML.count("night-window--lit") == 2 and "night-window--new" not in body.innerHTML
    rounds = region.round_number
    m.on_autopilot_run()
    assert region.round_number > rounds
    assert "night-window--new" in body.innerHTML
    assert body.innerHTML.count("night-window--lit") == m.windows_lit()
    m.on_toggle_night()
    assert overlay.hidden and "night_open" not in m.get_state()


def test_keys_stay_inside_the_night_watch_screen(game_env):
    m = game_env.module

    class Key:
        def __init__(self, key):
            self.key, self.stopped = key, False

        def stopPropagation(self):
            self.stopped = True

        def preventDefault(self):
            pass

    m.on_toggle_night()
    one, tab, escape = Key("1"), Key("Tab"), Key("Escape")
    m.on_night_key(one)
    m.on_night_key(tab)
    assert one.stopped and not tab.stopped
    m.on_night_key(escape)
    assert m.document.getElementById("night-watch").hidden


# ---- PD-6: the sister region ----


def test_a_finished_run_code_reads_back_and_bad_codes_do_not(game_env):
    m, region = game_env.module, game_env.region
    code = m.sister_code(72.4, 340, 55)
    assert m.read_sister_code(code.lower()) == {"code": code, "wellbeing": 72, "integrated": 340, "rounds": 55}
    assert m.read_sister_code(code[:-1] + ("2" if code[-1] != "2" else "3")) is None
    assert m.read_sister_code(m.sister_code(72, 340, 10)) is None
    assert m.read_sister_code("hello") is None
    assert m.own_sister_code(region) == ""
    region.round_number = 51
    assert m.read_sister_code(m.own_sister_code(region))["rounds"] == 50


def test_linking_a_sister_adds_income_shows_her_region_and_tags_the_run(game_env):
    m, region = game_env.module, game_env.region
    box = m.document.getElementById("sister-code-input")
    box.value = "nonsense"
    m.on_sister_link()
    assert region.civics["sister"] is None and "not a finished-run code" in m.document.getElementById("sister-status").innerText
    box.value = m.sister_code(72, 340, 55)
    m.on_sister_link()
    assert m.runstate.assisted_run and box.value == ""
    assert "wellbeing 72, 340 people" in m.document.getElementById("sister-map").innerHTML
    game_env.invest("housing")
    game_env.advance_round()
    assert region.ledger[-1]["income"] == round(50 * (1 - region.strain_log[-1]) + 3, 2)
    assert m.replay_matches(region)
    saved = m.get_state()
    assert m.load_state(saved) and region.civics["sister"]["since"] == 1
    assert m.load_state(dict(saved, civics={"sister": {"code": "SR-BAD", "since": 1}})) and region.civics["sister"] is None
    m.on_sister_unlink()
    assert m.document.getElementById("sister-map").hidden
