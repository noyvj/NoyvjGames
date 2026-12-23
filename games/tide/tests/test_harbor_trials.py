"""GD-10 Harbor Trials: ten hand-made starts with a par and a gold score, stars kept in this browser, the shared level
select as the trial map, and a Trials board. Every par and gold is PROVED reachable: `trial_routes.json` holds one stored
route per trial, replayed here on the real engine through the real `apply_trial`, and it must reach gold."""
import json
import sys
import types

import pytest

from .pagefiles import GAME_DIR

ROUTES = json.loads((GAME_DIR / "tests" / "trial_routes.json").read_text(encoding="utf-8"))
ACTIONS = {"O": "output", "R": "reduction", "A": "adaptation"}


@pytest.fixture
def store(game_env, monkeypatch):
    values = {}
    monkeypatch.setattr(game_env.module, "_read_local_storage_item", lambda key: values.get(key))
    monkeypatch.setattr(game_env.module, "_write_local_storage_item", lambda key, value: values.__setitem__(key, value))
    return values


def do(m, state, code):
    if code in ACTIONS:
        return state.invest(ACTIONS[code])
    if code == "T":
        return state.diversify("tourism")
    if code == "Q":
        return state.diversify("aquaculture")
    if code in ("H1", "H2"):
        return state.protect_heritage(m.heritage_sites(state.coastline)[int(code[1]) - 1]["id"])
    if code == "X":
        return state.managed_retreat()
    if code == "Z":
        return state.brace_for_acid_tide()
    if code == "BB":
        return state.add_brace("barriers")
    if code == "BE":
        return state.add_brace("evacuate")
    if code == "MN":
        return state.fund_monitoring()
    raise AssertionError(code)


def play_route(m, trial, route):
    state = m.apply_trial(m.SettlementState(), trial)
    m.runstate.state = state
    for season_actions in route:
        for code in season_actions:
            assert do(m, state, code), (trial["id"], code, "a stored route step stopped being legal")
        state.advance_season()
    return state


def test_there_are_ten_trials_and_every_fifth_is_a_mode_or_a_mechanic(game_env):
    trials = game_env.module.TRIALS
    assert len(trials) == 10 and len({t["id"] for t in trials}) == 10 and len({t["title"] for t in trials}) == 10
    kinds = [t["kind"] for t in trials]
    assert kinds[4] == "mode" and kinds[9] == "mechanic" and kinds.count("level") == 8
    assert game_env.module.TRIAL_IDS == tuple(t["id"] for t in trials)


def test_every_trial_is_a_legal_start(game_env):
    m = game_env.module
    for t in m.TRIALS:
        assert t["coast"] in ("open", "delta", "headland", "atoll", "port")
        assert t["scenario"] in ("conservative", "moderate", "severe")
        assert 8 <= t["seasons"] <= 20 and t["funds"] > 0 and 0 <= t["acidity"] < 100
        assert t["cap"] is None or 1 <= t["cap"] <= 5
        assert 0 < t["par"] < t["gold"] and t["blurb"]
        state = m.apply_trial(m.SettlementState(), t)
        assert state.coastline == t["coast"] and state.funds == t["funds"] and state.acidity == t["acidity"]
        assert state.trial == {"id": t["id"], "seasons": t["seasons"], "par": t["par"], "gold": t["gold"], "cap": t["cap"],
                               "done": False, "score": 0}
        assert state.storm_mode is t["storms"] and bool(state.acid_boss_mode) is t["boss"]
        assert state.keeps_records_out()


def test_stars_are_one_for_finishing_two_at_par_three_at_gold(game_env):
    m = game_env.module
    t = m.trial_def("first_tide")
    assert [m.stars_for(t, s) for s in (0, t["par"] - 1, t["par"], t["gold"] - 1, t["gold"], 999)] == [1, 1, 2, 2, 3, 3]
    assert m.star_text(2) == "\u2605\u2605\u2606"


@pytest.mark.parametrize("trial_id", sorted(ROUTES))
def test_the_stored_route_reaches_gold_so_par_and_gold_are_proved_reachable(game_env, trial_id):
    m = game_env.module
    trial = m.trial_def(trial_id)
    state = play_route(m, trial, ROUTES[trial_id]["route"])
    assert state.trial["done"] and state.trial["score"] == ROUTES[trial_id]["best"] >= trial["gold"]
    assert state.trial["score"] == state.trial_score()  # nothing changes once the last season has resolved
    assert m.stars_for(trial, state.trial["score"]) == 3


