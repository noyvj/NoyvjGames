"""Points of view, the Materials Book, the hint ladder and the three goals."""

import json

import pytest

import briefs
import check
import extras
import game
import materials
import rules


@pytest.fixture(autouse=True)
def fresh():
    game.game.__init__()
    yield
    game.game.__init__()


def send(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def test_there_are_forty_percent_more_than_enough_notes_and_each_has_a_real_source():
    assert len(extras.ALL_NOTES) >= 20
    for b in briefs.ALL:
        for v in briefs.views_of(b):
            assert v["source"].startswith("wp_") and v["source"] in materials.SOURCES


def test_a_note_is_hidden_until_heard_and_counted_once():
    out = send("open")
    assert out["brief"]["notes"][0]["says"] == "" and out["totals"]["notes"] == 0
    out = send("note", index=0)
    assert out["brief"]["notes"][0]["says"] and out["totals"]["notes"] == 1
    assert send("note", index=0)["totals"]["notes"] == 1
    assert not send("note", index=9)["ok"] and not send("note", index="0")["ok"] and not send("note", index=True)["ok"]


def test_the_ladder_goes_one_rung_at_a_time():
    assert not send("useanswer")["ok"]
    out = send("hint")
    assert [h["label"] for h in out["brief"]["hints"]] == ["Nudge"]
    assert not any(c["greyed"] for c in out["shelf"])
    out = send("hint")
    first = briefs.BY_ID["t1"]["parts"][0]["need"][0]
    for card in out["shelf"]:
        assert card["greyed"] == (not rules.passes(card["id"], first))
    assert not send("useanswer")["ok"]
    out = send("hint")
    assert len(out["brief"]["hints"]) == 3 and not send("hint")["ok"]
    send("useanswer")
    assert send("check")["verdict"]["cleared"]


@pytest.mark.parametrize("bid", [b["id"] for b in briefs.ALL])
def test_the_answer_rung_works_on_every_brief_and_never_greys_the_answer(bid):
    send("brief", id=bid)
    send("hint")
    for part in briefs.BY_ID[bid]["parts"]:
        send("part", id=part["id"])
        out = send("part", id=part["id"])
        if out["brief"]["hint_level"] < 2:
            out = send("hint")
        answer = briefs.BY_ID[bid]["answer"][part["id"]]
        assert not next(c for c in out["shelf"] if c["id"] == answer)["greyed"]
    send("hint")
    send("useanswer")
    assert send("check")["verdict"]["cleared"]


def test_the_book_collects_only_materials_from_working_picks():
    send("put", material="cork")
    assert not send("check")["verdict"]["cleared"]
    assert not any(m["known"] for m in send("open")["book"])
    send("put", material="tungsten")
    out = send("check")
    entry = next(m for m in out["book"] if m["id"] == "tungsten")
    assert entry["known"] and entry["fact"] and entry["url"].startswith("https://")
    assert next(m for m in out["book"] if m["id"] == "cork")["fact"] == ""


def test_the_stored_answers_between_them_use_every_material_so_the_book_can_be_filled():
    assert briefs.TOTAL == 40
    assert {m for b in briefs.ALL for m in b["answer"].values()} == set(materials.IDS)


def test_there_are_plenty_of_two_part_briefs_in_the_last_chapter():
    assert sum(1 for b in briefs.CHAPTERS[4]["briefs"] if briefs.is_pair(b)) >= 5


def test_three_goals_move_and_never_point_at_a_finished_chapter():
    assert [g["have"] for g in send("open")["goals"]] == [0, 0, 0]
    for b in briefs.CHAPTERS[0]["briefs"]:
        send("brief", id=b["id"])
        for pid, mid in b["answer"].items():
            send("put", part=pid, material=mid)
        send("check")
    goals = send("open")["goals"]
    assert goals[0]["text"] == "Clear the %s briefs" % briefs.CHAPTERS[1]["name"] and goals[0]["have"] == 0
    assert goals[1]["need"] == 15 and len(goals) == 3


def test_notes_and_hints_are_saved_and_checked_on_the_way_back():
    send("note", index=1)
    send("hint")
    saved = game.get_state()
    assert saved["notes"] == ["t1:1"] and saved["hints"] == {"t1": 1}
    game.game.__init__()
    game.load_state(saved)
    assert game.get_state() == saved
    game.load_state({"notes": ["t1:9", 4, "t1:0"], "hints": {"t1": 9, "zz": 2, "t2": "x"}})
    assert game.game.notes == ["t1:0"] and game.game.hints == {"t1": 3}
