"""The board drawing: every end is a labelled, focusable control; wires are listed; brightness is a shape as well as a fill."""

import re
from xml.dom import minidom

import board as boards
import parts
import render
import solver
import symbols

TEXT = "0:battery:9;1:switch::c;2:lamp:9;3:ground;4:pot:1000/5;5:capacitor:100/0;6:led:red::1;7:voltmeter|0a-1a,1b-2a,2b-0b,3a-0b,6a-0a,6b-4w"


def test_the_svg_is_well_formed_at_every_width_and_every_end_is_a_button():
    board = boards.from_text(TEXT)
    ends = sum(len(p.terminals()) for p in board.parts.values())
    for cols in (3, 4, 6):
        svg = render.board_svg(board, solver.solve(board), cols)
        doc = minidom.parseString(svg)
        groups = [g for g in doc.getElementsByTagName("g") if g.getAttribute("role") == "button"]
        assert len([g for g in groups if g.getAttribute("data-t")]) == ends
        assert all(g.getAttribute("aria-label") for g in groups)
        assert len(re.findall(r'class="cp-wire"', svg)) == len(board.wires)


def test_labels_say_what_is_connected_and_the_voltage():
    board = boards.from_text(TEXT)
    svg = render.board_svg(board, solver.solve(board), 4)
    assert 'aria-label="Battery 1 plus end, 9.00 V, wired to Switch 1 end 1 and LED 1 arrow tail (anode)"' in svg
    assert "Lamp 1, 9 V lamp, bright, 9.00 V across, 30 mA through" in svg


def test_empty_rows_are_trimmed_but_every_space_can_be_reached():
    assert render.shown_rows(boards.Board(), 3) == 3
    assert render.shown_rows(boards.from_text("23:lamp:9|"), 3) == 8


def test_every_part_has_a_symbol_and_an_icon_and_a_ghost_can_be_drawn():
    assert set(symbols.all_icons()) == set(parts.ORDER)
    for kind, icon in symbols.all_icons().items():
        minidom.parseString(icon)
        assert kind == "wire" or boards.Part(0, kind).label()
    board = boards.from_text(TEXT)
    ghost = render.ghost_svg(board, 3)
    minidom.parseString(ghost)
    assert "role=\"button\"" not in ghost
    assert len(render.describe(board)) == len(board.parts) + len(board.wires)
