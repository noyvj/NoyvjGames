"""GD-2 the Harbor Charter: Charter Marks (earned, never bought, never random), a small skill tree on the shared skill-tree
rules, two run perks used by a Charter run and three cosmetic pier styles. Hostile storage is trimmed, a Charter run stays
out of the standard records, and every perk can be refunded."""
import json
import sys
import types

import pytest
import skill_tree as rules

from .pagefiles import GAME_DIR


@pytest.fixture
def store(game_env, monkeypatch):
    values = {}
    monkeypatch.setattr(game_env.module, "_read_local_storage_item", lambda key: values.get(key))
    monkeypatch.setattr(game_env.module, "_write_local_storage_item", lambda key, value: values.__setitem__(key, value))
    return values


def give(m, store, runs=0, ach=0, owned=(), pier="driftwood"):
    store[m.CHARTER_KEY] = json.dumps({"owned": list(owned), "runs": runs, "ach": ach, "pier": pier})


class FakeButton:
    def __init__(self, action, arg=None):
        self.attrs = {"data-action": action, "data-arg": arg}

    def getAttribute(self, name):
        return self.attrs.get(name)


def click(m, action, arg=None):
    m.on_boards_click(types.SimpleNamespace(target=FakeButton(action, arg)))


def test_the_tree_is_valid_on_the_shared_rules_and_costs_eight_marks_in_all(game_env):
    m = game_env.module
    assert rules.validate(m.CHARTER_TREE) == []
    assert sum(rules.cost_of(n) for n in rules.nodes_of(m.CHARTER_TREE)) == 8
    assert m.CHARTER_TREE["currency"] == "Charter Marks"
    assert set(m.RUN_PERKS) == {"sandbag_start", "second_monitor"}


def test_marks_come_from_three_capped_sources(game_env, store):
    m = game_env.module
    assert m.marks_earned() == 0
    give(m, store, runs=3, ach=7)
    assert m.marks_breakdown(stars=4) == {"runs": 3, "achievements": 2, "trials": 1} and m.marks_earned(stars=4) == 6
    give(m, store, runs=99, ach=9999)
    top = m.marks_breakdown(stars=999)
    assert top == {"runs": 5, "achievements": 6, "trials": 6} and sum(top.values()) == 17
    assert min(5 + 6, 5 + 6, 6 + 6) >= 8  # any two sources alone can pay for the whole tree (8 marks)


def test_trial_stars_feed_the_marks(game_env, store):
    m = game_env.module
    for trial_id in ("first_tide", "sour_water", "low_delta"):
        m.record_result(trial_id, m.trial_def(trial_id)["gold"])
    assert m.stars_total() == 9 and m.marks_breakdown()["trials"] == 3


def test_a_run_to_the_end_of_season_twelve_banks_one_mark_exactly_once(game_env, store):
    m = game_env.module
    m.charter_resync()
    for _ in range(11):
        m.state.advance_season()
        m.render()
    assert m.load_charter()["runs"] == 0
    m.state.advance_season()
    m.render()
    assert m.load_charter()["runs"] == 1
    for _ in range(3):
        m.state.advance_season()
        m.render()
    m.render()
    assert m.load_charter()["runs"] == 1


def test_loading_a_save_past_season_twelve_banks_nothing(game_env, store):
    m = game_env.module
    for _ in range(14):
        m.state.advance_season()
    data = json.loads(json.dumps(m.get_state()))
    m.runstate.state = m.SettlementState()
    m.load_state(data)
    m.render()
    assert m.load_charter()["runs"] == 0


def test_advancing_five_seasons_over_the_line_still_banks_one_mark(game_env, store):
    m = game_env.module
    for _ in range(10):
        m.state.advance_season()
    m.render()
    game_env.advance_x5()
    assert m.state.season > 12
    assert m.load_charter()["runs"] == 1  # render() ran inside the click
    m.render()
    assert m.load_charter()["runs"] == 1


