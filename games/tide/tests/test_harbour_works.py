"""R4-TI harbour works."""
import copy


def click(env, action, arg=""):
    handled, sentence = env.module.handle_harbour(action, arg)
    env.module.render()
    return handled, sentence


def test_quota_default_changes_nothing_and_heavy_fishing_thins_the_stock(game_env):
    state = game_env.state
    assert state.coast_fishing_factor() == 1.0 and state.harbour == {}
    assert click(game_env, "quota:set", "5")[0]
    state.capacity["output"] = 2
    before = state.funds
    state.advance_season()
    assert state.funds == before + 2 * 6 * 1.5 and state.harbour["stock"] == 88.0
    for _ in range(6):
        state.advance_season()
    assert state.stock_factor() < 1.0
    state.set_quota(1)
    low = state.harbour["stock"]
    state.advance_season()
    assert state.harbour["stock"] == low + 8


def test_quota_is_saved_only_when_changed_and_old_saves_load(game_env):
    m = game_env.module
    assert "harbour" not in m.get_state()
    game_env.state.set_quota(4)
    data = m.get_state()
    assert data["harbour"] == {"quota": 4}
    old = copy.deepcopy(data)
    del old["harbour"]
    m.load_state(old)
    assert game_env.state.harbour == {}
    m.load_state({**data, "harbour": {"quota": 99, "stock": "x"}})
    assert game_env.state.harbour == {"quota": 5}


def test_quota_is_locked_in_a_daily_run(game_env):
    game_env.state.daily = {"date": "2026-01-01"}
    assert game_env.state.set_quota(5) is False


def test_seaweed_farms_cost_take_up_acid_and_save(game_env):
    state = game_env.state
    assert click(game_env, "seaweed:plant")[1].startswith("Planted") and state.funds == 260
    state.capacity["output"] = 5
    state.advance_season()
    assert abs(state.acidity - (5 * 2.0 * state_mix(game_env) - 0.6)) < 1e-9
    assert ("Seaweed upkeep", -2) in state.last_breakdown["funds"]["parts"]
    assert game_env.module.get_state()["harbour"]["seaweed"] == 1
    state.funds = 10000
    assert [state.build_seaweed() for _ in range(6)] == [True] * 5 + [False]


def state_mix(env):
    return env.module.OUTPUT_MIX[env.state.output_mix]["acidity_multiplier"]


def test_hatchery_dies_before_the_adult_fish_and_earns_while_healthy(game_env):
    state = game_env.state
    state.funds = 1000
    assert state.build_hatchery()
    state.advance_season()
    assert ("Hatchery", 12.0) in state.last_breakdown["funds"]["parts"]
    state.acidity = 14.0
    assert state.hatchery_health() == 0.5 and state.fish_yield_multiplier() == 1.0
    state.acidity = 25.0
    assert state.hatchery_health() == 0.0


def test_king_tides_are_published_ahead_and_strengthen_an_overlapping_storm(game_env):
    state = game_env.state
    assert state.next_king_seasons() == [2, 6, 10]
    state.set_storm_mode(True)
    state.season = 10  # storms land on multiples of 5, king tides on 2, 6, 10
    plain = state.storm_surge_strength()
    state.set_king_tides(True)
    assert state.storm_surge_strength() == plain * 1.5
    state.season = 5
    assert state.storm_surge_strength() == plain


def test_zoning_cuts_damage_and_slows_growth_without_moving_anyone(game_env):
    state = game_env.state
    state.set_zoning(True)
    state.advance_season()
    assert abs(state.damage_log[-1] - state.sea_rise_per_season() * 0.9) < 1e-9
    assert state.population == 103  # half of the usual 6
    state.population = 200
    state._update_population()
    assert state.displaced_total >= 0 and state.growth_room()[0] == state.housing_capacity() - 22


def test_sand_brings_a_lost_row_back_only_for_a_few_seasons(game_env):
    state = game_env.state
    state.sea_level = 16.0  # row 6 (index 5) is under on the open coast
    lost = state.sandable_rows()
    assert lost and state.row_lost(lost[-1])
    dry = state.rows_dry_count()
    assert state.nourish(lost[-1]) and state.funds == 230
    assert state.rows_dry_count() == dry + 1 and not state.row_lost(lost[-1])
    game_env.module.render()
    assert "restored with sand" in state.coastline_description()
    for _ in range(3):
        state.advance_season()
    assert state.row_lost(lost[-1]) and "sand" not in state.harbour


