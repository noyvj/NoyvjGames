"""GG-9: the challenge ladder (named modifier runs, medals, trophy shelf, the shared level select).

Medal bands are proved here: four fixed reference plans are played on every rung, the gold band is 95%, silver 60% and bronze
25% (rounded down to 0.1) of the best of them, so gold can always be reached and doing nothing never earns a medal."""

import json
import math
import sys
import types

import pytest

LEVELS = [
    "first_thaw", "minimalist", "output_pivot", "old_ways", "severe_season",
    "shoestring", "pure_preservation", "minimalist_two", "blind_five", "blind_ten",
]


def _buy(r, order):
    while any(r.invest(cat) for cat in order[:1]) or any(r.invest(cat) for cat in order[1:]):
        pass


def _plan_preserve(r, rnd):
    _buy(r, ("preserve", "monitor", "output") if r.feedback_dampening_fraction() < 0.8 else ("output", "preserve"))


def _plan_balanced(r, rnd):
    _buy(r, ("output",) if rnd <= 3 else ("preserve", "monitor", "output"))


def _plan_output_first(r, rnd):
    _buy(r, ("output",) if rnd <= 6 else ("preserve", "monitor", "output"))


def _plan_monitor(r, rnd):
    _buy(r, ("monitor", "preserve", "output"))


def _plan_nothing(r, rnd):
    pass


def _plan_all_output(r, rnd):
    _buy(r, ("output",))


PLANS = {"preserve": _plan_preserve, "balanced": _plan_balanced, "output_first": _plan_output_first, "monitor": _plan_monitor}


def _play(env, level, plan):
    m = env.module
    assert m.start_challenge(level), m.start_problem()
    for rnd in range(1, m.challenge_def()["rounds"] + 1):
        for r in (m.region, m.region_b, m.region_c):
            plan(r, rnd)
        env.advance_round()
    return m.challenge["done"]


@pytest.mark.parametrize("level", LEVELS)
def test_the_medal_bands_are_what_the_reference_plans_prove(game_env, level):
    """Re-derives the bands from the best reference plan, then checks them against the table."""
    m = game_env.module
    c = m.CHALLENGE_BY_KEY[level]
    best = 0.0
    for plan in PLANS.values():
        best = max(best, _play(game_env, level, plan)["saved"])
        _reset(game_env)
    for share, floor in zip((0.25, 0.60, 0.95), c["medals"]):
        assert floor == math.floor(best * share * 10) / 10, (level, best, share)
    assert 0 < c["medals"][0] < c["medals"][1] < c["medals"][2] <= best


def _reset(env):
    """A fresh game inside the same fake page: the module state is put back by loading a new module is overkill, so the
    regions are rebuilt in place."""
    m = env.module
    for r in (m.region, m.region_b, m.region_c, m.region_d):
        fresh = m.RegionState()
        r.__dict__.clear()
        r.__dict__.update(fresh.__dict__)
    m.challenge = None
    m.run_over = False
    m.run_result = None
    m.difficulty = "standard"


@pytest.mark.parametrize("level", LEVELS)
def test_gold_can_be_reached_and_nothing_earns_nothing(game_env, level):
    m = game_env.module
    c = m.CHALLENGE_BY_KEY[level]
    medals = []
    for plan in PLANS.values():
        medals.append(_play(game_env, level, plan)["medal"])
        _reset(game_env)
    assert "gold" in medals
    done = _play(game_env, level, _plan_nothing)
    assert done["medal"] == "none" and done["saved"] < c["medals"][0]
    _reset(game_env)
    assert _play(game_env, level, _plan_all_output)["medal"] == "none"


def test_the_ladder_is_a_valid_level_list(game_env):
    m = game_env.module
    levels = m.levels_list()
    assert [lv["id"] for lv in levels] == LEVELS and len({lv["id"] for lv in levels}) == 10
    assert [lv["kind"] for lv in levels][4] == "mode" and levels[9]["kind"] == "mechanic"  # every fifth one
    assert all(lv["kind"] == "level" for i, lv in enumerate(levels) if (i + 1) % 5)
    assert all(lv["blurb"] and len(lv["title"]) < 40 for lv in levels)
    assert all(c["rounds"] >= 12 for c in m.CHALLENGES)


