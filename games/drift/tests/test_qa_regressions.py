"""QA pass (QA-2 / QA-1): one regression test per bug fixed."""
import copy
import json

MARKUP = "<img src=x onerror=a()>"  # 23 characters, inside the 30 a region name may hold


def _play(game_env, rounds):
    for _ in range(rounds):
        for _ in range(3):
            region = game_env.region
            total = region.total_capacity()
            game_env.invest("services" if total == 0 or region.capacity["services"] / total < 0.5 else "housing")
        game_env.advance_round()


def test_a_region_name_is_text_not_markup_in_the_run_history_and_archive(game_env):
    m = game_env.module
    game_env.region.region_name = MARKUP
    _play(game_env, 50)  # round 50 banks the run into the history and the archive
    assert m.run_history and m.archive
    m.archive_action("pick:0")
    for html in (m.run_history_html(), m.archive_html()):
        assert MARKUP not in html
        assert "&lt;img src=x onerror=a()&gt;" in html


def test_a_mentor_name_from_a_save_is_text_not_markup(game_env):
    m = game_env.module
    state = m.get_state()
    state["mentor"] = {"name": MARKUP, "thriving": 9, "build": [[1, 1, 1]], "curve": [20.0]}
    assert m.load_state(copy.deepcopy(state))
    assert m.region.mentor["name"] == MARKUP  # the save itself is kept as it was
    for html in (m.drift_mentor.row_html() if hasattr(m, "drift_mentor") else m.row_html(), m.panel_html()):
        assert MARKUP not in html


def test_what_if_names_every_kind_of_decision(game_env):
    m = game_env.module
    assert m._decision_label("partner", "sign:school") == "partnership: sign School board"
    assert m._decision_label("partner", "end:faith") == "partnership: end Faith hall"
    assert m._decision_label("festival", "food") == "Food festival"
    assert m._decision_label("volunteer", "cafe") == "Language café"
    assert m._decision_label("brace", None) == "brace"


def test_what_if_never_replays_or_shows_a_made_up_council_pick(game_env):
    m = game_env.module
    sim = type(game_env.region)()
    assert m._apply_decision(sim, "council", MARKUP) is False and sim.council_picks == []
    assert MARKUP not in m._decision_label("council", MARKUP)
    assert m._apply_decision(sim, "council", "night_school") is True


def test_a_hand_edited_save_loads_and_plays_instead_of_crashing(game_env):
    m = game_env.module
    _play(game_env, 6)
    m.region.calendar_log = [{"round": 1, "kind": "surge", "braced": False, "held": True}]
    good = m.get_state()
    good["last_milestone_snapshot"] = {
        "total_arrivals": 1.0, "integrated_population": 1.0, "average_strain": 0.1, "wellbeing_score": 40.0, "trend": "up",
    }
    for key, junk in (
        ("background_severity", 1e308), ("net_positive_round", {}), ("thriving_round", "x"),
        ("best_stable_streak", {"a": 1}), ("current_stable_streak", [1]), ("last_milestone_round", "5"),
        ("coda_legacy_choice", [1]), ("subscore_log", [{"service": [[]], "economy": "5"}]),
        ("last_milestone_snapshot", {"total_arrivals": None}),
        ("calendar", {"log": [{"round": 1, "kind": {"a": 1}, "braced": False, "held": True}]}),
    ):
        state = copy.deepcopy(good)
        state[key] = junk
        assert m.load_state(state), key
        game_env.advance_round()
        game_env.advance_round()
        m.get_state()


def test_a_good_milestone_snapshot_still_loads(game_env):
    m = game_env.module
    snapshot = {"total_arrivals": 9.0, "integrated_population": 4.0, "average_strain": 0.2, "wellbeing_score": 51.0, "trend": "improving"}
    assert m.load_state({"last_milestone_snapshot": snapshot})
    assert m.region.last_milestone_snapshot == snapshot


def test_absurd_numbers_in_a_save_neither_freeze_the_page_nor_break_saving(game_env):
    m = game_env.module
    _play(game_env, 3)
    for data in (
        {"round_number": 1e308}, {"round_number": 10**30}, {"integrated_population": 1e308}, {"funds": 1e308},
        {"background_severity": 1e308}, {"neighbor": {"round_number": 1e308, "background_severity": 1e308}},
        {"decision_log": [[1, "invest", "housing", 10**30]]}, {"decision_log": [[10**30, "brace", None, 1]]},
    ):
        assert m.load_state(data), data
        assert m.region.round_number <= 5_000
        game_env.advance_round()
        json.dumps(m.get_state(), allow_nan=False)


def test_unhashable_ids_in_saved_systems_are_ignored(game_env):
    m = game_env.module
    assert m.load_state({"systems": {"grants": {"active": {"id": [], "start": 1}, "last": {"id": {}}}}})
    assert m.load_state({"systems": {"emergency": {"response": {"choice": [], "round": 1}}}})
    assert m.load_state({"civics": {"festival": {"choice": [], "round": 1}}})


def test_an_archived_run_with_modular_homes_keeps_every_home_in_its_build_order(game_env):
    m = game_env.module
    m.handle_action("toggle:homes")
    game_env.region.funds = 500
    for _ in range(2):
        game_env.invest("housing")  # a modular unit while the choice is on
    game_env.advance_round()
    assert m.build_order()[0] == [2, 0, 0]


def test_the_unmanaged_region_is_cached_and_still_right_after_going_back(game_env):
    m = game_env.module
    far = m._simulate_control_region(20, False).wellbeing_log[:]
    near = m._simulate_control_region(5, False)
    assert near.round_number == 5 and near.wellbeing_log == far[:4]
    assert m._simulate_control_region(5, False) is near
    assert m._simulate_control_region(20, False).wellbeing_log == far


def test_reset_this_round_keeps_a_council_pick_in_the_what_if_record(game_env):
    m = game_env.module
    _play(game_env, 12)
    assert m.council_pick("education") is True
    game_env.invest("housing")
    assert m.reset_round() is True
    assert [e for e in game_env.region.decision_log if e[1] == "council"]
    assert m.replay_matches(game_env.region)
