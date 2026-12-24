"""The engine by itself: each rule, each quirk, and that the same moves always give the same result."""

import rooms
import rules


def room(rows, quirks="", **extra):
    return rules.Room(dict({"id": "t", "map": tuple(rows.split("/")), "quirks": tuple(quirks.split())}, **extra))


def events(r, moves):
    return [e for e, _n in rules.replay(r, moves)[1]]


def test_walls_doors_and_boxes_hold_without_a_quirk():
    r = room("#####/#@D.#/#.b##/#.#E#/#####")
    assert rules.step(r, r.start, "U") is None              # wall
    assert rules.step(r, r.start, "R") is None              # shut door, no key
    assert rules.step(r, r.start, "G") is None              # nothing to pick up
    assert rules.step(r, r.start, "x") is None
    state, _ = rules.step(r, r.start, "D")
    assert rules.step(r, state, "R") is None                # a box against a wall does not move


def test_a_key_opens_one_door_and_is_used_up():
    r = room("######/#@kD.#/#...E#/######")
    state, found = rules.replay(r, "RGRG") or (None, None)
    assert state is None                                    # the last G has nothing to drop: the key is gone
    state, found = rules.replay(r, "RGR")
    assert not found and state.hands == 0 and state.used == 1 and r.tiles[state.you] == "D"


def test_drop_and_pick_up_round_trip():
    r = room("#####/#@k.#/#..E#/#####")
    state, found = rules.replay(r, "RGRGG")
    assert not found and state.hands == 1 and not state.keys


def test_each_quirk_breaks_its_own_rule():
    assert events(room("#####/#@kD#/#..E#/#####", "sticky_door"), "RGR") == ["key_spare"]
    assert events(room("#####/#@kE#/#####", "sticky_drop"), "RGG") == ["item_copy"]
    assert events(room("######/#@kkE#/######", "sticky_swap"), "RGRGG") == ["carry_two"]
    assert events(room("####/#@E#/#..#/####", "offby_east"), "RR") == ["in_wall"]
    assert events(room("#####/#@b##/#.E##/#####", "samestep_push"), "R") == ["share_tile"]
    assert events(room("#######/#@b..E#/#######", "stale_box"), "RR") == ["box_copy"]
    assert events(room("########/#@b...E#/########", "double_push"), "R") == ["box_leap"]
    assert events(room("######/#@>..#/#E...#/######", "double_belt"), "R") == ["belt_leap"]
    assert events(room("#####/#@c-#/#..E#/#####", "double_coin"), "R") == ["double_coin"]
    assert events(room("#####/#@-E#/#####", "wrap_meter"), "R") == ["meter_wrap"]
    assert events(room("#####/#@TE#/#####", "offby_toll", price=1), "R") == ["short_toll"]
    assert events(room("..@.E", "wrap_edge"), "LLL") == ["wrapped"]
    assert events(room("#####/#@p.#/#.G.#/#..E#/#####", "samestep_gate"), "RD") == ["gate_closed"]


def test_the_late_reader_door_reads_the_hands_one_action_late():
    r = room("######/#@k.D#/#...E#/######", "samestep_hand")
    assert events(r, "RGRGR") == ["door_no_key"]
    assert rules.replay(r, "RGRGLRR") is None               # one more action and the door has caught up


def test_the_stale_plate_keeps_a_gate_open_for_one_action():
    rows = "#####/#@###/#BG.#/#.###/#E###/#####"
    assert rules.replay(room(rows), "DR") is None           # your weight leaves the plate with you, so the gate is shut
    assert events(room(rows, "stale_plate"), "DR") == ["gate_closed"]
    assert rules.replay(room(rows, "stale_plate"), "DGR") is None


def test_replaying_the_same_moves_gives_the_same_state_and_events():
    for r in rooms.ALL:
        for entry in r.data["glitches"]:
            assert rules.replay(r, entry["route"]) == rules.replay(r, entry["route"])


def test_every_event_has_a_rule_sentence():
    for rule, short in rules.EVENTS.values():
        assert rule.endswith(".") and short and len(rule) < 80
