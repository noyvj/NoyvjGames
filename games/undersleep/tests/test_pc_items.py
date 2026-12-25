"""The Desktop-view items (TODO-NEXT UNPC): the engine side of each."""

import json

import game
from world import S


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def fresh():
    call(action="reset")
    return call(action="clear_plan")


def test_the_strip_draws_each_block_once_and_splits_one_that_passes_midnight():
    fresh()
    call(action="add", kind="sleep", start=1380, length=480)
    strip = call(action="add", kind="meal", start=720)["strip"]
    assert strip.count('data-i="0"') == 1 and strip.count('data-i="1"') == 1
    group = strip.split('data-i="0"')[1].split("</g>")[0]
    assert group.count("<rect") >= 4          # two pieces, each with its pattern
    assert 'id="st-waves"' in strip and 'id="us-waves"' not in strip


def test_the_hover_card_is_only_worked_out_when_asked_and_hides_hints_on_hard():
    fresh()
    call(action="add", kind="work", start=600, length=240)
    call(action="add", kind="meal", start=855)
    assert call(action="open")["cards"] == {}
    card = call(action="open", want=["cards"])["cards"]["600"]
    assert card["fit"].startswith("Fit for this hour")
    assert any(e.startswith("Output +") for e in card["effects"])
    assert "Meal" in card["neighbours"][1] and "15 min later" in card["neighbours"][1]
    hard = call(action="open", want=["cards"], level="hard")["cards"]["600"]
    assert hard["fit"] == "" and hard["effects"] == [] and hard["neighbours"]


def test_duplicate_starts_a_weekly_routine_that_turns_over_with_the_days():
    fresh()
    call(action="add", kind="walk", start=480)
    assert "weekday" in call(action="duplicate", i=0)["message"]
    call(action="add", kind="meal", start=720)          # only today's ring gets this one
    out = call(action="run")
    if out["pending"]:
        out = call(action="choose", i=0)
    assert [r["kind"] for r in out["blocks"]] == ["walk"]
    saved = game.get_state()
    call(action="reset")
    game.load_state(json.loads(json.dumps(saved)))
    assert S["runs"]["days:you"]["week"]["0"] == [["walk", 480, 30], ["meal", 720, 45]]


def test_a_locked_block_stays_put_until_unlocked():
    fresh()
    call(action="add", kind="work", start=600, length=240)
    call(action="lock", i=0)
    assert not call(action="nudge", i=0, by=1)["ok"] and not call(action="remove", i=0)["ok"]
    assert not call(action="split", i=0)["ok"]
    out = call(action="template", id="gentle")
    assert any(r["time"] == "10:00 to 14:00" and r["pinned"] for r in out["blocks"])
    assert [r["time"] for r in call(action="clear_plan")["blocks"]] == ["10:00 to 14:00"]
    for _ in range(3):
        call(action="hint")
    call(action="apply_hint")
    assert S["runs"]["days:you"]["plan"][0] == ["work", 600, 240]
    saved = game.get_state()
    call(action="reset")
    game.load_state(json.loads(json.dumps(saved)))
    assert call(action="lock", i=0)["message"] == "Work is unlocked."
    assert call(action="nudge", i=0, by=1)["ok"]


def test_split_makes_two_blocks_that_cover_the_same_time():
    fresh()
    call(action="add", kind="work", start=600, length=255)
    out = call(action="split", i=0)
    assert [r["time"] for r in out["blocks"]] == ["10:00 to 12:00", "12:00 to 14:15"]
    call(action="add", kind="meal", start=900, length=15)
    assert not call(action="split", i=2)["ok"]


def test_the_week_view_pastes_blocks_between_days_and_can_be_turned_off():
    fresh()
    call(action="add", kind="walk", start=480)
    week = call(action="open", want=["week"])["week"]
    assert not week["routine"] and len(week["days"]) == 7 and week["days"][0]["today"]
    block = week["days"][0]["blocks"][0]["block"]
    assert not call(action="week_paste", day=2, blocks=[block])["ok"]      # without a routine the day already carries it
    out = call(action="week_paste", day=2, blocks=[["meal", 480, 45], ["nope", 0, 0]], want=["week"])
    assert out["ok"] and [b["block"] for b in out["week"]["days"][2]["blocks"]] == [["walk", 480, 30], ["meal", 510, 45]]
    assert out["routine"].endswith("Mon's ring.") and [r["kind"] for r in out["blocks"]] == ["walk"]
    out = call(action="week_remove", day=2, j=0, want=["week"])
    assert [b["block"][0] for b in out["week"]["days"][2]["blocks"]] == ["meal"]
    assert call(action="week_off")["ok"] and "week" not in S["runs"]["days:you"]
    assert call(action="open")["week"] is None