def test_nothing_changes_without_a_challenge(game_env):
    m = game_env.module
    assert m.challenge is None and m.unranked_reasons() == []
    assert "challenge" not in m.get_state()
    assert m.invest_block_reason(m.region, "preserve") == ""
    assert m.previews_hidden() is False


def test_each_modifier_is_enforced(game_env):
    m = game_env.module
    assert m.start_challenge("minimalist")
    for _ in range(10):
        assert m.region.invest("output")
    assert m.region.invest("output") is False and "at most 10" in m.invest_block_reason(m.region, "output")
    m.render()
    assert game_env.elements["output-invest-button"].disabled is True
    _reset(game_env)
    assert m.start_challenge("output_pivot")
    assert m.region.invest("preserve") is False and m.region.invest("output")
    for _ in range(6):
        game_env.advance_round()
    assert m.region.invest("preserve")
    _reset(game_env)
    assert m.start_challenge("old_ways")
    assert m.region.invest("monitor") is False and m.region.invest("preserve")
    _reset(game_env)
    assert m.start_challenge("pure_preservation")
    assert m.region.invest("output") is False and m.region.invest("preserve")
    _reset(game_env)
    assert m.start_challenge("shoestring")
    assert all(r.funds == 150.0 for r in (m.region, m.region_b, m.region_c, m.region_d))
    _reset(game_env)
    assert m.start_challenge("severe_season")
    assert m.difficulty == "severe" and m.region.funds == m.STARTING_FUNDS - 60


def test_starting_needs_a_fresh_plain_game_and_dropping_is_exact(game_env):
    m = game_env.module
    assert m.start_problem() == ""
    assert m.start_challenge("nope") is False
    assert m.start_challenge("shoestring") and m.start_problem() and m.start_challenge("minimalist") is False
    assert m.can_drop() and m.drop_challenge()
    assert m.challenge is None and all(r.funds == m.STARTING_FUNDS for r in (m.region, m.region_b, m.region_c, m.region_d))
    assert m.start_challenge("severe_season") and m.drop_challenge()
    assert m.difficulty == "standard" and m.region.funds == m.STARTING_FUNDS
    for setup in (lambda: m.set_hold_the_line(True), lambda: m.set_long_game(True), lambda: m.set_crises(True),
                  lambda: m.set_grants(True), lambda: m.set_stabilise(True), lambda: m.set_difficulty("gentle")):
        assert setup()
        assert m.start_problem() and m.start_challenge("first_thaw") is False
        _reset(game_env)
        m.hold_the_line = m.long_game = False
        m.crises = m.new_crises()
        m.grants = m.new_grants()
        m.stabilise = m.new_stabilise()
    game_env.region.invest("output")
    assert "fresh game" in m.start_problem()


def test_the_run_ends_after_its_rounds_and_says_so(game_env):
    m = game_env.module
    done = _play(game_env, "first_thaw", _plan_preserve)
    assert m.run_over and m.region.round_number - 1 == 16
    assert game_env.elements["advance-round-button"].disabled is True
    assert done["medal"] in ("gold", "silver", "bronze")
    assert "Ladder result: First Thaw" in game_env.elements["station-desk"].innerHTML
    assert m.unranked_reasons() == ["a ladder challenge"]
    assert m.get_state()["unranked"] is True
    assert len(m.field_notes) == 1  # it also lands in Field Notes
    assert game_env.elements["hold-line-result"].hidden is True  # the Hold the Line result list stays out of it


