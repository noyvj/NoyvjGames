"""The history of computing and space race sets: the evidence rule, the accounts told from several countries and the
optional `nation` and `written_text` passage fields that show them side by side."""
import copy
from pathlib import Path

import pytest

import core
from setdata import load_set, read_set_files, validate

GAME_DIR = Path(__file__).resolve().parent.parent
SETS_DIR = GAME_DIR / "sets"


@pytest.fixture(scope="module")
def space():
    return load_set(SETS_DIR / "space-race")


@pytest.mark.parametrize("set_id", ["history-of-computing", "space-race"])
def test_the_new_sets_are_drafts_whose_sources_carry_the_day_they_were_read(set_id):
    files = read_set_files(SETS_DIR / set_id)
    assert validate(files) == []
    assert files["meta"]["status"] == "draft"
    assert {s["read"] for s in files["sources"].values()} == {"2026-12-27"}
    for claim in files["claims"]:
        urls = {files["sources"][r["source"]]["url"] for r in claim["sources"]}
        assert len(urls) >= 3, claim["id"]
    assert set_id in core.SET_ORDER


def test_every_account_is_told_from_at_least_three_places(space):
    assert [a["id"] for a in space.accounts] == ["a-sputnik", "a-gagarin", "a-apollo"]
    for a in space.accounts:
        assert len({p["nation"] for p in a["passages"]}) == 3, a["id"]
        assert {p["kind"] for p in a["passages"]} == {"primary", "secondary"}


def test_the_account_view_and_the_reveal_name_where_each_passage_speaks_from(g, space):
    g._prog("space-race")["learned"].update(space.event_ids("event"))
    g.handle_dict({"action": "choose_set", "set": "space-race"})
    view = g.handle_dict({"action": "mode", "mode": "account"})["view"]["account"]
    assert sorted(p["nation"] for p in view["passages"]) == ["Soviet Union", "United Kingdom", "United States"]
    done = g.handle_dict({"action": "account_show"})["view"]["account"]
    assert all(p["nation"] for p in done["result"]["passages"])


def test_an_undated_passage_can_carry_a_rough_date(space):
    parkes = space.passage("a-apollo", "parkes")
    assert parkes["written"] is None and parkes["written_text"] == "October 2000"


@pytest.mark.parametrize("key,value", [("nation", ""), ("nation", "x" * 41), ("written_text", 2000)])
def test_a_bad_nation_or_rough_date_is_refused(key, value):
    files = copy.deepcopy(read_set_files(SETS_DIR / "space-race"))
    files["accounts"]["accounts"][0]["passages"][0][key] = value
    assert any(p.startswith("E_ACCOUNT_TEXT") for p in validate(files))


def test_the_page_lays_accounts_from_several_countries_side_by_side():
    script = (GAME_DIR / "app-3-modes.js").read_text(encoding="utf-8")
    assert '"by-nation"' in script and "Told from: " in script
    assert ".passages.by-nation" in (GAME_DIR / "style.css").read_text(encoding="utf-8")
