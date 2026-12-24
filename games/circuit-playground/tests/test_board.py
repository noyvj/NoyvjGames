"""The board: placing, wiring, moving, the 24-part limit and the compact text that the save keeps."""

import board as boards
import parts


def test_fourteen_part_types_and_a_24_part_limit():
    assert len(parts.ORDER) == 14 and parts.SLOTS == 24
    board = boards.Board()
    for _ in range(parts.SLOTS):
        assert board.place("lamp")
    assert board.place("lamp") is None
    assert board.parts[23].label() == "Lamp 24"


def test_text_round_trip_keeps_everything():
    text = "0:battery:5::1;1:switch::c:1;3:pot:10000/7::1;4:capacitor:470/2500000:f:1;7:led:blue::2|0a-1a,1b-3w,3b-4a"
    board = boards.from_text(text)
    assert board.to_text() == text
    assert board.parts[7].number == 2 and board.parts[3].pos == 7 and board.parts[4].uv == 2500000 and board.parts[4].flip


def test_bad_text_is_dropped_not_raised():
    for junk in (None, 5, "nonsense", "99:lamp:9|", "0:flux:1;1:lamp:banana|0a-1a,zz-1b,1a-1a", "0:lamp::c|0a-", "x" * 9000):
        board = boards.from_text(junk)
        assert all(p.kind in parts.PLACEABLE for p in board.parts.values())
        assert all(board.has_terminal(a) and board.has_terminal(b) for a, b in board.wires)
    assert boards.from_text("1:lamp:banana|").parts[1].value == 9


def test_wires_need_two_real_different_ends_and_are_not_doubled():
    board = boards.from_text("0:battery:9;1:lamp:9|")
    assert board.add_wire("0a", "1a") and not board.add_wire("1a", "0a")
    assert not board.add_wire("0a", "0a") and not board.add_wire("0a", "5a") and not board.add_wire("0a", "1w")
    assert board.remove_wire("1a", "0a") and board.wires == []


def test_removing_and_moving_parts_takes_wires_with_them():
    board = boards.from_text("0:battery:9;1:lamp:9;2:switch|0a-1a,1b-2a,2b-0b")
    assert board.move(1, 9) and board.wired("0a", "9a") and board.wired("9b", "2a")
    assert board.move(9, 0) and board.parts[0].kind == "lamp" and board.wired("9a", "0a") and board.wired("0b", "2a")
    board.remove(0)
    assert board.wires == [("2b", "9b")]