def test_a_finished_run_is_saved_and_comes_back_over(game_env):
    m = game_env.module
    done = _play(game_env, "minimalist", _plan_preserve)
    state = json.loads(json.dumps(m.get_state()))
    assert state["challenge"] == {"id": "minimalist", "done": done}
    _reset(game_env)
    assert m.load_state(state) and not m.load_problems
    assert m.run_over and m.challenge["done"] == done and m.run_result["saved"] == done["saved"]
    state.pop("challenge")
    assert m.load_state(state)
    assert m.challenge is None and m.run_over is False


def test_a_run_in_progress_is_saved_and_carries_on(game_env):
    m = game_env.module
    m.start_challenge("old_ways")
    game_env.advance_round()
    state = json.loads(json.dumps(m.get_state()))
    assert state["challenge"] == {"id": "old_ways", "done": None}
    _reset(game_env)
    assert m.load_state(state)
    assert m.challenge == {"id": "old_ways", "done": None} and not m.run_over
    assert m.region.invest("monitor") is False


def test_corrupt_challenge_blocks_are_dropped_and_named(game_env):
    m = game_env.module
    for bad in ({"id": "zzz", "done": None}, {"id": "minimalist", "done": {"saved": "x", "medal": "gold"}}, "x",
                {"id": "minimalist", "done": {"saved": 3.0, "medal": "platinum"}}):
        state = json.loads(json.dumps(m.get_state()))
        state["challenge"] = bad
        assert m.load_state(state)
        assert m.challenge is None and "challenge ladder run" in m.load_problems
        assert not m.run_over


def test_the_trophy_shelf_keeps_the_best_on_this_device(game_env):
    m = game_env.module
    store = {}
    m._read_local_storage_item = lambda key: store.get(key)
    m._write_local_storage_item = lambda key, value: store.__setitem__(key, value)
    m.ladder_records().clear()
    _play(game_env, "first_thaw", _plan_balanced)
    first = dict(m.ladder_records()["first_thaw"])
    _reset(game_env)
    _play(game_env, "first_thaw", _plan_nothing)  # a worse run never lowers the shelf
    assert m.ladder_records()["first_thaw"] == first
    assert json.loads(store["thaw_ladder_v1"])["first_thaw"] == first
    html = m.ladder_setup_html()
    assert "Trophy shelf: 1 of 10" in html and "1. First Thaw:" in html and "not played yet" in html
    assert "challenge" not in json.dumps(m.get_state().get("region"))  # nothing of it rides in a region block
    # a stored record that is nonsense is ignored
    assert m._clean_records({"first_thaw": {"saved": "x", "medal": "gold"}, "zzz": {}, "minimalist": 3}) == {}


def test_a_finished_rung_with_an_extra_rule_on_gets_no_medal(game_env):
    m = game_env.module
    store = {}
    m._read_local_storage_item = lambda key: store.get(key)
    m._write_local_storage_item = lambda key, value: store.__setitem__(key, value)
    m.start_challenge("first_thaw")
    m.set_crises(True)
    for rnd in range(1, 17):
        _plan_preserve(m.region, rnd), _plan_preserve(m.region_b, rnd), _plan_preserve(m.region_c, rnd)
        game_env.advance_round()
    assert m.challenge["done"]["medal"] == "none" and m.challenge["done"]["saved"] > 0


def test_the_blind_stretch_hides_previews_then_gives_them_back(game_env):
    m = game_env.module
    root = types.SimpleNamespace(attrs={}, setAttribute=lambda k, v: root.attrs.__setitem__(k, v))
    sys.modules["js"].document.documentElement = root
    m.start_challenge("blind_five")
    game_env.advance_round()
    m.render()
    assert m.previews_hidden() is True and root.attrs["data-blindfold"] == "true"
    assert game_env.elements["output-forecast"].innerText == ""
    assert "no preview" in game_env.elements["advance-round-button"].title
    for _ in range(4):
        game_env.advance_round()
    assert m.region.round_number == 6 and m.previews_hidden() is False
    assert root.attrs["data-blindfold"] == "false"
    assert "funds/round" in game_env.elements["output-forecast"].innerText
    assert m.hard_mode is False  # the player's own hard mode switch was never touched