def test_runs_are_capped_and_a_trial_never_banks_a_run_mark(game_env, store):
    m = game_env.module
    give(m, store, runs=5)
    m.charter_resync()
    for _ in range(12):
        m.state.advance_season()
    m.render()
    assert m.load_charter()["runs"] == 5
    give(m, store, runs=0)
    m.start_trial_run("first_tide")
    for _ in range(12):
        m.state.advance_season()
        m.render()
    assert m.load_charter()["runs"] == 0


def test_the_most_achievements_one_run_has_earned_is_remembered(game_env, store, monkeypatch):
    m = game_env.module
    monkeypatch.setattr(m, "achievement_ids_earned", lambda: ["a"] * 4)
    m.render()
    assert m.load_charter()["ach"] == 4
    monkeypatch.setattr(m, "achievement_ids_earned", lambda: ["a"] * 2)
    m.render()
    assert m.load_charter()["ach"] == 4  # a worse run never lowers it


def test_buying_needs_marks_and_the_pier_chain_in_order(game_env, store):
    m = game_env.module
    give(m, store, runs=1)
    assert m.buy_perk("sandbag_start")["ok"] is False  # costs two marks and there is one
    assert m.buy_perk("pier_lantern")["ok"] is False  # needs the stone pier first
    assert m.buy_perk("pier_stone")["ok"] is True and m.marks_left() == 0
    give(m, store, runs=5)
    assert m.buy_perk("pier_stone")["ok"]
    assert m.buy_perk("pier_lantern")["ok"] and m.buy_perk("pier_coral")["ok"] and m.marks_left() == 1


def test_refunds_return_the_marks_and_refuse_a_perk_something_else_needs(game_env, store):
    m = game_env.module
    give(m, store, runs=5, owned=["pier_stone", "pier_lantern"], pier="lantern")
    assert m.refund_perk("pier_stone")["ok"] is False
    assert m.refund_perk("pier_lantern")["ok"] and m.load_charter()["pier"] == "driftwood"
    assert m.refund_all_perks() and m.load_charter()["owned"] == [] and m.marks_left() == 5


def test_hostile_stored_charter_data_is_trimmed_never_trusted(game_env, store):
    m = game_env.module
    store[m.CHARTER_KEY] = json.dumps({"owned": ["sandbag_start", "pier_coral", "nope", 5, "second_monitor"], "runs": 1,
                                       "ach": -5, "pier": "coral"})
    record = m.load_charter()
    assert record["runs"] == 1 and record["ach"] == 0
    assert m.marks_earned(record) == 1 and rules.spent(m.CHARTER_TREE, record["owned"]) <= 1
    assert record["pier"] == "driftwood"
    for junk in ("not json", "[]", "5", json.dumps({"owned": "x", "runs": "9", "pier": 4}), json.dumps({"runs": True})):
        store[m.CHARTER_KEY] = junk
        record = m.load_charter()
        assert record["owned"] == [] and record["pier"] == "driftwood" and 0 <= record["runs"] <= 5


def test_a_pier_style_must_be_owned_before_it_can_be_worn(game_env, store):
    m = game_env.module
    give(m, store, runs=5, owned=["pier_stone"])
    assert m.set_pier("lantern") is False and m.set_pier("stone") is True
    assert m.load_charter()["pier"] == "stone"
    assert m.set_pier("driftwood") is True and m.set_pier("nope") is False


def test_the_pier_is_drawn_on_the_scene_and_changes_no_number(game_env, store):
    m = game_env.module
    give(m, store, runs=5, owned=["pier_stone", "pier_lantern"], pier="lantern")
    m.render()
    assert game_env.elements["tide-scene"].getAttribute("data-pier") == "lantern"
    before = (m.state.funds, m.state.population, m.state.acidity)
    m.set_pier("stone")
    m.render()
    assert game_env.elements["tide-scene"].getAttribute("data-pier") == "stone"
    assert (m.state.funds, m.state.population, m.state.acidity) == before


# ---- the run perks ----------------------------------------------------------------------------------------------------
def test_a_charter_run_with_the_sandbag_start_begins_with_the_first_tier_and_all_its_funds(game_env, store):
    m = game_env.module
    plain = m.SettlementState()
    fresh = m.SettlementState()
    assert m.apply_charter(fresh, ["sandbag_start"]) == ["sandbag_start"]
    assert fresh.capacity["adaptation"] == m.SANDBAG_START_CAPACITY == 3
    assert fresh.funds == plain.funds and fresh.charter_run() and fresh.keeps_records_out()


