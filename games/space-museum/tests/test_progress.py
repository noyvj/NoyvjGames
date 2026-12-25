"""Finds, signs, goals, the floor plan, the suggestion ladder and whole-museum completion with no other progress."""

import game
import progress
import rooms
from helpers import call, fresh


def complete(job_id):
    """Meet one job the way a player on the answer step would."""
    room_id = job_id.split(".")[0]
    call({"action": "room", "id": room_id})
    for _ in range(3):
        call({"action": "hint"})
    view = call({"action": "use"})
    assert view["ok"], (job_id, view["message"])
    return view


def test_every_room_and_arrangement_can_be_finished_and_earns_all_forty_finds():
    view = fresh()
    for room_id in rooms.ORDER:
        for _ in rooms.KINDS:
            call({"action": "room", "id": room_id})
            if call({"action": "open"})["hint"]["job"]:
                view = complete(call({"action": "open"})["hint"]["job"])
    assert view["totals"]["lit"] == 12 and view["totals"]["arranged"] == 24 and view["totals"]["finds"] == 36
    for room_id in rooms.ORDER:
        call({"action": "room", "id": room_id})
        view = call({"action": "sign", "first": "Quiet", "second": "Corner"})
    assert view["totals"]["finds"] == 40 and view["totals"]["percent"] == 100 and view["goals"] == []
    assert len(view["objects"]) == 64


def test_each_third_sign_brings_a_find_and_says_so():
    fresh()
    messages = []
    for room_id in rooms.ORDER[:3]:
        call({"action": "room", "id": room_id})
        messages.append(call({"action": "sign", "first": "Small", "second": "Watch"})["message"])
    assert "A find has arrived" in messages[-1] and "A find" not in messages[0]
    assert call({"action": "sign", "first": "Small", "second": "Watch"})["ok"] is False
    assert call({"action": "sign", "first": "Nope", "second": "Watch"})["ok"] is False


def test_the_ladder_nudges_then_names_objects_then_shows_an_answer():
    fresh()
    assert call({"action": "use"})["ok"] is False
    view = call({"action": "hint"})
    assert view["hint"]["rung"] == 1 and view["hint"]["nudge"] and not view["hint"]["hint"]
    view = call({"action": "hint"})
    assert view["hint"]["hint"].startswith("Try ") and not view["hint"]["answer"]
    view = call({"action": "hint"})
    assert len(view["hint"]["answer"]) == 4 and "ghost" in view["room"]["svg"]
    assert call({"action": "hint"})["ok"] is False
    assert call({"action": "again"})["hint"]["rung"] == 0


def test_easy_opens_two_steps_and_marks_helpful_objects_and_hard_keeps_the_ladder():
    fresh()
    view = call({"action": "difficulty", "level": "easy"})
    assert any(o["helps"] for o in view["objects"])
    assert call({"action": "hint"})["hint"]["rung"] == 2
    view = call({"action": "difficulty", "level": "hard"})
    assert not any(o["helps"] for o in view["objects"])


def test_goals_are_three_unmet_jobs_with_the_current_room_first():
    view = fresh()
    assert len(view["goals"]) == 3 and view["goals"][0]["id"] == "r01.b"
    view = call({"action": "room", "id": "r05"})
    assert view["goals"][0]["id"] == "r05.b"


def test_a_room_can_be_recoloured_once_lit_and_cards_go_on_cases():
    fresh()
    assert call({"action": "look", "value": 1})["ok"] is False
    complete("r01.b")
    assert call({"action": "look", "value": 2})["room"]["look"] == 2
    assert call({"action": "card", "slot": "1", "word": "Kept"})["ok"] is False, "the Atrium has no case"
    call({"action": "room", "id": "r05"})
    view = call({"action": "card", "slot": "5", "word": "Kept"})
    assert view["room"]["cases"][0]["word"] == "Kept"
    saved = game.get_state()
    game.load_state(saved)
    assert game.get_state() == saved


def test_percent_counts_rooms_arrangements_and_finds_only():
    assert progress.PERCENT_PARTS == 12 + 24 + 40
    assert fresh()["totals"]["percent"] == 0
