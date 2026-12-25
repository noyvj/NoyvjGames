"""The engine through `handle`: playing, rewinding, the shared reservoir, Compare, cards, difficulty and the hint ladder."""

import json

import game
from helpers import call, fresh, play
from story import STORIES, THREADS


def test_a_fresh_game_saves_as_nothing():
    fresh()
    assert game.get_state() == {}


def test_a_whole_week_can_be_played_and_rewound():
    fresh()
    view = play("ilse")
    assert view["thread"]["ending"]["title"] and view["totals"]["scenes"] == 14 and view["totals"]["endings"] == 1
    assert view["totals"]["versions"] == 10 and len(view["thread"]["log"]) == 14
    assert not call("pick", i=0)["ok"]
    back = call("rewind", to=2)
    assert back["thread"]["answered"] == 2 and back["thread"]["day"] == 2
    assert back["totals"]["scenes"] == 14 and back["totals"]["endings"] == 1, "collected things never roll back"
    assert back["totals"]["rewinds"] == 1 and not call("rewind", to=2)["ok"]


def test_one_thread_changes_what_another_is_told_but_never_what_is_open():
    fresh()
    calm = call("thread", id="ilse")
    for i in (0, 0, 0, 0):
        calm = call("pick", i=i)
    dry_open = [c["i"] for c in calm["thread"]["choices"] if c["open"]]
    assert calm["gauge"]["level"] == "high"
    call("thread", id="dev")
    for i in (0, 1, 2, 1, 2, 1):
        assert call("pick", i=i)["ok"]
    after = call("thread", id="ilse")
    assert after["gauge"]["value"] < calm["gauge"]["value"]
    assert [c["i"] for c in after["thread"]["choices"] if c["open"]] == dry_open


def test_compare_needs_two_sides_and_shows_only_what_was_played():
    fresh()
    call("pick", i=0)
    assert not call("compare", event="reservoir-report")["ok"]
    call("thread", id="dev")
    view = call("compare", event="reservoir-report")
    assert view["ok"] and view["totals"]["compared"] == 1
    row = view["compare"][0]
    assert [s["seen"] for s in row["sides"]] == [True, True, False]
    assert row["sides"][2]["news"] == "" and row["sides"][2]["told"] == []
    assert row["sides"][0]["told"] != row["sides"][1]["told"]


def test_the_week_map_goes_back_to_a_day_but_not_ahead():
    fresh()
    for _ in range(6):
        call("pick", i=0)
    view = call("day", thread="ilse", day=2)
    assert view["thread"]["answered"] == 2 and view["thread"]["day"] == 2
    ahead = call("day", thread="ilse", day=7)
    assert ahead["thread"]["answered"] == 2 and "forward" in ahead["message"]
    assert not call("day", thread="council", day=7)["ok"]


def test_cards_are_read_once_and_stay_read():
    fresh()
    view = call("pick", i=0)
    card = view["thread"]["log"][0]["card"]
    assert not card["read"]
    view = call("card", id=card["id"])
    assert view["thread"]["log"][0]["card"]["read"] and view["cards"]["read"] == 1
    assert call("card", id=card["id"])["cards"]["read"] == 1
    assert not call("card", id="nonsense")["ok"]


def test_difficulty_changes_only_what_is_shown():
    shown = {}
    for level in ("easy", "normal", "hard"):
        fresh(level)
        call("pick", i=0)
        call("pick", i=0)
        call("pick", i=0)
        view = call("open")
        shown[level] = view
    assert shown["easy"]["thread"]["choices"][0]["effect"] and not shown["normal"]["thread"]["choices"][0]["effect"]
    assert shown["hard"]["stats"] is None and shown["hard"]["gauge"]["value"] is None
    assert shown["normal"]["thread"]["log"][0]["changes"] and not shown["hard"]["thread"]["log"][0]["changes"]
    assert len(shown["normal"]["thread"]["choices"]) == 3 and not shown["normal"]["thread"]["choices"][2]["open"]
    assert shown["normal"]["thread"]["choices"][2]["why"] and len(shown["hard"]["thread"]["choices"]) == 2
    fresh("normal")


def test_the_hint_ladder_leads_to_every_ending_from_an_empty_game():
    fresh()
    for count in range(1, 13):
        for _ in range(3):
            view = call("hint")
        assert view["hint"]["rung"] == 3 and view["hint"]["answer"], count
        if view["hint"]["can_take"]:
            view = call("take")
            for _ in range(3):
                if view["hint"]["mark"] is None:
                    view = call("hint")
        assert view["hint"]["mark"] is not None, count
        view = call("pick", i=view["hint"]["mark"])
        assert view["ok"] and view["totals"]["endings"] == count
    for _ in range(3):
        view = call("hint")
    assert "Every ending" in view["hint"]["nudge"] and not view["hint"]["answer"]


def test_taking_the_answer_needs_the_third_rung():
    fresh()
    assert not call("take")["ok"]
    call("hint")
    assert not call("take")["ok"]


def test_bad_requests_are_refused():
    fresh()
    for request in ({"action": "thread", "id": "nobody"}, {"action": "pick", "i": 9}, {"action": "pick", "i": True},
                    {"action": "rewind", "to": 0}, {"action": "day", "thread": "ilse", "day": 9}, {"action": "difficulty", "level": "x"}):
        assert not json.loads(game.handle(json.dumps(request)))["ok"], request
    assert "error" in json.loads(game.handle("nonsense")) and "error" in json.loads(game.handle('{"action": "fly"}'))


def test_the_council_is_open_from_the_start_and_echoes_the_other_threads():
    fresh()
    empty = call("thread", id="council")
    assert empty["thread"]["choices"]
    fresh()
    play("ilse")
    view = play("council")
    words = " ".join(line[1] for entry in view["thread"]["log"] for line in entry["lines"])
    assert "I owe the levy" in words and "We already share a well" in words
    assert len(view["thread"]["log"]) == 8 and STORIES["council"]["endings"][view["thread"]["ending"]["id"]]
    assert set(THREADS) == set(t["id"] for t in view["tabs"])


def test_the_resume_note_says_where_you_are():
    fresh()
    assert game.resume_note() == ""
    call("pick", i=0)
    call("pick", i=0)
    assert game.resume_note() == "Ilse's week, day 2"
    play("council")
    assert game.resume_note().startswith("The Council, finished: ")