def test_rain_floods_need_drains_and_pumps_not_walls(game_env):
    state = game_env.state
    state.set_rain_seasons(True)
    state.season = 3
    state.capacity["adaptation"] = 10
    state.advance_season()
    assert ("Rain flooding", -40) in state.last_breakdown["funds"]["parts"]
    state.funds = 1000
    for kind in ("drains", "drains", "pumps", "pumps"):
        assert state.build_drainage(kind)
    assert state.rain_damage() == 0 and state.build_drainage("pumps") is False


def test_tidal_income_follows_the_tide_cycle(game_env):
    state = game_env.state
    assert len({state.turbine_income(s) for s in range(1, 12)}) > 2
    assert state.build_turbine() and state.funds == 220
    expected = state.turbine_income()
    state.advance_season()
    assert ("Tidal power", expected) in state.last_breakdown["funds"]["parts"]


def test_the_pathway_note_quotes_the_ipcc_snapshot(game_env):
    game_env.module.render()
    note = game_env.elements["sea-pathway-note"].innerText
    assert "SSP2-4.5" in note and "0.56 m" in note and "dated snapshot" in note
    game_env.state.set_sea_scenario("severe")
    game_env.module.render()
    assert "SSP5-8.5" in game_env.elements["sea-pathway-note"].innerText


def test_money_flow_shows_where_the_season_went(game_env):
    state = game_env.state
    game_env.invest("adaptation")
    state.build_seaweed()
    state.hire("biologist")
    state.advance_season()
    flow = state.harbour["flow"]
    assert flow["Walls and wetlands"] == -30 and flow["Seaweed"] == -40 and flow["Seaweed upkeep"] == -2
    assert flow["Crew, heritage, bracing and deals"] == -60 and "spend" not in state.harbour
    game_env.module.render()
    assert "Walls and wetlands: spent 30" in game_env.elements["hb-money-body"].innerHTML


def test_ph_explainer_shows_tenfold_steps(game_env):
    m = game_env.module
    assert m.ph_line(7.15) == "pH 7.15: 10.00 times the hydrogen ions of the 1950 average (8.15)."
    assert m.handle_harbour_live("ph:slide", "6.15") is True
    assert m.game_ph(0) == 8.05 and round(m.game_ph(10), 2) == 7.95


def test_protecting_a_site_reveals_its_three_line_story(game_env):
    m = game_env.module
    assert all(len(lines) == 3 for lines in m.HERITAGE_STORIES.values())
    assert all(s["id"] in m.HERITAGE_STORIES for c in m.COASTLINES.values() for s in c["heritage"])
    game_env.state.funds = 1000
    assert game_env.state.protect_heritage("lighthouse")
    m.render()
    assert "Verrall sisters" in game_env.elements["hb-stories-body"].innerHTML
    assert m.get_state()["keep"] == {"stories": ["lighthouse"]}


def test_coast_previews_show_every_coast_before_the_first_season(game_env):
    game_env.module.render()
    el = game_env.elements["coast-previews"]
    assert el.innerHTML.count("coast-card") >= 5 and "First row floods about season 3" in el.innerHTML
    game_env.advance_season()
    assert el.hidden is True


def test_retreat_records_three_points_of_view(game_env):
    state = game_env.state
    expected = state.retreat_voices(5)
    assert [v.split(":")[0] for v in expected] == ["Residents", "Farmers", "Council"]
    assert state.managed_retreat() and state.ticker_log[-3:] == expected


def test_town_meeting_opens_every_five_seasons_and_takes_one_choice(game_env):
    state = game_env.state
    assert not state.meeting_open()
    state.season = 6
    assert state.meeting_open() and state.meeting_choose("stewards") and state.funds == 270
    assert not state.meeting_open() and not state.meeting_choose("fishers")
    state.season = 11
    assert state.meeting_open()


def test_lighthouse_night_water_glows_bluer_with_acid(game_env):
    m = game_env.module
    assert m.water_blue(0) == "#0e2444" and m.water_blue(100) == "#1cbeff"
    click(game_env, "night:toggle")
    assert "coastline-grid--night" in game_env.elements["coastline-grid"].className
    assert "night-scene" in game_env.elements["hb-night-body"].innerHTML