def test_a_players_own_blindfold_setting_survives_the_blind_stretch(game_env):
    m = game_env.module
    root = types.SimpleNamespace(attrs={}, setAttribute=lambda k, v: root.attrs.__setitem__(k, v))
    sys.modules["js"].document.documentElement = root
    m._read_local_storage_item = lambda key: "true" if key == "thaw-blindfold" else None
    m.start_challenge("blind_five")
    for _ in range(5):
        game_env.advance_round()
    assert root.attrs["data-blindfold"] == "true"


def test_the_stewards_are_not_changed_by_a_ladder_rule(game_env):
    m = game_env.module
    before = m.simulate_steward("kai")
    m.start_challenge("minimalist")
    assert m.simulate_steward("kai") == before and m.challenge_def()["id"] == "minimalist"


class _FakeScreens:
    def __init__(self):
        self.created, self.opened, self.state = [], 0, None

    def create(self, options):
        self.created.append(options)
        parent = self

        class Screen:
            def setState(self, state):
                parent.state = state

            def open(self):
                parent.opened += 1

        return Screen()


def _install_screen():
    fake = _FakeScreens()
    sys.modules["js"].window = types.SimpleNamespace(NoyvjLevels=types.SimpleNamespace(create=fake.create))
    sys.modules["js"].Object = types.SimpleNamespace(fromEntries=None)
    sys.modules["pyodide.ffi"].to_js = lambda value, dict_converter=None: value
    return fake


class _T:
    def __init__(self, action):
        self.a = action

    def closest(self, _s):
        return self

    def getAttribute(self, _n):
        return self.a


def test_the_level_select_opens_starts_a_rung_and_shows_progress(game_env):
    m = game_env.module
    fake = _install_screen()
    game_env.elements["run-setup-body"].dispatch("click", types.SimpleNamespace(target=_T("ladder:open")))
    assert fake.opened == 1 and len(fake.created) == 1
    options = fake.created[0]
    assert options["domId"] == "ladder-select" and [lv["id"] for lv in options["levels"]] == LEVELS
    assert options["state"] == {"done": [], "best": {}} and options["canPlay"]() is True
    options["onStart"]("minimalist", None)
    assert m.challenge["id"] == "minimalist"
    assert "Ladder challenge started: Minimalist" in game_env.elements["sr-announcer"].innerText
    assert options["canPlay"]() is not True  # a rung is already chosen: the cards say why
    options["onStart"]("first_thaw", None)  # refused, with the reason read out
    assert m.challenge["id"] == "minimalist" and "already chosen" in game_env.elements["sr-announcer"].innerText
    game_env.elements["run-setup-body"].dispatch("click", types.SimpleNamespace(target=_T("ladder:open")))
    assert len(fake.created) == 1  # built once
    m.drop_challenge()
    store = {}
    m._read_local_storage_item = lambda key: store.get(key)
    m._write_local_storage_item = lambda key, value: store.__setitem__(key, value)
    m.ladder_records().clear()
    _play(game_env, "first_thaw", _plan_preserve)
    assert fake.state["done"] == ["first_thaw"] and fake.state["best"]["first_thaw"]["value"] > 0
    assert all(len(b["text"]) <= 60 for b in fake.state["best"].values())


def test_without_the_shared_script_opening_the_ladder_does_nothing_bad(game_env):
    m = game_env.module
    assert m.open_ladder() is False
    assert m.handle_ladder_action("ladder:open") is False
    assert "Open the ladder" in game_env.elements["run-setup-body"].innerHTML


def test_the_setup_block_describes_the_rung_and_its_rule(game_env):
    m = game_env.module
    assert "No challenge chosen" in game_env.elements["run-setup-body"].innerHTML
    m.start_challenge("output_pivot")
    m.render()
    html = game_env.elements["run-setup-body"].innerHTML
    assert "round 1 of 18" in html and "only Output can be bought until round 6" in html and "Drop this challenge" in html
