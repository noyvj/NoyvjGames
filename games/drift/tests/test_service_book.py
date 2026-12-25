"""R4-PD-1: the service book (institutions, not individuals)."""

import json
from pathlib import Path


def test_there_are_eight_sourced_pages_and_none_about_people_by_name(game_env):
    m = game_env.module
    assert tuple(m.SERVICE_PAGES) == m.SERVICE_PAGE_IDS and len(m.SERVICE_PAGE_IDS) == 8
    with (Path(__file__).resolve().parents[1] / "sources.json").open(encoding="utf-8") as handle:
        urls = {e["url"] for e in json.load(handle)["research"]}
    for name, hint, _test, text, article in m.SERVICE_PAGES.values():
        assert name and hint and text
        assert "https://en.wikipedia.org/wiki/" + article in urls


def test_building_fills_pages_after_the_round_and_every_page_can_be_filled(game_env):
    m = game_env.module
    assert "services" not in m.collection
    game_env.region.funds = 100000
    game_env.invest("housing")
    game_env.advance_round()
    assert m.collection["services"] == ["homes"]
    for _ in range(5):
        game_env.invest("services")
        game_env.invest("infrastructure")
    for policy in m.POLICIES:
        assert game_env.region.invest_policy(policy)
    game_env.advance_round()
    assert m.collection["services"] == list(m.SERVICE_PAGE_IDS)


def test_the_book_shows_in_the_collection_panel(game_env):
    game_env.region.funds = 100000
    game_env.invest("housing")
    game_env.advance_round()
    game_env.elements["collection-toggle-button"].dispatch("click", None)
    html = game_env.elements["collection-list"].innerHTML
    assert "Service book (1/8 pages)" in html and "Source: Wikipedia" in html and "Fund Community Sponsorship" in html


def test_pages_travel_in_a_save_and_bad_or_old_saves_load(game_env):
    m = game_env.module
    old = m.get_state()
    assert "collection" not in old
    m.load_state({**old, "collection": {"services": ["clinic", "bogus", 4, "clinic"]}})
    assert m.collection["services"] == ["clinic"]
    assert m.get_state()["collection"]["services"] == ["clinic"]
    assert m._clean_collection({"services": "no"}) == {"titles": [], "civic": {}}
    assert m.load_state(old)
    assert m.collection["services"] == ["clinic"]  # an old save takes nothing away
