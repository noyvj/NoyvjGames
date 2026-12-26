"""GF-6 Ranch of the Week (herd_week.py): a date-seeded challenge on a private farm, with a weekly history."""

import datetime
import json
import re
import types

import pytest

MONDAY = datetime.date(2026, 12, 21)


@pytest.fixture
def week(game_env, monkeypatch):
    import herd_week

    monkeypatch.setattr(herd_week, "week_today", lambda: MONDAY)
    herd_week.mount()  # LZ-4: what boot.js does when the panel is first opened
    return herd_week


def _play(week, rounds=20, buys=3):
    message = ""
    for _ in range(buys):
        week.week_act("herd")
    for _ in range(rounds):
        message = week.week_act("advance")
    return message


def test_a_week_is_the_same_from_monday_to_sunday_and_changes_the_next_monday(week):
    first = week.week_spec(MONDAY)
    sunday = week.week_spec(MONDAY + datetime.timedelta(days=6))
    following = week.week_spec(MONDAY + datetime.timedelta(days=7))
    assert (first["week"], first["handicap"], first["shocks"]) == (sunday["week"], sunday["handicap"], sunday["shocks"])
    assert following["week"] == "2026-W53" and following["handicap"]["id"] != first["handicap"]["id"]
    assert sorted(first["shocks"]) == [5, 10, 15] and len(set(first["shocks"].values())) == 3


def test_every_handicap_comes_round_and_its_rules_are_legal(week):
    ids = {week.week_spec(MONDAY + datetime.timedelta(weeks=i))["handicap"]["id"] for i in range(len(week.HANDICAPS))}
    assert ids == {h["id"] for h in week.HANDICAPS}
    for handicap in week.HANDICAPS:
        for name, value in handicap.get("rules", {}).items():
            spec = week.RULE_SPECS[name]
            assert spec["min"] <= value <= spec["max"]


def test_playing_the_week_never_touches_the_real_farm_or_the_save(week, game_env):
    before = json.dumps(game_env.module.get_state(), sort_keys=True)
    _play(week)
    assert json.dumps(game_env.module.get_state(), sort_keys=True) == before


def test_the_private_farm_ignores_the_players_rules_perks_and_boon(week, game_env):
    import herd_runstate as runstate

    plain = week.week_html()
    runstate.ranch_rules = dict(runstate.ranch_rules, starting_funds=600.0)
    runstate.legacy_perks = {"heritage_line": 1}
    runstate.daily_boon = [datetime.date.today().isoformat(), "cheap_calves"]
    rules = runstate.ranch_rules
    assert week.week_html() == plain
    assert runstate.ranch_rules is rules and runstate.daily_boon is not None


def test_a_blocked_lever_cannot_be_bought(week, monkeypatch):
    spec = week.week_spec(MONDAY)
    assert spec["handicap"]["id"]
    for i in range(len(week.HANDICAPS)):
        day = MONDAY + datetime.timedelta(weeks=i)
        monkeypatch.setattr(week, "week_today", lambda day=day: day)
        for key in week.week_spec(day)["handicap"].get("blocked", ()):
            assert week.week_act(key) == ""
            assert "closed this week" in week.week_html()


def test_a_capture_shortage_stops_at_the_limit(week, monkeypatch):
    day = next(d for d in (MONDAY + datetime.timedelta(weeks=i) for i in range(len(week.HANDICAPS)))
               if week.week_spec(d)["handicap"]["id"] == "capture_shortage")
    monkeypatch.setattr(week, "week_today", lambda: day)
    for _ in range(9):
        week.week_act("capture")
    assert week.load_week()["actions"].count("capture") == 6
    assert "Capture system: none left this week" in week.week_html()


def test_a_simple_plan_beats_buying_nothing_in_every_week(week):
    for i in range(len(week.HANDICAPS)):
        spec = week.week_spec(MONDAY + datetime.timedelta(weeks=i))
        with week.week_world(spec):
            idle, _ = week.replay(spec, ["advance"] * 20)
            plan = []
            for _round in range(20):
                plan += ["capture"] * 3 + ["feed"] * (_round == 0) * 2 + ["herd"] * 2 * (3 <= _round <= 9) + ["advance"]
            # keep at most 8 capture systems
            trimmed, captures = [], 0
            for action in plan:
                captures += action == "capture"
                if action != "capture" or captures <= 8:
                    trimmed.append(action)
            busy, _ = week.replay(spec, trimmed)
            assert week.week_score(busy) > week.week_score(idle), spec["handicap"]["id"]


