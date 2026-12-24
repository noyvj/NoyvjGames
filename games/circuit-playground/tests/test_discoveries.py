"""Each of the twenty Discoveries has a board that shows it and a board that does not."""

import pytest

import board as boards
import discoveries
import solver

LOOP = "0:battery:9;1:lamp:9|0a-1a,1b-0b"
DIVIDER = "0:battery:9;1:resistor:1000;2:resistor:2200;3:voltmeter|0a-1a,1b-2a,2b-0b,3a-1b,3b-0b"
PAIR = "0:battery:9;1:lamp:9;2:lamp:9|0a-1a,1b-2a,2b-0b"
SIDE = "0:battery:9;1:lamp:9;2:lamp:9|0a-1a,0a-2a,1b-0b,2b-0b"
CASES = {
    "loop": (LOOP, "0:battery:9;1:lamp:9|0a-1a"),
    "open": ("0:battery:9;1:switch;2:lamp:9|0a-1a,1b-2a,2b-0b", "0:battery:9;1:switch::c;2:lamp:9|0a-1a,1b-2a,2b-0b"),
    "short": ("0:battery:9|0a-0b", LOOP),
    "series": (PAIR, SIDE),
    "parallel": (SIDE, PAIR),
    "divider": (DIVIDER, "0:battery:9;1:resistor:1000;2:voltmeter|0a-1a,1b-0b,2a-1a,2b-1b"),
    "pulldown": ("0:battery:9;1:switch;2:resistor:1000|0a-1a,1b-2a,2b-0b", "0:battery:9;1:switch;2:resistor:1000|0a-2a,2b-1a,1b-0b"),
    "pullup": ("0:battery:9;1:switch;2:resistor:1000|0a-2a,2b-1a,1b-0b", "0:battery:9;1:switch;2:resistor:1000|0a-1a,1b-2a,2b-0b"),
    "and": ("0:battery:9;1:switch;2:switch;3:lamp:9|0a-1a,1b-2a,2b-3a,3b-0b", "0:battery:9;1:switch;2:switch;3:lamp:9|0a-1a,0a-2a,1b-3a,2b-3a,3b-0b"),
    "or": ("0:battery:9;1:switch;2:switch;3:lamp:9|0a-1a,0a-2a,1b-3a,2b-3a,3b-0b", "0:battery:9;1:switch;2:switch;3:lamp:9|0a-1a,1b-2a,2b-3a,3b-0b"),
    "rc": ("0:battery:9;1:resistor:1000;2:capacitor:1000/4000000|0a-1a,1b-2a,2b-0b", "0:battery:9;1:resistor:1000;2:capacitor:1000/0|0a-1a,1b-2a,2b-0b"),
    "stored": ("0:capacitor:1000/9000000;1:led:red;2:resistor:1000|0a-1a,1b-2a,2b-0b", "0:capacitor:1000/0;1:led:red;2:resistor:1000|0a-1a,1b-2a,2b-0b"),
    "blocked": ("0:battery:9;1:diode::f;2:lamp:9|0a-1b,1a-2a,2b-0b", "0:battery:9;1:diode;2:lamp:9|0a-1a,1b-2a,2b-0b"),
    "led": ("0:battery:9;1:led:red;2:resistor:330|0a-1a,1b-2a,2b-0b", "0:battery:5;1:led:blue|0a-1a,1b-0b"),
    "cells-series": ("0:battery:5;1:battery:5;2:lamp:9|0a-2a,0b-1a,1b-2b", "0:battery:5;1:battery:5;2:lamp:9|0a-2a,1a-2a,0b-2b,1b-2b"),
    "cells-parallel": ("0:battery:5;1:battery:5;2:lamp:9|0a-2a,1a-2a,0b-2b,1b-2b", "0:battery:5;1:battery:5;2:lamp:9|0a-2a,0b-1a,1b-2b"),
    "bridge": ("0:battery:9;1:resistor:100;2:resistor:220;3:resistor:1000;4:resistor:2200;5:voltmeter|0a-1a,1b-2a,2b-0b,0a-3a,3b-4a,4b-0b,5a-1b,5b-3b",
               "0:battery:9;1:resistor:100;2:resistor:220;3:resistor:1000;4:resistor:100;5:voltmeter|0a-1a,1b-2a,2b-0b,0a-3a,3b-4a,4b-0b,5a-1b,5b-3b"),
    "three": ("0:battery:9;1:lamp:3;2:lamp:3;3:lamp:3|0a-1a,1b-2a,2b-3a,3b-0b", PAIR),
    "dimmer": ("0:battery:9;1:pot:1000/5;2:lamp:9|0a-1a,1w-2a,2b-0b", "0:battery:9;1:pot:1000/0;2:lamp:9|0a-1a,1w-2a,2b-0b"),
    "measured": ("0:battery:9;1:ammeter;2:lamp:9|0a-1a,1b-2a,2b-0b", LOOP),
}


def found(text):
    board = boards.from_text(text)
    return discoveries.find(board, solver.solve(board))


def test_twenty_discoveries_each_with_both_cases():
    assert len(discoveries.ALL) == 20 and set(CASES) == set(discoveries.IDS)


@pytest.mark.parametrize("name", discoveries.IDS)
def test_positive_and_negative(name):
    yes, no = CASES[name]
    assert name in found(yes), found(yes)
    assert name not in found(no), found(no)


def test_an_empty_or_unwired_board_discovers_nothing():
    assert found("") == set() and found("0:battery:9;1:lamp:9|") == set()


def test_the_jobs_reference_boards_between_them_show_most_discoveries():
    import jobs
    seen = set()
    for job in jobs.ALL:
        seen |= found(job["ref"])
    assert len(seen) >= 12, seen