def test_things_in_the_room_snap_to_free_cells_and_old_homes_look_the_same():
    fresh()
    plain = call(action="open")["room"]
    assert "us-thing" not in plain and 'transform="translate(8 102)' in plain
    out = call(action="open", want=["room"])
    assert 'data-item="blanket" data-col="0" data-row="3"' in out["room"] and 'data-note="Sunny' in out["room"]
    assert not call(action="move_item", id="mug", col=0, row=3)["ok"]           # the blanket is there
    assert not call(action="move_item", id="mug", col=8, row=0)["ok"]
    assert not call(action="move_item", id="mug", col=3, row=3)["ok"]           # nothing hides behind the person
    out = call(action="move_item", id="mug", col=5, row=4, want=["room"])
    assert 'data-item="mug" data-col="5" data-row="4"' in out["room"]
    saved = game.get_state()
    call(action="reset")
    game.load_state(json.loads(json.dumps(saved)))
    assert S["spots"] == {"you": {"mug": [5, 4]}}


def test_every_thing_has_a_note_for_its_owner():
    import art
    import rooms
    assert set(rooms.NOTES) == set(art.THINGS)
    assert rooms.note_for("teddy", "bear", "Teddy").startswith("Teddy has known")
    assert rooms.note_for("you", "bear", "Sunny").startswith("Sunny insists")


def test_compare_shows_every_story_day_without_changing_anything():
    fresh()
    call(action="story_begin", anchor="homebody")
    before = json.dumps(game.get_state(), sort_keys=True)
    assert call(action="open")["compare"] is None
    days = call(action="open", want=["compare"])["compare"]
    assert [d["id"] for d in days] == ["you", "juno", "teddy", "bram", "ines", "mags"]
    assert sum(d["today"] for d in days) == 1 and all(d["ring"].startswith("<svg") and d["blocks"] for d in days)
    assert json.dumps(game.get_state(), sort_keys=True) == before


def test_slot_cards_read_a_kept_game_without_loading_it():
    fresh()
    call(action="touch", field="name", value="Robin")
    call(action="set_character", id="teddy")
    out = call(action="run")
    if out["pending"]:
        call(action="choose", i=0)
    kept = json.loads(json.dumps(game.get_state()))
    call(action="reset")
    cards = call(action="slot_cards", states=[kept, None, "junk"])["slot_cards"]
    assert cards[1] is None and cards[2] is None and cards[0]["days"] == 1
    assert [(c["name"], c["days"]) for c in cards[0]["cast"]] == [("Teddy", 1)]
    assert S["runs"] == {"days:you": S["runs"]["days:you"]} and S["runs"]["days:you"]["body"]["day"] == 0
    assert call(action="open")["slot_cards"] is None


def test_every_day_run_leaves_a_receipt_and_only_thirty_are_kept():
    fresh()
    call(action="set_mode", id="sandbox")
    for _ in range(33):
        out = call(action="run", want=["receipts"])
        if out["pending"]:
            out = call(action="choose", i=0, want=["receipts"])
    assert len(out["receipts"]) == 30 and out["receipts"][0]["day"] == 33 and out["receipts"][0]["lines"]
    saved = json.loads(json.dumps(game.get_state()))
    call(action="reset")
    assert call(action="open", want=["receipts"])["receipts"] == []
    game.load_state(saved)
    assert len(S["receipts"]) == 30


def test_the_view_carries_the_wave_and_waking_time_for_the_phone_marker():
    out = fresh()
    assert len(out["curve"]) == 96 and max(out["curve"]) <= 100 and out["curve"][out["wake"] // 15] >= 0
    assert out["wake"] == 450 and out["chronotype"] == "neither"


def test_undo_takes_back_the_last_block_change_and_a_whole_drag():
    fresh()
    assert call(action="add", kind="walk", start=480)["undo"].startswith("Daylight walk added")
    assert call(action="undo")["blocks"] == [] and not call(action="undo")["ok"]
    call(action="add", kind="walk", start=480)
    for start in (495, 510, 525):
        out = call(action="move", i=0, start=start, g=7)
    assert out["undo"]
    assert [r["time"] for r in call(action="undo")["blocks"]] == ["08:00 to 08:30"]
    call(action="remove", i=0)
    assert [r["time"] for r in call(action="undo")["blocks"]] == ["08:00 to 08:30"]
    call(action="nudge", i=0, by=1)
    assert call(action="clear_plan")["undo"] == ""          # something else changed the ring since