def test_specimen_jars_fill_as_the_ocean_changes_not_by_luck(game_env):
    m = game_env.module
    assert len(m._PLAN) == len(m.specimens()["specimens"]) == 24
    m.render()
    assert m.keep_ids("jars") == []
    for _ in range(4):
        game_env.advance_season()
    have = m.keep_ids("jars")
    assert len(have) == 4  # seasons 2 and 4, sea level 10 and 20
    click(game_env, "jars:open", have[0])
    body = game_env.elements["hb-jars-body"].innerHTML
    assert "Read the latest from Wikipedia" in body and "WoRMS" in body


def test_survey_robot_places_one_buoy_a_season_up_to_twelve(game_env):
    state = game_env.state
    assert len(game_env.module.BUOY_SITES) == 12
    assert state.scan_site(8) and not state.scan_site(9)
    game_env.advance_season()
    assert state.scan_site(9) and state.harbour["buoys"] == [8, 9]
    game_env.module.render()
    assert "River mouth" in game_env.elements["hb-robot-body"].innerHTML


def test_three_standing_goals_unlock_upgrades_in_any_order(game_env):
    state = game_env.state
    state.funds = 10000
    for _ in range(5):
        game_env.invest("output")
    assert not state.has_upgrade("fleet") and state.coast_income_factor() == 1.0  # nothing changes by itself
    game_env.module.render()
    click(game_env, "goals:fit", "fleet")
    assert state.has_upgrade("fleet") and state.coast_income_factor() == 1.1
    state.reef = [3, 2] + [0] * 10
    for _ in range(5):
        game_env.invest("adaptation")
    state.check_goals()
    assert state.fit_upgrade("reef") and state.fit_upgrade("seawall") and not state.fit_upgrade("seawall")
    assert state.coast_acidity_uptake() == 0.3 and state.coast_surge_factor() == 0.9


def test_sea_fog_clears_row_by_row_with_buoys(game_env):
    m, state = game_env.module, game_env.state
    click(game_env, "fog:toggle")
    assert m.fogged_rows(state) == [2, 3, 4, 5]
    assert "coastline-fog" in game_env.elements["coastline-tile-5-0"].className
    state.harbour["buoys"] = [0, 1, 2]
    assert m.fogged_rows(state) == [3, 4, 5]
    state.heritage["lighthouse"] = "protected"
    assert m.fogged_rows(state) == []


def test_every_radio_story_path_reaches_an_ending(game_env):
    m = game_env.module
    reached = set()
    for node, (_s, _t, replies) in m.RADIO_NODES.items():
        assert all(n in m.RADIO_NODES for _r, n in replies)

    def walk(node, seen):
        assert node not in seen
        if not m.RADIO_NODES[node][2]:
            reached.add(node)
        for _r, n in m.RADIO_NODES[node][2]:
            walk(n, seen | {node})

    walk("start", set())
    assert reached == set(m.RADIO_ENDINGS) and len(reached) == 3
    for index in (0, 1, 0, 0, 0, 0):
        click(game_env, "radio:reply", str(index))
    assert m.radio_path(game_env.state)[1] == "light"
    assert m.get_state()["harbour"]["radio"][0] == "start"


def test_a_friends_save_becomes_a_checked_sister_settlement(game_env):
    m, state = game_env.module, game_env.state
    assert m.set_friend(state, "{}") == "That code does not hold a Tide harbour." and "friend" not in state.harbour
    assert m.set_friend(state, "not json").startswith("That code")
    import json
    theirs = {"season": 9, "funds": 120, "acidity": 3, "sea_level": 40, "cumulative_damage": 30, "population": 90,
              "capacity": {"output": 1, "reduction": 2, "adaptation": 4}, "settlement_name": "<b>x</b>"}
    assert m.set_friend(state, json.dumps(theirs)).startswith("Your friend")
    m.render()
    html = game_env.elements["hb-friend-body"].innerHTML
    assert "<b>x</b>" not in html and "more sea defence than you" in html


def test_the_warden_story_ends_in_one_choice_per_run(game_env):
    state = game_env.state
    for _ in range(3):
        click(game_env, "warden:read")
    assert click(game_env, "warden:choose", "repair")[1].startswith("The Warden turns") and state.funds == 240
    assert state.coast_surge_factor() == 0.85 and not state.warden_choose("scrap")


def test_each_storm_kind_leaves_the_next_shell_in_order(game_env):
    m, state = game_env.module, game_env.state
    assert len(m.SHELL_IDS) == 30 and len(set(m.SHELL_IDS)) == 30
    state.set_storm_mode(True)
    for _ in range(10):
        state.advance_season()
    assert len(state.storm_log) == 2 and m.keep_ids("shells") == []  # nothing until the live town is drawn
    m.render()
    assert m.keep_ids("shells") == ["Deep-grey ark shell", "Black horse mussel"]  # undefended: both breached


