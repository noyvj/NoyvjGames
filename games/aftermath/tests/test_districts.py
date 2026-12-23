"""GE-8: the opt-in settlement districts mode (a 3x3 grid; every unit is placed; events hit three named districts)."""

import json


class Key:
    """A keyboard event for the fake DOM."""

    def __init__(self, key):
        self.key = key
        self.prevented = False

    def preventDefault(self):
        self.prevented = True


def _tick(game_env, on):
    game_env.elements["districts-toggle"].checked = on
    game_env.elements["districts-toggle"].dispatch("change", None)


def _pick(game_env, key):
    game_env.elements[f"district-{key}-button"].dispatch("click", None)


def _finish(run):
    while not run.is_complete():
        run.resolve_next_event()


def _run(m):
    run = m.RunState()
    assert run.set_districts(True) is True
    return run


def test_the_grid_has_nine_districts_and_every_event_hits_three_of_them(game_env):
    m = game_env.module
    assert len(m.DISTRICT_ORDER) == 9 and m.GRID_SIZE == 3
    assert set(m.AUTO_ORDER) == set(m.DISTRICT_ORDER) and len(set(m.AUTO_ORDER)) == 9
    assert set(m.DISTRICT_HITS) == set(m.EVENT_LABEL)  # every event type has its districts
    for event, keys in m.DISTRICT_HITS.items():
        assert len(set(keys)) == 3 and set(keys) <= set(m.DISTRICTS), event
    assert {"harbor", "market"} <= set(m.DISTRICT_HITS["flood"])  # floods hit the harbor and the market
    assert set().union(*map(set, m.DISTRICT_HITS.values())) == set(m.DISTRICT_ORDER)  # no district is never hit
    assert m.hit_text("flood") == "hits Harbor, Market, Riverside"


def test_classic_runs_are_untouched_with_the_mode_off(game_env):
    m = game_env.module
    run = m.RunState()
    assert run.layout is None and run.off_records is False
    run.invest_resilience()
    run.invest_growth()
    assert abs(run.mitigation_for("flood") - 0.05) < 1e-12 and run.mitigation_fraction() == 0.05
    assert run.growth_income() == 8 and run.growth_income("flood") == 8 and run.resilience_units_to_cap() == 16
    _finish(run)
    assert "districts" not in m.get_state() and "hit" not in run.event_log[0]


def test_turning_it_on_lays_the_starting_units_out_in_a_fixed_order_and_only_before_the_first_action(game_env):
    m = game_env.module
    game_env.skill_tree.unlocked.update({"reinforced_infrastructure", "adaptive_growth"})  # +2 resilience, +1 growth to start
    run = _run(m)
    assert run.layout["res"]["old_town"] == 1 and run.layout["res"]["market"] == 1 and sum(run.layout["res"].values()) == 2
    assert run.layout["grow"]["old_town"] == 1 and sum(run.layout["grow"].values()) == 1
    assert run.district_pool("res") == 0 and run.district_pool("grow") == 0
    assert run.set_twist("steady_hands") is True  # +1 growth: the layout follows the twist
    assert sum(run.layout["grow"].values()) == 2 == run.growth_capacity
    assert run.set_districts(False) is True and run.layout is None
    run.set_districts(True)
    run.invest_growth()
    assert run.set_districts(False) is False and run.layout is not None  # once something is bought it is locked
    assert m.RunState(normalised=True, draw=2).set_districts(True) is False
    assert m.RunState(gauntlet="three_floods").set_districts(True) is False


def test_resilience_shields_only_the_districts_it_stands_in_and_only_against_events_that_hit_them(game_env):
    m = game_env.module
    run = _run(m)
    run.district_cursor = "harbor"
    run.invest_steps("resilience", 2)
    assert run.layout["res"]["harbor"] == 2 and run.resilience_capacity == 2
    # a flood hits harbor, market, riverside: harbor holds 0.6, the others 0, so the event averages 0.2
    assert abs(run.mitigation_for("flood") - 0.2) < 1e-9
    assert run.mitigation_for("heatwave") == 0.0  # a heatwave hits market, old town and farmland
    assert abs(run.mitigation_fraction() - 0.6 / 9) < 1e-9  # the Mitigation bar: the average over all nine
    assert abs(m.expected_next_event_damage(run)[0] - 40.0 * 0.8) < 1e-9  # run 1: severity 1.0, the preview agrees
    run.resolve_next_event()
    assert abs(run.event_log[0]["damage"] - 32.0) < 1e-9 and run.event_log[0]["hit"] == ["harbor", "market", "riverside"]
    assert run.last_breakdown["sources"][0]["label"] == "Resilience investment" and abs(run.last_breakdown["sources"][0]["fraction"] - 0.2) < 1e-9


def test_a_district_stops_improving_at_the_usual_cap(game_env):
    m = game_env.module
    run = _run(m)
    run.resources = 500.0
    for key in ("harbor", "market", "riverside"):
        run.district_cursor = key
        assert run.resilience_units_to_cap() == 3  # 0.30 a unit: three units reach 85%, the fourth adds nothing
        assert run.invest_steps("resilience", "max") == 3
        assert run.resilience_units_to_cap() == 0
    assert abs(run.mitigation_for("flood") - 0.85) < 1e-9