def test_apply_charter_does_nothing_without_a_run_perk(game_env):
    m = game_env.module
    fresh = m.SettlementState()
    assert m.apply_charter(fresh, ["pier_stone"]) == [] and not fresh.charter_run()
    assert fresh.capacity["adaptation"] == 0


def test_the_second_monitor_charge_allows_one_extra_report_inside_the_cooldown(game_env):
    m = game_env.module
    s = m.SettlementState()
    m.apply_charter(s, ["second_monitor"])
    s.funds = 1000.0
    assert s.fund_monitoring() is True
    assert s.monitor_cooling() and s.monitor_bonus_ready()
    assert s.fund_monitoring() is True  # the extra report, inside the cooldown
    assert not s.monitor_bonus_ready() and s.fund_monitoring() is False
    s.advance_season()
    assert s.fund_monitoring() is False
    s.advance_season()
    assert s.fund_monitoring() is True  # the normal cooldown has passed
    assert s.monitor_bonus_ready() is True  # the charge is back for this cooldown


def test_without_the_perk_the_monitoring_cooldown_is_unchanged(game_env):
    s = game_env.module.SettlementState()
    s.funds = 1000.0
    assert s.fund_monitoring() is True and s.fund_monitoring() is False and not s.monitor_bonus_ready()


def test_starting_a_charter_run_replaces_the_run_and_stays_out_of_the_records(game_env, store):
    m = game_env.module
    give(m, store, runs=5, owned=["sandbag_start", "second_monitor"])
    assert m.start_charter_run() is True
    assert m.state.charter_run() and m.state.capacity["adaptation"] == 3 and m.state.season == 1
    seasons_before = m.almanac["seasons"]
    for _ in range(6):
        m.state.advance_season()
        m.render()
    assert m.almanac["seasons"] == seasons_before and m.almanac["best"] == {} and m.best_coastline_saved == 0.0
    assert m.library_save_current() is False


def test_the_charter_run_button_needs_a_perk_and_asks_once_before_replacing_a_run(game_env, store):
    m = game_env.module
    assert m.start_charter_run() is False
    give(m, store, runs=5, owned=["sandbag_start"])
    m.render()
    html = game_env.elements["charter-board-body"].innerHTML
    assert "Start a Charter run" in html and "Sandbag start" in html
    m.state.invest("adaptation")
    m.state.advance_season()
    click(m, "charter-start")
    assert not m.state.charter_run() and "Click again to replace this run" in game_env.elements["charter-board-body"].innerHTML
    click(m, "charter-start")
    assert m.state.charter_run() and m.state.season == 1


def test_the_board_without_a_perk_points_to_the_tree_and_lists_the_sources(game_env, store):
    m = game_env.module
    m.render()
    html = game_env.elements["charter-board-body"].innerHTML
    assert "Buy a run perk below" in html and "Charter Marks: 0 earned" in html and "Nothing is lost" in html
    assert all(f'id="charter-pier-{s}"' not in html for s in ("stone", "lantern", "coral")) and 'id="charter-pier-driftwood"' in html


def test_pier_buttons_appear_only_when_owned_and_wear_the_style(game_env, store):
    m = game_env.module
    give(m, store, runs=5, owned=["pier_stone"])
    m.render()
    assert 'id="charter-pier-stone"' in game_env.elements["charter-board-body"].innerHTML
    click(m, "charter-pier", "stone")
    assert m.load_charter()["pier"] == "stone"
    click(m, "charter-pier", "coral")
    assert m.load_charter()["pier"] == "stone"


