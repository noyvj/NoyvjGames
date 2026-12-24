"""The Clause Drawer, the three-rung hint ladder and the goals strip."""

import achievements
import drawer
import game
import slips
from helpers import call, file, new_game


def test_twenty_clauses_and_every_one_is_used_by_some_model_answer():
    assert drawer.TOTAL == 20 and len(set(drawer.NAMES)) == 20
    used = set()
    for slip in slips.ALL:
        used.update(drawer.used(slip["ref"]))
    missing = set(drawer.NAMES) - used
    assert not (missing - {"JOIN", "GROUP BY", "HAVING", "IS NULL", "IN"}), missing      # shelves 5 and 6 bring the rest


def test_clauses_are_read_from_words_not_from_quoted_text():
    assert drawer.used("SELECT name FROM crew WHERE name LIKE 'order by limit'") == ["SELECT", "FROM", "WHERE", "LIKE"]
    assert drawer.used("select count(*) from crew group  by deck having count(*) > 1 order by deck desc") == [
        "SELECT", "FROM", "ORDER BY", "DESC", "COUNT", "GROUP BY", "HAVING"]
    assert drawer.used("SELECT 1 FROM t WHERE a IS NOT NULL -- or join") == ["SELECT", "FROM", "WHERE", "IS NULL"]
    assert drawer.used("SELECT max FROM t") == ["SELECT", "FROM"] and drawer.used("SELECT 'x") == []


def test_clauses_are_collected_by_a_search_that_returns_a_table():
    new_game()
    view = call("search", text="SELECT name FROM crew WHERE deck = 1 ORDER BY name")
    assert [c["name"] for c in view["drawer"] if c["known"]] == ["SELECT", "FROM", "WHERE", "ORDER BY"]
    assert "New in the Clause Drawer" in view["verdict"]["note"]
    view = call("search", text="SELECT name FROM nowhere LIMIT 2")
    assert view["totals"]["clauses"] == 4
    call("slip", id="desk")
    view = call("search", text="SELECT DISTINCT deck FROM crew")
    assert view["totals"]["clauses"] == 5 and view["verdict"]["kind"] == "free"


def test_the_ladder_opens_one_rung_at_a_time_and_the_answer_can_be_used():
    new_game()
    view = call("slip", id="c2s3")
    assert view["hint"] == {"shown": True, "rung": 0, "can_ask": True, "can_use": False, "nudge": "", "hint": "", "answer": ""}
    assert not call("use")["ok"]
    view = call("hint")
    assert "crew" in view["hint"]["nudge"] and not view["hint"]["hint"]
    assert "AND" in call("hint")["hint"]["hint"]
    view = call("hint")
    assert view["hint"]["answer"] == slips.BY_ID["c2s3"]["ref"] and view["hint"]["can_use"] and not view["hint"]["can_ask"]
    assert not call("hint")["ok"]
    view = call("use")
    assert view["editor"] == slips.BY_ID["c2s3"]["ref"] and view["result"] is None          # putting it there runs nothing
    view = call("search", text=view["editor"])
    assert view["verdict"]["kind"] == "filed" and "c2s3" in game.game.record["filed"]      # filing still counts
    for key in ("clean", "unaided", "tidy"):
        assert "c2s3" not in game.game.record[key], key
    assert "second_opinion" in game.get_state()["achievements_earned"]


def test_the_free_desk_has_no_hints():
    new_game()
    view = call("slip", id="desk")
    assert view["slip"] is None and not view["hint"]["shown"] and not call("hint")["ok"]


def test_three_goals_in_view_and_they_move_on():
    view = new_game()
    assert [g["id"] for g in view["goals"]] == ["first_slip", "ten_slips", "shelf_done"]
    view = file("c1s1")
    assert [g["id"] for g in view["goals"]] == ["ten_slips", "shelf_done", "full_archive"]
    assert view["goals"][0]["have"] == 1 and view["goals"][0]["need"] == 10
    assert len(achievements.goals({})) == 3
