"""I-1: the Region Archive. A run that finishes round 50 is kept in this browser with its name, difficulty, band, the
net-positive round, return on investment, spend split and wellbeing curve; up to three curves can be compared on one chart."""
import json
import sys

from systems_helpers import click_act

from .fakes import FakeStorage


def _storage():
    storage = FakeStorage()
    sys.modules["js"].localStorage = storage
    return storage


def _finish_a_run(env, name="Harbour Town", invest=True):
    """Plays 50 real rounds (a few purchases in round 1), so the curve and the spend split are real."""
    region = env.region
    region.region_name = name
    if invest:
        for _ in range(4):
            region.invest("services")
        region.invest("housing")
    for _ in range(50):
        env.advance_round()  # the 50th completes round 50, which banks the run


def test_the_archive_starts_empty_with_an_explanation(game_env):
    m = game_env.module
    assert m.archive == []
    html = m.archive_html()
    assert "Nothing archived yet" in html and "round 50" in html


def test_a_run_is_archived_once_at_the_end_of_round_fifty(game_env):
    m = game_env.module
    m.archive.clear()
    _finish_a_run(game_env)
    assert len(m.archive) == 1
    entry = m.archive[0]
    assert entry["name"] == "Harbour Town" and entry["difficulty"] == "Gentle" and entry["round"] == 50
    assert entry["band"] in ("Struggling", "Managing", "Thriving", "Model Region")
    assert len(entry["curve"]) == 50 and all(0 <= v <= 100 for v in entry["curve"])
    assert entry["spend"]["services"] == 80.0 and entry["spend"]["housing"] == 20.0
    game_env.advance_round()
    assert len(m.archive) == 1


def test_rewinding_across_the_bank_does_not_archive_twice(game_env):
    m = game_env.module
    m.archive.clear()
    game_env.region.round_number = 50
    game_env.advance_round()
    assert len(m.archive) == 1
    game_env.elements["rewind-button"].dispatch("click", None)
    game_env.elements["rewind-button"].dispatch("click", None)
    game_env.advance_round()
    assert len(m.archive) == 1


def test_the_difficulty_is_the_tier_the_run_played_at(game_env):
    m = game_env.module
    m.archive.clear()
    game_env.region.calendar_enabled = True
    _finish_a_run(game_env, "Calendar Town")
    assert m.archive[0]["difficulty"] == "Standard"


def test_the_archive_is_kept_in_the_browser_and_survives_a_reload(game_env):
    storage = _storage()
    m = game_env.module
    m.archive.clear()
    _finish_a_run(game_env)
    assert json.loads(storage.data["drift_archive_v1"])[0]["name"] == "Harbour Town"
    assert m._load_archive()[0]["token"] == m.archive[0]["token"]


def test_it_keeps_the_latest_twelve_and_drops_damaged_entries(game_env):
    m = game_env.module
    good = {"token": "t", "name": "A", "difficulty": "Gentle", "round": 50, "band": "Managing", "net_positive": 9,
            "roi": 3.0, "spend": {"housing": 10}, "curve": [10, 20, 30]}
    rows = [dict(good, token=f"t{i}") for i in range(15)]
    rows += ["junk", {"token": 5}, dict(good, curve=[]), dict(good, curve=[1, 2, 500]), dict(good, curve="x"), dict(good, token="ok", band="Mythic")]
    cleaned = m._clean_archive(rows)
    assert [e["token"] for e in cleaned] == [f"t{i}" for i in range(4, 15)] + ["ok"]
    assert cleaned[-1]["band"] == "Struggling"  # an unknown band falls back, the entry is still usable
    assert m._clean_archive("junk") == [] and m._clean_archive(None) == []


def test_the_panel_lists_each_run_with_its_figures(game_env):
    m = game_env.module
    m.archive.clear()
    _finish_a_run(game_env)
    game_env.elements["collection-toggle-button"].dispatch("click", None)
    html = game_env.elements["collection-list"].innerHTML
    assert "Region Archive (1 of 12 kept)" in html and "Harbour Town, Gentle" in html
    assert "Services 80%" in html and "Housing 20%" in html and "per fund invested" in html
    assert 'data-act="archive:pick:0"' in html and "Compare on chart" in html


def test_compare_buttons_overlay_up_to_three_runs_and_a_fourth_replaces_the_oldest(game_env):
    m = game_env.module
    m.archive.clear()
    for i in range(4):
        m.archive.append({"token": f"t{i}", "name": f"Run {i}", "difficulty": "Gentle", "round": 50, "band": "Managing",
                          "net_positive": None, "roi": 1.0, "spend": {"housing": 5}, "curve": [10, 20 + i * 10, 30 + i * 10]})
    game_env.elements["collection-toggle-button"].dispatch("click", None)
    click_act(game_env, "collection-list", "archive:pick:0")
    html = game_env.elements["collection-list"].innerHTML
    assert html.count("<polyline") == 1 and "A: Run 0" in html and "Remove from chart" in html
    for i in (1, 2):
        click_act(game_env, "collection-list", f"archive:pick:{i}")
    html = game_env.elements["collection-list"].innerHTML
    assert html.count("<polyline") == 3
    for line in ("archive-line--0", "archive-line--1", "archive-line--2"):
        assert line in html  # three different line styles, not three colours only
    click_act(game_env, "collection-list", "archive:pick:3")
    assert m.archive_selected == ["t1", "t2", "t3"]
    html = game_env.elements["collection-list"].innerHTML
    assert "Run 0" not in html.split("archive-legend")[1]
    click_act(game_env, "collection-list", "archive:pick:3")
    assert game_env.elements["collection-list"].innerHTML.count("<polyline") == 2


def test_a_bad_compare_action_changes_nothing(game_env):
    m = game_env.module
    assert m.archive_action("pick:9") == "" and m.archive_action("pick:x") == "" and m.archive_action("zap:0") == ""