def test_growth_in_a_district_that_is_hit_pays_half_that_event(game_env):
    m = game_env.module
    run = _run(m)
    run.district_cursor = "hill"  # hit only by storms
    run.invest_steps("growth", 2)
    run.district_cursor = "harbor"  # hit by floods, storms and supply breaks
    run.invest_steps("growth", 2)
    assert run.growth_income() == 32  # four units at full when no event is named
    assert run.growth_income("flood") == int((2 + 2 * 0.5) * 8) == 24
    assert run.growth_income("storm") == int((2 * 0.5 + 2 * 0.5) * 8) == 16
    assert run.growth_income("civil_unrest") == 32  # unrest hits none of them
    before = run.resources
    run.resolve_next_event()  # a flood
    assert run.resources - before == 24 - run.event_log[0]["damage"]


def test_unplaced_units_do_nothing_until_placed_and_lifting_loses_nothing(game_env):
    m = game_env.module
    run = _run(m)
    run.district_cursor = "harbor"
    run.invest_steps("resilience", 3)
    run.invest_growth()
    assert run.lift_unit("res", "harbor") is True and run.district_pool("res") == 1
    assert run.resilience_capacity == 3 and run.layout["res"]["harbor"] == 2  # still owned, just not working
    assert abs(m.RunState.mitigation_for(run, "flood") - 0.6 / 3) < 1e-9
    assert run.place_unit("res", "harbor") is True and run.district_pool("res") == 0
    assert run.place_unit("res", "harbor") is False  # nothing left unplaced
    assert run.lift_unit("res", "hill") is False  # nothing there to lift
    assert run.lift_unit("grow", "harbor") is True and run.growth_income() == 0
    assert run.place_unit("grow", "hill") is True and run.growth_income() == 8
    assert run.place_unit("res", "nowhere") is False and run.place_unit("units", "harbor") is False


def test_undo_takes_the_units_back_out_of_the_district_they_went_to(game_env):
    m = game_env.module
    run = _run(m)
    run.district_cursor = "market"
    run.invest_steps("resilience", 2)
    run.district_cursor = "depot"
    run.invest_growth()
    start = run.resources
    assert run.undo_last_allocation() is True and run.layout["grow"]["depot"] == 0 and run.growth_capacity == 0
    assert run.undo_last_allocation() is True and run.layout["res"]["market"] == 0 and run.resilience_capacity == 0
    assert run.resources == start + 20 + 50 and m.placed(run.layout, "res") == m.placed(run.layout, "grow") == 0
    # after the player lifted a unit by hand, undo still ends with placed <= owned
    run.district_cursor = "harbor"
    run.invest_steps("resilience", 2)
    run.lift_unit("res", "harbor")
    run.district_cursor = "hill"
    assert run.undo_last_allocation() is True
    assert m.placed(run.layout, "res") == run.resilience_capacity == 0 and all(v >= 0 for v in run.layout["res"].values())


def test_the_layout_is_saved_only_when_on_and_a_bad_one_falls_back_to_a_classic_run(game_env):
    m = game_env.module
    assert "districts" not in m.get_state()
    run = game_env.run
    run.set_districts(True)
    run.district_cursor = "harbor"
    run.invest_steps("resilience", 2)
    run.resolve_next_event()
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["districts"]["res"][0] == 2 and len(saved["districts"]["res"]) == len(saved["districts"]["grow"]) == 9
    game_env.start_new_run()
    assert game_env.run.layout is None
    m.load_state(saved)
    assert game_env.run.layout["res"]["harbor"] == 2 and abs(game_env.run.mitigation_for("flood") - 0.2) < 1e-9
    for bad in (None, "yes", {"res": [0] * 9}, {"res": [0] * 8, "grow": [0] * 9}, {"res": [-1] + [0] * 8, "grow": [0] * 9},
                {"res": [True] + [0] * 8, "grow": [0] * 9}, {"res": [9] + [0] * 8, "grow": [0] * 9}, {"res": [0.5] + [0] * 8, "grow": [0] * 9}):
        m.load_state(dict(saved, districts=bad))
        assert game_env.run.layout is None, bad  # only a layout that fits the units owned is believed
    saved.pop("districts")
    m.load_state(saved)
    assert game_env.run.layout is None  # an old save loads as a classic run


def test_a_districts_run_is_kept_off_records_ghosts_codes_and_monuments_but_still_pays_knowledge(game_env):
    m = game_env.module
    for _ in range(5):
        game_env.start_new_run()
        _finish(game_env.run)
    knowledge = game_env.skill_tree.knowledge_points
    monuments = len(m.monuments())
    _tick(game_env, True)
    game_env.start_new_run()
    run = game_env.run
    assert run.layout is not None and run.off_records is True
    run.resources = 5000.0
    run.district_cursor = "harbor"
    run.invest_steps("growth", 6)
    _finish(run)
    assert m.run_log_history[-1]["districts"] is True
    assert game_env.skill_tree.knowledge_points > knowledge  # a finished run still adds to the tree
    assert len(m.run_log_history) - 1 not in m.new_record_run_indexes()
    assert m.run_code_fields(run) is None and m.ghost_run_eligible(run) is False
    assert len(m.monuments()) == monuments
    assert m.run_mode_label(m.run_log_history[-1]) == "Classic mix, Districts"


