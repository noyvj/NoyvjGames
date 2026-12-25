"""The actions the page sends: looking, noting, answering, suggestions, difficulty."""

import json

import cases
import game
from helpers import call, picks, solve, start


def test_a_fresh_game_saves_as_nothing():
    view = start()
    assert game.get_state() == {}
    assert view["case"]["id"] == "c1n1" and view["cam"] == 0 and view["screen"]["n"] == 0 and view["result"] is None
    assert len(view["cameras"]) == 8 and len(view["chapters"]) == 6 and len(view["times"]) == 12


def test_watching_counts_each_camera_once_and_the_screen_follows_the_frame():
    start()
    call({"action": "watch", "n": 3})
    view = call({"action": "watch", "n": 3})
    assert view["totals"]["looks"] == 1 and view["screen"]["n"] == 3 and view["screen"]["shots"]
    assert call({"action": "frame", "t": 12})["screen"]["words"].startswith("Camera 3, Back hall, 06:00.")
    assert call({"action": "frame_step", "by": 1})["frame"] == 1
    assert call({"action": "frame_step", "by": -1})["frame"] == 12
    assert call({"action": "watch", "n": 9})["ok"] is False
    assert call({"action": "frame", "t": 0})["ok"] is False
    assert json.loads(game.handle("[1]"))["error"] and json.loads(game.handle("nope"))["error"]
    assert json.loads(game.handle('{"action": "nope"}'))["error"]


def test_notes_cycle_and_a_note_from_the_picture_is_seen():
    start()
    mark = {"action": "mark", "who": "oskar", "t": 2, "room": "coat"}
    assert [call(mark)["marks"].get("oskar|2|coat", 0) for _ in range(4)] == [1, 2, 3, 0]
    assert call({"action": "mark", "who": "nobody", "t": 2, "room": "coat"})["ok"] is False
    case = cases.get("c1n1")
    who = case.actors[0]
    true = case.paths[who][0]
    camera = case.camera_on(true, 1, range(1, 9))
    if camera:
        call({"action": "watch", "n": camera})
        assert call({"action": "note", "who": who})["marks"]["%s|1|%s" % (who, true)] == 1
    assert call({"action": "clear_notes"})["marks"] == {}


def test_a_wrong_note_is_outlined_only_against_footage_that_was_watched():
    start()
    case = cases.get("c2n1")
    who = "haru"
    call({"action": "case", "id": "c2n1"})
    t = next(t for t in range(1, 13) if case.camera_on(case.paths[who][t - 1], t, (8,)))
    wrong = "cage" if case.paths[who][t - 1] != "cage" else "office"
    view = call({"action": "mark", "who": who, "t": t, "room": wrong, "mark": 1})
    assert view["against"] == {}
    view = call({"action": "watch", "n": 8})
    assert "Camera 8" in view["against"]["%s|%d|%s" % (who, t, wrong)]
    right = case.paths[who][t - 1]
    view = call({"action": "mark", "who": who, "t": t, "room": right, "mark": 2})
    assert "%s|%d|%s" % (who, t, right) in view["against"]


def test_seals_follow_the_number_of_wrong_answers_and_never_block():
    start()
    call({"action": "case", "id": "c1n1"})
    bad = [{"cause": "bea", "k": 2}]
    view = call({"action": "answer", "picks": bad})
    assert view["ok"] is False and view["feedback"] and view["wrongs"] == 1 and view["result"] is None
    assert call({"action": "answer", "picks": []})["wrongs"] == 1
    assert call({"action": "answer", "picks": picks("c1n1")})["result"]["seal"] == "Steady"
    assert call({"action": "answer", "picks": picks("c1n1")})["ok"] is False
    call({"action": "fresh"})
    for _ in range(3):
        call({"action": "answer", "picks": bad})
    result = call({"action": "answer", "picks": picks("c1n1")})["result"]
    assert result["seal"] == "Rough" and result["best"] == "Steady"
    call({"action": "fresh"})
    result = call({"action": "answer", "picks": picks("c1n1")})["result"]
    assert result["seal"] == "Clean" and result["best"] == "Clean"


def test_the_right_camera_mark_needs_cameras_that_really_settle_it():
    start()
    assert solve("c2n1")["result"]["few"]
    assert not solve("c2n2", cameras=False)["result"]["few"]
    start()
    call({"action": "case", "id": "c2n1"})
    for n in range(1, 9):
        call({"action": "watch", "n": n})
    assert not call({"action": "answer", "picks": picks("c2n1")})["result"]["few"]


def test_suggestions_come_in_three_steps_and_fill_the_true_answer():
    start()
    call({"action": "case", "id": "c6n1"})
    first = call({"action": "hint"})["hint"]
    assert first["nudge"] and not first["hint"] and not first["answer"]
    second = call({"action": "hint"})["hint"]
    assert "camera" in second["hint"].lower() and not second["answer"]
    third = call({"action": "hint"})["hint"]
    assert third["answer"].startswith("It was ") and third["fill"] == picks("c6n1") and third["route"]
    assert call({"action": "hint"})["ok"] is False
    assert call({"action": "answer", "picks": third["fill"]})["result"]["seal"] == "Clean"


def test_difficulty_changes_only_the_help_shown():
    start()
    call({"action": "case", "id": "c2n1"})
    easy = call({"action": "difficulty", "level": "easy"})
    assert "changed after" in easy["case"]["window"] and any(c["note"] for c in easy["cameras"])
    normal = call({"action": "difficulty", "level": "normal"})
    assert normal["case"]["window"] == "" and any(c["note"] for c in normal["cameras"])
    hard = call({"action": "difficulty", "level": "hard"})
    assert not any(c["note"] for c in hard["cameras"])
    wrong = [{"cause": "ivo", "k": picks("c2n1")[0]["k"] - 1}]
    assert call({"action": "answer", "picks": wrong})["feedback"].startswith("Frame ")
    call({"action": "difficulty", "level": "normal"})
    assert "difficulty" not in json.dumps(game.get_state())


def test_every_case_opens_draws_every_camera_and_frame_and_can_be_closed():
    start()
    for case_id in cases.ORDER:
        call({"action": "case", "id": case_id})
        for n in range(1, 9):
            call({"action": "watch", "n": n})
            call({"action": "frame", "t": n + 4})
        assert solve(case_id)["result"]["seal"] == "Clean", case_id
    view = call({"action": "next"})
    assert view["totals"]["closed"] == 36 and view["totals"]["notes"] == 40 and len(view["nightbook"]) == 40


def test_every_wrong_single_answer_is_explained_by_a_frame_or_the_sheet():
    start()
    for case_id in cases.ORDER:
        case = cases.get(case_id)
        call({"action": "case", "id": case_id})
        truth = picks(case_id)
        for who in case.causes:
            for k in range(1, 13):
                guess = [dict(truth[0], cause=who, k=k)] + truth[1:]
                if guess == truth:
                    continue
                call({"action": "fresh"})
                text = call({"action": "answer", "picks": guess})["feedback"]
                assert text and "not what the other views" not in text and "could be argued" not in text, (case_id, who, k, text)


def test_the_resume_note_names_the_open_case():
    start()
    assert game.resume_note() == ""
    call({"action": "case", "id": "c2n1"})
    assert game.resume_note() == "Case 2.1: The Dock Door" and len(game.resume_note()) <= 80