def test_a_finished_run_files_the_best_score_and_reports_it(week, game_env, monkeypatch):
    sent = []
    import sys

    monkeypatch.setattr(sys.modules["js"], "window", types.SimpleNamespace(herdWeekReport=lambda *a: sent.append(a)), raising=False)
    message = _play(week)
    assert message.startswith("Week run finished")
    history = week.load_week()["history"]
    assert len(history) == 1 and history[0][0] == "2026-W52"
    best, label, ends = sent[0]
    assert best == history[0][1] and label == week.week_spec(MONDAY)["handicap"]["label"]
    assert ends == int(datetime.datetime(2026, 12, 28, tzinfo=datetime.timezone.utc).timestamp() * 1000)
    assert week.week_act("advance") == "" and week.week_act("herd") == ""
    week.week_act("restart")
    assert week.load_week()["actions"] == [] and week.load_week()["history"] == history
    _play(week, buys=0)  # a second run keeps the better of the two
    assert week.load_week()["history"][0][1] == max(best, sent[-1][0])


def test_the_run_is_resumed_by_replay_and_a_new_week_starts_fresh(week, monkeypatch):
    week.week_act("herd")
    week.week_act("advance")
    shown = week.week_html()
    assert "Round 2 of 20" in shown and shown == week.week_html()
    monkeypatch.setattr(week, "week_today", lambda: MONDAY + datetime.timedelta(days=7))
    assert "Round 1 of 20" in week.week_html()


def test_the_history_strip_keeps_recent_weeks(week, monkeypatch):
    for i in range(10):
        day = MONDAY + datetime.timedelta(weeks=i)
        monkeypatch.setattr(week, "week_today", lambda day=day: day)
        _play(week, buys=1)
    assert len(week.load_week()["history"]) == 10
    assert week.week_html().count('class="week-strip-score"') == 8


@pytest.mark.parametrize("stored", ["", "not json", "[]", '{"week": 5, "actions": "x", "history": [[1, 2], null]}',
                                    '{"week": "2026-W52", "actions": ["fly", 3, {}], "history": [["2026-W52", "a", "no_pivot"]]}'])
def test_bad_stored_data_is_dropped(week, game_env, stored):
    game_env.local_storage.setItem(week.WEEK_STORAGE_KEY, stored)
    assert week.load_week()["history"] == []
    assert "Round 1 of 20" in week.week_html()


def test_the_sandbox_pauses_the_week(week, game_env):
    game_env.module.sandbox_enter()
    assert "sandbox" in week.week_act("herd")
    game_env.module.sandbox_leave()
    assert week.load_week()["actions"] == []


def test_a_click_redraws_the_box_and_announces(week, game_env):
    target = types.SimpleNamespace(getAttribute=lambda name: "herd")
    game_env.elements["week-box"].dispatch("click", types.SimpleNamespace(target=target))
    assert game_env.elements["week-status"].innerText == "Bought."
    assert "have 1" in game_env.elements["week-box"].innerHTML


def test_everything_herd_loads_is_precached_for_offline_starts():
    # A first visit can fetch a file before the service worker is in control; only the precache is sure to hold it.
    from pathlib import Path

    manifest = json.loads((Path(__file__).resolve().parents[3] / "offline-manifest.json").read_text(encoding="utf-8"))
    game = manifest["games"]["herd"]
    assert [e["path"] for e in game["files"] + game["shared"] if not e["precached"]] == []

    boot = (Path(__file__).resolve().parents[1] / "boot.js").read_text(encoding="utf-8")
    sw = (Path(__file__).resolve().parents[3] / "sw.js").read_text(encoding="utf-8")
    shared = re.findall(r'"\.\./\.\./(shared/[a-z_]+\.py)"', boot)  # the manifest misses some of these
    assert shared and [name for name in shared if f'"{name}"' not in sw] == []
