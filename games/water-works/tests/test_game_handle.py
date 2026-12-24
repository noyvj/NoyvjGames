"""The engine's request actions: moving, buying, shares, undo, the suggestion ladder, difficulty and locking."""

import json

import game
import valleys
from helpers import call, fresh, play


def test_a_fresh_game_shows_the_first_valley_with_nothing_bought():
    view = fresh()
    assert view["valley"]["id"] == "v01" and view["valley"]["stamp"] == 0
    assert [i["id"] for i in view["valley"]["items"]] == ["a", "b", "filter"]
    assert view["totals"]["settled"] == 0 and view["difficulty"] == "normal"
    assert game.get_state() == {}
    assert [c["open"] for c in view["chapters"]] == [True, False, False, False, False]


def test_buying_setting_a_share_and_removing():
    fresh()
    view = call(action="buy", item="a")
    assert view["valley"]["cost"] == 2 and view["valley"]["items"][0]["dial"] == 50
    assert view["valley"]["voices"][0]["years"][0]["reason"].startswith("River water reaches the town, but without a filter")
    view = call(action="buy", item="filter")
    assert view["valley"]["stamp"] == 3 and "Stamp earned: Fair share!" in view["message"] and "Mabel Thorne" in view["message"]
    view = call(action="dial", channel="a", by=-10)
    assert view["valley"]["items"][0]["dial"] == 40 and view["totals"]["tally"] == 3
    view = call(action="remove", item="a")
    assert view["valley"]["cost"] == 2 and view["valley"]["stamp"] == 0 and view["valley"]["best"] == 3, "the stamp stays"


def test_shares_at_one_fork_never_pass_a_hundred():
    fresh()
    call(action="valley", id="v01")
    call(action="buy", item="a")
    view = call(action="buy", item="filter")
    view = call(action="dial", channel="a", value=200)
    assert view["valley"]["items"][0]["dial"] == 100
    view = call(action="dial", channel="a", value=-5)
    assert view["valley"]["items"][0]["dial"] == 0


def test_bad_requests_are_refused_without_changing_anything():
    fresh()
    before = json.dumps(game.get_state())
    for request in ({"action": "buy", "item": "zz"}, {"action": "buy", "item": 4}, {"action": "remove", "item": "a"},
                    {"action": "dial", "channel": "a", "value": 10}, {"action": "valley", "id": "nope"}, {"action": "valley", "id": None},
                    {"action": "step", "by": 7}, {"action": "step", "by": True}, {"action": "year", "year": "wet"}, {"action": "use"},
                    {"action": "undo"}, {"action": "difficulty", "level": "impossible"}):
        assert call(**request)["ok"] is False, request
    assert json.dumps(game.get_state()) == before
    assert call(action="dance")["error"].startswith("unknown action")
    assert json.loads(game.handle("nonsense"))["error"] == "bad request"


def test_the_clerk_will_lend_only_so_far():
    fresh()
    call(action="buy", item="b")
    call(action="buy", item="filter")
    view = call(action="buy", item="a")
    assert view["ok"] is False and "clerk" in view["message"]
    assert view["valley"]["items"][0]["can_buy"] is False


def test_undo_walks_back_and_restart_empties_the_map():
    fresh()
    call(action="buy", item="a")
    call(action="buy", item="filter")
    view = call(action="undo")
    assert [i["bought"] for i in view["valley"]["items"]] == [True, False, False]
    call(action="hint")
    view = call(action="restart")
    assert view["valley"]["cost"] == 0 and view["hint"]["rung"] == 0 and view["valley"]["best"] == 3


def test_the_ladder_goes_nudge_hint_answer_and_the_answer_can_be_used():
    fresh()
    view = call(action="hint")
    assert view["hint"]["rung"] == 1 and view["hint"]["nudge"].startswith("Townsfolk") and not view["hint"]["ghosts"]
    view = call(action="hint")
    assert view["hint"]["hint"].startswith("Buy") and view["hint"]["ghosts"]
    view = call(action="hint")
    assert len(view["hint"]["answer"]) >= 2
    assert call(action="hint")["ok"] is False
    view = call(action="use")
    assert view["valley"]["stamp"] >= 2 and view["totals"]["settled"] == 1
    assert call(action="again")["hint"]["rung"] == 0


def test_following_the_hint_one_step_at_a_time_reaches_common_ground():
    fresh()
    play("v01", "common")
    for valley_id in ("v02", "v03", "v04", "v05", "v06"):
        call(action="valley", id=valley_id)
        for _ in range(2):
            view = call(action="hint")
        for _step in range(12):
            if view["valley"]["stamp"] >= 2:
                break
            item = view["hint"]["ghosts"][0]
            text = view["hint"]["hint"]
            if text.startswith("Set"):
                view = call(action="dial", channel=item, value=int(text.rsplit(" ", 1)[1].rstrip("%.")))
            else:
                view = call(action="remove" if text.startswith("Remove") else "buy", item=item)
        assert view["valley"]["stamp"] >= 2, valley_id


def test_easy_opens_two_steps_and_hard_has_no_answer():
    fresh()
    call(action="difficulty", level="easy")
    assert call(action="hint")["hint"]["rung"] == 2
    fresh()
    call(action="difficulty", level="hard")
    call(action="hint")
    view = call(action="hint")
    assert view["hint"]["rung"] == 2 and view["hint"]["limit"] == 2
    assert call(action="hint")["ok"] is False and call(action="use")["ok"] is False
    call(action="difficulty", level="normal")


def test_once_common_ground_is_held_the_ladder_aims_at_fair_share():
    fresh()
    valley = next(v for v in valleys.ALL if v["common"] != v["fair"] and v["chapter"] == 0)
    view = play(valley["id"], "common")
    call(action="hint")
    view = call(action="hint")
    assert view["hint"]["reaches"] == "Fair share"


def test_chapters_open_at_five_settled_and_locked_ones_refuse():
    fresh()
    assert call(action="valley", id="v08")["ok"] is False
    for valley_id in valleys.ORDER[:4]:
        view = play(valley_id)
    assert not view["chapters"][1]["open"] and "4 so far" in view["chapters"][1]["lock"]
    view = play("v05")
    assert view["chapters"][1]["open"] and "The Orchard Plain is now open." in view["said"]
    assert call(action="valley", id="v08")["valley"]["id"] == "v08"


def test_next_and_step_only_visit_open_valleys():
    fresh()
    assert call(action="step", by=-1)["valley"]["id"] == "v07"
    assert call(action="next")["valley"]["id"] == "v01"
    assert call(action="step", by=1)["valley"]["id"] == "v02"
    play("v02")
    assert call(action="next")["valley"]["id"] == "v03"


def test_the_year_switch_changes_the_picture_not_the_save():
    fresh()
    call(action="buy", item="a")
    before = json.dumps(game.get_state())
    view = call(action="year", year="dry")
    assert view["valley"]["year"] == "dry" and "dry year" in view["spoken"]
    assert json.dumps(game.get_state()) == before
    assert call(action="valley", id="v02")["valley"]["year"] == "normal"