@pytest.mark.parametrize("trial_id", sorted(ROUTES))
def test_doing_nothing_finishes_below_par_so_the_stars_are_earned(game_env, trial_id):
    m = game_env.module
    trial = m.trial_def(trial_id)
    state = play_route(m, trial, [[] for _ in range(trial["seasons"])])
    assert state.trial["done"] and state.trial["score"] == ROUTES[trial_id]["floor"] < trial["par"]
    assert m.stars_for(trial, state.trial["score"]) == 1  # finishing is always one star


def test_every_trial_has_a_route_and_par_sits_between_the_floor_and_gold(game_env):
    m = game_env.module
    assert set(ROUTES) == set(m.TRIAL_IDS)
    for t in m.TRIALS:
        assert ROUTES[t["id"]]["floor"] < t["par"] < t["gold"] <= ROUTES[t["id"]]["best"]


def test_the_score_is_read_exactly_when_the_last_season_resolves(game_env):
    m = game_env.module
    t = m.trial_def("first_tide")
    state = m.apply_trial(m.SettlementState(), t)
    m.runstate.state = state
    for _ in range(t["seasons"] - 1):
        state.advance_season()
    assert not state.trial["done"] and state.trial_seasons_left() == 1
    state.advance_season()
    assert state.trial["done"] and state.trial_seasons_left() == 0
    booked = state.trial["score"]
    assert booked == state.trial_score()
    state.invest("adaptation")
    for _ in range(4):
        state.advance_season()  # playing on (Advance x5 can run past the end) never changes the booked result
    assert state.trial["score"] == booked


def test_the_score_formula_is_population_sites_fishing_and_half_the_damage_avoided(game_env):
    m = game_env.module
    state = m.apply_trial(m.SettlementState(), m.trial_def("three_hands"))
    for _ in range(3):
        state.advance_season()
    expected = (int(state.population) + 15 * state.protected_heritage_count() + round(state.fish_yield_multiplier() * 40)
                + round(state.damage_saved() / 2))
    assert state.trial_score() == expected


def test_the_investment_cap_ends_a_seasons_buying_and_a_new_season_resets_it(game_env):
    m = game_env.module
    state = m.apply_trial(m.SettlementState(), m.trial_def("three_hands"))
    m.runstate.state = state
    assert [state.invest("adaptation") for _ in range(4)] == [True, True, True, False]
    assert not state.invest_allowed() and state.capacity["adaptation"] == 3
    state.advance_season()
    assert state.invest_allowed() and state.invest("reduction")


def test_the_capped_trial_disables_the_invest_buttons_and_says_why(game_env):
    m = game_env.module
    m.start_trial_run("three_hands")
    for _ in range(3):
        game_env.invest("adaptation")
    m.render()
    assert all(game_env.elements[f"{c}-invest-button"].disabled for c in ("output", "reduction", "adaptation"))
    assert "3 of 3" in m.trial_status_text()
    game_env.advance_season()
    assert not game_env.elements["adaptation-invest-button"].disabled


def test_a_run_without_a_trial_has_no_cap(game_env):
    state = game_env.module.SettlementState()
    assert state.invest_allowed() and state.trial is None and state.trial_seasons_left() == 0


def test_a_trial_stays_out_of_the_almanac_the_personal_best_and_the_library(game_env, store):
    m = game_env.module
    m.start_trial_run("first_tide")
    seasons_before = m.almanac["seasons"]
    for _ in range(12):
        m.state.invest("adaptation")
        m.state.advance_season()
        m.render()
    assert m.state.trial["done"] and m.state.keeps_records_out()
    assert m.almanac["seasons"] == seasons_before and m.almanac["best"] == {}
    assert m.best_coastline_saved == 0.0


# ---- results kept in this browser ------------------------------------------------------------------------------------
def test_a_finished_trial_keeps_its_best_score_and_stars(game_env, store):
    m = game_env.module
    t = m.trial_def("first_tide")
    assert m.record_result("first_tide", t["par"]) is True
    assert m.load_results()["first_tide"] == {"score": t["par"], "stars": 2}
    assert m.record_result("first_tide", t["par"] - 5) is False  # a worse result never replaces the best
    assert m.record_result("first_tide", t["gold"]) is True
    assert m.load_results()["first_tide"]["stars"] == 3 and m.stars_total() == 3


