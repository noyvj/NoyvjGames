"""The Field Guide (three pages per kind, opened by spotting it) and the three-goals queue."""

import cases
import fieldguide
import kinds
from play import do, fresh, solve


def test_every_kind_has_three_pages_with_a_dated_source():
    pages = fieldguide.view(set(kinds.IDS))
    assert [p["id"] for p in pages] == list(kinds.IDS)
    for entry in pages:
        assert [p["title"] for p in entry["pages"]] == ["What it is", "How to spot it", "In the real world"]
        what, spot, real = entry["pages"]
        assert what["text"] and spot["text"] and spot["picture"] and spot["picture_words"] and set(spot["picture"]) <= set("aoxsqdk")
        for source in real["sources"]:
            assert source["url"].startswith("https://en.wikipedia.org/wiki/") and source["date_read"] == fieldguide.DATE_READ
            assert source["api"].startswith("https://en.wikipedia.org/api/rest_v1/page/summary/")


def test_pages_stay_shut_until_the_kind_is_spotted():
    fresh()
    assert all(not g["found"] and g["pages"] == [] for g in do("open")["guide"])
    first = cases.MISTAKES[0]
    view = solve(first["id"])
    opened = [g["id"] for g in view["guide"] if g["found"]]
    assert opened == [first["kind"]]


def test_the_three_goals_on_show_are_unfinished_and_move_on():
    fresh()
    goals = do("open")["goals"]
    assert [g["done"] for g in goals[:3]] == [False, False, False]
    assert goals[0]["id"] == "first_check"
    view = solve(cases.ORDER[0])
    assert view["goals"][0]["id"] != "first_check" and view["goals"][-1]["id"] == "first_check"
    assert all(g["current"] <= g["target"] for g in view["goals"])