def test_stacking_waves_shows_why_they_combine(game_env):
    m = game_env.module
    m.WAVE_BENCH.update(tries=0, best=None)
    assert m.wave_stack(1.0, 1.0, 0) == 2.0 and m.wave_stack(1.0, 1.0, 180) == 0.0 and m.wave_stack(3, 4, 90) == 5.0
    assert m.wave_bench_text(1.5, 1, 0).endswith("Settings tried: 1. Highest peak found: 2.50 m.")
    assert "Nearly opposite" in m.wave_bench_text(1.5, 1, 180)
    click(game_env, "bench:tide", "2")
    assert "peaks at 3.00 m" in game_env.elements["hb-bench-body"].innerHTML


def test_acid_boards_are_solvable_and_give_one_boost_a_run(game_env):
    m, state = game_env.module, game_env.state
    for level, taps in enumerate(m.ACID_LEVELS):
        board = m.acid_start(level)
        assert any(board)
        for index in taps:
            m.acid_tap(board, index)
        assert not any(board)
    state.acidity = 5.0
    assert click(game_env, "acid:tap", "5")[1].startswith("Balanced!")
    assert state.acidity == 3.0 and not state.take_acid_boost() and "0" in m.keep_ids("acid")


def test_drain_puzzles_are_solvable_and_boost_the_next_storm(game_env):
    m, state = game_env.module, game_env.state
    for puzzle, lines in enumerate(m.DRAIN_PUZZLES):
        cells = [c for t in lines for c in m.drain_cells(t)]
        assert sorted(cells) == list(range(25))
        assert all(m.adjacent(a, b) for t in lines for a, b in zip(m.drain_cells(t), m.drain_cells(t)[1:]))
    state.set_storm_mode(True)
    base = state.storm_surge_strength()
    for index, line in enumerate(m.DRAIN_PUZZLES[0]):
        for cell in m.drain_cells(line):
            click(game_env, "drain:tap", str(cell))
    assert m.drain_solved() and "0" in m.keep_ids("drain")
    assert state.storm_surge_strength() == base * 0.7
    state.season = 5
    state.advance_season()
    assert "drain_boost" not in state.harbour


def test_salvage_beach_sorts_every_find_and_counts(game_env):
    m = game_env.module
    for item, bin_name in m.SALVAGE:
        click(game_env, "salvage:shelve", "Cloth" if bin_name != "Cloth" else "Wood")
        assert not m.has_keep("salvage", item)
        click(game_env, "salvage:shelve", bin_name)
    assert m.salvage_left() == [] and len(m.keep_ids("salvage")) == len(m.SALVAGE)


def test_every_saboteur_case_has_exactly_one_boat_breaking_the_rule(game_env):
    m = game_env.module
    for case in range(m.CASES):
        culprit, rows = m.case_records(case)
        breakers = [b for b, days in enumerate(rows) if any(ice != 2 * crates for crates, ice, _f in days)]
        assert breakers == [culprit]
    click(game_env, "saboteur:name", str(m.case_records(0)[0]))
    assert "0" in m.keep_ids("saboteur")


def test_harbour_watch_plays_the_plan_without_spending(game_env):
    m, state = game_env.module, game_env.state
    m.planner_plan[0]["adaptation"] = 2
    click(game_env, "lapse:toggle")
    html = game_env.elements["hb-lapse-body"].innerHTML
    assert "Planned season 1" in html and "lapse-sun" in html
    assert state.funds == 300 and state.season == 1 and m.runstate.state is state
    m.planner_plan[0]["adaptation"] = 0


def test_chart_look_marks_the_coast_and_draws_a_compass(game_env):
    click(game_env, "chart:toggle")
    assert "coastline-grid--chart" in game_env.elements["coastline-grid"].className
    assert "compass-rose" in game_env.elements["hb-chart-body"].innerHTML


def test_gifts_build_friendship_to_a_perk(game_env):
    m, state = game_env.module, game_env.state
    assert state.give_gift("bram", "Sea glass") == -1 and state.friendship("bram") == 0
    assert state.give_gift("bram", "Jar of honey") is None  # one a season
    for _ in range(3):
        state.season += 1
        assert state.give_gift("bram", "Jar of honey") == 2
    assert state.has_perk("bram") and state.invest_cost("adaptation") == 27
    m.render()
    assert "Perk active" in game_env.elements["hb-residents-body"].innerHTML