def test_hostile_stored_results_are_dropped_and_stars_are_recomputed(game_env, store):
    m = game_env.module
    store[m.TRIALS_KEY] = json.dumps({"best": {
        "first_tide": {"score": 5, "stars": 3},  # a claimed star count is never trusted
        "sour_water": {"score": True}, "low_delta": {"score": -1}, "three_hands": {"score": 10**9},
        "nope": {"score": 50}, "storm_season": "x", "atoll_squeeze": {"score": 1.5}}})
    assert m.load_results() == {"first_tide": {"score": 5, "stars": 1}}
    for junk in ("not json", "[]", "5", json.dumps({"best": []}), json.dumps({"best": 3})):
        store[m.TRIALS_KEY] = junk
        assert m.load_results() == {}
    assert not m.record_result("nope", 5) and not m.record_result("first_tide", True) and not m.record_result("first_tide", -3)


def test_rendering_a_finished_trial_books_it_once_and_tells_the_ticker(game_env, store):
    m = game_env.module
    m.start_trial_run("first_tide")
    for _ in range(12):
        m.state.invest("adaptation")
        m.state.advance_season()
    assert "first_tide" not in m.load_results()
    m.render()
    assert m.load_results()["first_tide"]["score"] == m.state.trial["score"]
    m.render()  # a second render changes nothing
    assert m.book_result() is False


# ---- save and load ------------------------------------------------------------------------------------------------
def test_a_saved_trial_comes_back_with_its_rules_and_an_old_save_has_none(game_env):
    m = game_env.module
    m.start_trial_run("three_hands")
    for _ in range(5):
        m.state.advance_season()
    data = json.loads(json.dumps(m.get_state()))
    assert data["trial"] == {"id": "three_hands", "done": False, "score": 0}
    m.runstate.state = m.SettlementState()
    m.load_state(data)
    assert m.state.trial == m.trial_dict(m.trial_def("three_hands")) and m.state.keeps_records_out()
    assert not m.state.invest_allowed() or sum(m.state.buys_now) < 3
    data.pop("trial")
    m.load_state(data)
    assert m.state.trial is None


def test_a_finished_trial_round_trips_and_hostile_trial_fields_are_dropped(game_env):
    m = game_env.module
    m.start_trial_run("first_tide")
    for _ in range(12):
        m.state.advance_season()
    data = json.loads(json.dumps(m.get_state()))
    assert data["trial"]["done"] is True and data["trial"]["score"] == m.state.trial["score"]
    m.load_state(json.loads(json.dumps(data)))
    assert m.state.trial["done"] and m.state.trial["score"] == data["trial"]["score"]
    for bad in ("x", 5, [], {"id": "nope"}, {"id": 4}, {}):
        data["trial"] = bad
        m.load_state(json.loads(json.dumps(data)))
        assert m.state.trial is None
    data["trial"] = {"id": "first_tide", "done": "yes", "score": "9"}
    m.load_state(json.loads(json.dumps(data)))
    assert m.state.trial["done"] is False and m.state.trial["score"] == 0
    data["trial"] = {"id": "first_tide", "done": True, "score": 10**12}
    m.load_state(json.loads(json.dumps(data)))
    assert m.state.trial["score"] <= m.TRIAL_SCORE_MAX
    data["trial"] = {"id": "first_tide", "par": 1, "gold": 2, "cap": 99}  # par, gold and cap always come from the definition
    m.load_state(json.loads(json.dumps(data)))
    assert m.state.trial["par"] == m.trial_def("first_tide")["par"] and m.state.trial["cap"] is None


def test_an_ordinary_run_saves_no_trial_key(game_env):
    assert "trial" not in game_env.module.get_state()


# ---- the board and the trial map ----------------------------------------------------------------------------------
class FakeButton:
    def __init__(self, action, arg=None):
        self.attrs = {"data-action": action, "data-arg": arg}

    def getAttribute(self, name):
        return self.attrs.get(name)


def click(m, action, arg=None):
    m.on_boards_click(types.SimpleNamespace(target=FakeButton(action, arg)))


def test_the_board_lists_all_ten_trials_and_names_the_rules(game_env, store):
    m = game_env.module
    m.render()
    html = game_env.elements["trials-board-body"].innerHTML
    assert html.count("<li>") == 10 and "Open the trial map" in html and 'id="trial-status"' in html
    assert "not finished yet" in html and "No trial is running" in html


def test_starting_a_trial_on_a_fresh_page_replaces_the_run_at_once(game_env, store):
    m = game_env.module
    assert m.on_level_start("sour_water") is True
    assert m.state.trial["id"] == "sour_water" and m.state.acidity == 20.0 and m.state.season == 1