# ---- save and load -----------------------------------------------------------------------------------------------------
def test_a_charter_run_saves_and_loads_its_perks_and_an_ordinary_save_has_none(game_env, store):
    m = game_env.module
    assert "charter" not in m.get_state()
    give(m, store, runs=5, owned=["sandbag_start", "second_monitor"])
    m.start_charter_run()
    data = json.loads(json.dumps(m.get_state()))
    assert data["charter"] == {"perks": ["sandbag_start", "second_monitor"], "bonus": 0}
    m.runstate.state = m.SettlementState()
    m.load_state(data)
    assert m.state.charter_run() and m.state.charter_has("second_monitor") and m.state.keeps_records_out()
    data.pop("charter")
    m.load_state(data)
    assert m.state.charter is None and not m.state.keeps_records_out()


def test_hostile_charter_fields_in_a_save_are_dropped(game_env, store):
    m = game_env.module
    give(m, store, runs=5, owned=["sandbag_start"])
    m.start_charter_run()
    data = json.loads(json.dumps(m.get_state()))
    for bad in ("x", 5, [], {}, {"perks": "x"}, {"perks": []}, {"perks": ["nope", 3]}):
        data["charter"] = bad
        m.load_state(json.loads(json.dumps(data)))
        assert m.state.charter is None
    data["charter"] = {"perks": ["second_monitor", "nope"], "bonus": "x"}
    m.load_state(json.loads(json.dumps(data)))
    assert m.state.charter == {"perks": ["second_monitor"], "bonus": 0}


def test_loading_a_save_never_banks_a_mark(game_env, store):
    m = game_env.module
    for _ in range(12):
        m.state.advance_season()
    data = json.loads(json.dumps(m.get_state()))
    m.runstate.state = m.SettlementState()
    m.load_state(data)
    m.render()
    assert m.load_charter()["runs"] == 0


# ---- the shared skill tree -----------------------------------------------------------------------------------------------
def test_the_shared_skill_tree_is_given_the_tree_the_owned_perks_and_the_marks(game_env, store, monkeypatch):
    m = game_env.module
    renders, updates = [], []

    def to_js(value, **_kwargs):
        return types.SimpleNamespace(**value) if isinstance(value, dict) else value

    view = types.SimpleNamespace(update=updates.append)
    window = types.SimpleNamespace(NoyvjSkillTree=types.SimpleNamespace(
        render=lambda host, options: renders.append((host, options)) or view))
    monkeypatch.setattr(sys.modules["js"], "window", window, raising=False)
    monkeypatch.setattr(sys.modules["js"], "Object", types.SimpleNamespace(fromEntries=None), raising=False)
    monkeypatch.setattr(sys.modules["pyodide.ffi"], "to_js", to_js, raising=False)
    give(m, store, runs=2)
    m.set_tree_handlers(m.on_charter_buy, m.on_charter_refund, m.on_charter_refund_all)
    m.render()
    assert len(renders) == 1
    host, options = renders[0]
    assert host.id == "charter-tree" and options.tree is m.CHARTER_TREE and options.earned == 2 and options.owned == []
    assert options.refundNodes is True and callable(options.onBuy) and callable(options.onRefund) and callable(options.onRefundAll)
    m.render()
    assert len(renders) == 1 and updates == []  # nothing changed, nothing redrawn
    options.onBuy("pier_stone", None)
    assert m.load_charter()["owned"] == ["pier_stone"] and updates and updates[-1].earned == 2 and updates[-1].owned == ["pier_stone"]
    options.onRefund("pier_stone", None)
    assert m.load_charter()["owned"] == []
    options.onBuy("pier_stone", None)
    options.onRefundAll(None)
    assert m.load_charter()["owned"] == []


def test_without_the_shared_skill_tree_script_nothing_breaks(game_env, store):
    m = game_env.module
    assert m.sync_tree() is False
    m.render()


# ---- the files ----------------------------------------------------------------------------------------------------------
def test_the_page_carries_the_charter_pieces_and_the_changelog_names_them(game_env):
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert "shared/skill-tree.js" in html
    entries = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
    assert any("Charter" in e["entry"] for e in entries)
    css = (GAME_DIR / "style-2-visuals.css").read_text(encoding="utf-8")
    for style in ("stone", "lantern", "coral"):
        assert f'data-pier="{style}"' in css
    assert "animation" not in css[css.index(".tide-pier"):]  # the pier is still: nothing to turn off