def test_the_panel_is_built_hidden_in_a_classic_run_and_shows_the_grid_when_the_mode_is_on(game_env):
    m = game_env.module
    panel = game_env.elements["districts-panel"]
    assert panel.hidden is True
    before = len(game_env.elements["status"].children)
    m.build_districts_panel()
    assert len(game_env.elements["status"].children) == before  # once only
    _tick(game_env, True)
    assert panel.hidden is False and game_env.run.layout is not None
    assert "Settlement districts" in game_env.elements["run-options-status"].innerText
    assert game_env.elements["districts-blurb"].innerText.startswith("On:")
    for key in m.DISTRICT_ORDER:
        button = game_env.elements[f"district-{key}-button"]
        assert button.getAttribute("type") == "button" and button._listeners["click"]
        assert button.getAttribute("aria-label").startswith(m.DISTRICTS[key]["label"])
    flood = game_env.elements["district-harbor-button"]
    assert "(hit next)" in flood.innerText and "hit by the next event" in flood.getAttribute("aria-label")
    assert "(hit next)" not in game_env.elements["district-hill-button"].innerText
    assert "hits Harbor, Market, Riverside" in game_env.elements["next-event-display"].innerText
    assert "Next: Flood hits Harbor, Market, Riverside." in game_env.elements["districts-intro"].innerText
    _tick(game_env, False)
    assert panel.hidden is True


def test_selecting_a_district_sends_new_units_there_and_the_buttons_place_and_lift(game_env):
    _tick(game_env, True)
    _pick(game_env, "harbor")
    assert game_env.elements["district-harbor-button"].getAttribute("aria-pressed") == "true"
    assert game_env.elements["district-old_town-button"].getAttribute("aria-pressed") == "false"
    assert game_env.elements["districts-selected"].innerText.startswith("Selected: Harbor: resilience 0")
    game_env.invest_resilience()
    game_env.invest_growth()
    assert game_env.run.layout["res"]["harbor"] == 1 and game_env.run.layout["grow"]["harbor"] == 1
    assert "R 1 \u00b7 G 1" in game_env.elements["district-harbor-button"].innerText
    lift = game_env.elements["districts-lift-res-button"]
    assert lift.disabled is False and lift.innerText == "Lift a resilience unit out of Harbor"
    lift.dispatch("click", None)
    assert game_env.run.layout["res"]["harbor"] == 0 and game_env.run.district_pool("res") == 1
    assert "Unplaced: 1 resilience, 0 growth" in game_env.elements["districts-pool"].innerText
    _pick(game_env, "hill")
    place = game_env.elements["districts-place-res-button"]
    assert place.disabled is False and place.innerText == "Place a resilience unit in Hill"
    place.dispatch("click", None)
    assert game_env.run.layout["res"]["hill"] == 1 and game_env.elements["districts-place-res-button"].disabled is True
    assert game_env.elements["districts-lift-grow-button"].disabled is True  # nothing to lift from the hill


def test_arrow_keys_move_the_selection_over_the_grid_and_roving_focus_keeps_one_tab_stop(game_env):
    m = game_env.module
    _tick(game_env, True)
    grid = game_env.elements["districts-grid"]
    assert grid._listeners["keydown"] and game_env.run.district_cursor == "old_town"
    for key_name, expected in (("ArrowRight", "farmland"), ("ArrowDown", "clinic"), ("ArrowLeft", "campus"), ("ArrowUp", "old_town"),
                               ("ArrowUp", "market"), ("ArrowUp", "market")):  # the last one is the top edge: it stays put
        event = Key(key_name)
        grid.dispatch("keydown", event)
        assert event.prevented is True
        assert game_env.run.district_cursor == expected, key_name
    game_env.run.district_cursor = "harbor"
    grid.dispatch("keydown", Key("ArrowLeft"))  # harbor is in the first column: an edge stays put
    assert game_env.run.district_cursor == "harbor"
    other = Key("a")
    grid.dispatch("keydown", other)
    assert other.prevented is False and game_env.run.district_cursor == "harbor"
    stops = [k for k in m.DISTRICT_ORDER if game_env.elements[f"district-{k}-button"].getAttribute("tabindex") == "0"]
    assert stops == ["harbor"]


def test_the_cursor_helper_never_leaves_the_grid(game_env):
    m = game_env.module
    assert m.move_cursor("harbor", -1, 0) == "harbor" and m.move_cursor("clinic", 1, 1) == "clinic"
    assert m.move_cursor("harbor", 1, 0) == "riverside" and m.move_cursor("not_a_district", 0, 1) == "farmland"