def test_an_unknown_trial_id_starts_nothing(game_env, store):
    m = game_env.module
    assert m.on_level_start("nope") is False and m.state.trial is None
    assert m.start_trial_run("nope") is False


def test_a_run_in_progress_is_only_replaced_after_the_board_asks(game_env, store):
    m = game_env.module
    m.state.invest("adaptation")
    m.state.advance_season()
    m.on_level_start("low_delta")
    assert m.state.trial is None and m.pending_trial() == "low_delta"
    html = game_env.elements["trials-board-body"].innerHTML
    assert "This replaces the run on screen" in html and "trial-confirm-button" in html and "trial-cancel-button" in html
    click(m, "trial-cancel")
    assert m.state.trial is None and m.pending_trial() == ""
    m.on_level_start("low_delta")
    click(m, "trial-confirm", "sour_water")  # a confirm for some other trial than the one asked about does nothing
    assert m.state.trial is None
    click(m, "trial-confirm", "low_delta")
    assert m.state.trial["id"] == "low_delta" and m.state.season == 1 and m.state.coastline == "delta"


def test_the_shared_level_select_gets_ten_levels_a_chain_of_unlocks_and_the_stored_results(game_env, store, monkeypatch):
    m = game_env.module
    created, opened, states = [], [], []

    def to_js(value, **_kwargs):
        return types.SimpleNamespace(**value) if isinstance(value, dict) else value

    instance = types.SimpleNamespace(open=lambda: opened.append(1), setState=states.append)
    window = types.SimpleNamespace(NoyvjLevels=types.SimpleNamespace(create=lambda options: created.append(options) or instance))
    monkeypatch.setattr(sys.modules["js"], "window", window, raising=False)
    monkeypatch.setattr(sys.modules["js"], "Object", types.SimpleNamespace(fromEntries=None), raising=False)
    monkeypatch.setattr(sys.modules["pyodide.ffi"], "to_js", to_js, raising=False)
    m.record_result("first_tide", m.trial_def("first_tide")["par"])
    click(m, "trials-open")
    assert len(opened) == 1 and len(created) == 1
    options = created[0]
    assert options.game == "tide" and options.title == "Harbor Trials" and callable(options.onStart)
    levels = options.levels
    assert [lv["id"] for lv in levels] == list(m.TRIAL_IDS) and "requires" not in levels[0]
    assert all(levels[i]["requires"] == [levels[i - 1]["id"]] for i in range(1, 10))
    assert all(lv["better"] == "higher" and "Par" in lv["blurb"] for lv in levels)
    assert options.state["done"] == ["first_tide"]
    assert options.state["best"]["first_tide"]["text"].startswith("\u2605\u2605\u2606")
    options.onStart("storm_season", None)
    assert m.state.trial["id"] == "storm_season" and m.state.storm_mode
    click(m, "trials-open")  # one instance is made once and reused
    assert len(created) == 1


def test_without_the_level_select_script_the_board_says_so_and_nothing_breaks(game_env, store):
    m = game_env.module
    click(m, "trials-open")
    assert "not available" in game_env.elements["trials-board-body"].innerHTML


def test_the_trial_status_counts_down_then_reports_the_result(game_env, store):
    m = game_env.module
    m.start_trial_run("first_tide")
    assert "12 seasons left" in m.trial_status_text() and "Par" in m.trial_status_text()
    for _ in range(12):
        m.state.advance_season()
    text = m.trial_status_text()
    assert "Finished First Tide" in text and "of 3 stars" in text


# ---- the files ----------------------------------------------------------------------------------------------------
def test_the_new_modules_are_loaded_in_the_same_order_by_game_py_and_boot_js(game_env):
    boot = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
    game = (GAME_DIR / "game.py").read_text(encoding="utf-8")
    for name in ("tide_trialdata", "tide_trials", "tide_charter"):
        assert f'"{name}.py"' in boot and f'"{name}"' in game
    order = [n for n in ("tide_coasts.py", "tide_trialdata.py", "tide_rivals.py", "tide_trials.py", "tide_charter.py", "tide_boards.py")]
    positions = [boot.index(f'"{n}"') for n in order]
    assert positions == sorted(positions)


def test_the_page_loads_the_shared_level_select_script(game_env):
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert "shared/level-select.js" in html and "shared/skill-tree.js" in html


def test_the_changelog_names_the_trials(game_env):
    entries = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
    assert any("Harbor Trials" in e["entry"] for e in entries)