def test_every_lens_level_has_exactly_one_answer(game_env):
    import itertools
    m = game_env.module
    for level in range(len(m.LENS_LEVELS)):
        pieces = m.lens_pieces(level)
        answers = [bits for bits in itertools.product("/\\", repeat=len(pieces)) if m.lens_solved(level, dict(zip(pieces, bits)))]
        assert len(answers) == 1, level
        assert not m.lens_solved(level, m.lens_start(level))
    pieces = m.lens_pieces(0)
    answer = next(bits for bits in itertools.product("/\\", repeat=2) if m.lens_solved(0, dict(zip(pieces, bits))))
    for piece, tilt in zip(pieces, answer):
        if m.lens_start(0)[piece] != tilt:
            click(game_env, "lens:turn", str(piece))
    assert "0" in m.keep_ids("lens")


def test_the_tide_routine_counts_rounds_in_order(game_env):
    m, state = game_env.module, game_env.state
    assert not m.do_step(state, 1)
    for season in (1, 2):
        state.season = season
        for i in range(3):
            assert m.do_step(state, i)
    assert state.harbour["routine_rounds"] == 2 and state.harbour["routine_streak"] == 2
    state.season = 5
    assert m.routine_step(state) == 0
    for i in range(3):
        m.do_step(state, i)
    assert state.harbour["routine_streak"] == 1 and "1" in m.keep_ids("rounds")


def test_every_flag_letter_is_distinct_and_messages_decode(game_env):
    m = game_env.module
    assert len({m.flag_of(chr(65 + i)) for i in range(26)}) == 26
    for letter in m.letters_of(0):
        click(game_env, "flags:letter", letter)
    assert "0" in m.keep_ids("flags")
    assert "Message read: TIDE HIGH" in game_env.elements["hb-flags-body"].innerHTML


def test_every_gear_level_is_solvable_from_the_box(game_env):
    import itertools
    m = game_env.module
    for level, (_d, _t, pegs, box, _cw) in enumerate(m.GEAR_LEVELS):
        answers = [c for c in itertools.product(range(4), repeat=len(pegs))
                   if all(c.count(s) <= box[s - 1] for s in (1, 2, 3)) and m.gear_check(level, c)[0]]
        assert answers, level
        assert not m.gear_check(level, (0,) * len(pegs))[0]
    m._gears.update(level=0, placed=[0, 0])
    answer = next(c for c in itertools.product(range(4), repeat=2) if m.gear_check(0, c)[0]
                  and all(c.count(s) <= m.GEAR_LEVELS[0][3][s - 1] for s in (1, 2, 3)))
    m._gears["placed"] = list(answer)
    m._gears["placed"][1] = 0
    for _ in range(4):
        if m.gear_check(0, m._gears["placed"])[0]:
            break
        click(game_env, "gears:peg", "1")
    assert "0" in m.keep_ids("gears")


def test_the_cross_section_follows_the_town_and_hides_layers(game_env):
    m, state = game_env.module, game_env.state
    start = m.water_line(state), m.wall_height(state), m.cutaway_fish(state)
    state.sea_level, state.acidity = 40.0, 40.0
    state.capacity["adaptation"] = 6
    state.fish_yield_history.extend([0.3] * 6)
    m.render()
    body = game_env.elements["hb-cutaway-body"]
    assert m.water_line(state) < start[0] and m.wall_height(state) > start[1]
    assert "cut-layer--fish" in body.innerHTML and "seawalls" in body.innerHTML
    click(game_env, "cutaway:layer", "fish")
    assert "cut-layer--fish" not in body.innerHTML and "cut-layer--pipes" in body.innerHTML
    click(game_env, "cutaway:layer", "fish")


def test_the_low_poly_coast_is_given_the_live_water_level(game_env):
    m, state = game_env.module, game_env.state
    state.sea_level = 32.0
    m.render()
    data = m.coast3d_data(state)
    assert data["sea"] == 32.0 and len(data["rows"]) == 6 and data["rows"][0]["h"] > data["rows"][5]["h"]
    assert "2 of 6 rows under water" in m.coast3d_words(state)
    body = game_env.elements["hb-coast3d-body"].innerHTML
    assert "data-coast3d=" in body and "Turn left" in body
