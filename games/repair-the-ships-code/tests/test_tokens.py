"""Tap mode: what is offered, and that every one of the 36 repairs can be made by tapping alone."""

import pytest

import check
import levels
import tokens
from helpers import run

ALL = levels.ALL


def reachable(lv):
    """Try line rewrites and word swaps (up to three in a row) until the tests pass."""
    helpers = levels.helper_code(lv["id"])

    def steps(code):
        for block in tokens.blocks(code, lv["choices"]):
            for option in block["options"]:
                yield tokens.choose_block(code, lv["choices"], block["key"], option)
        for i, (_tok, options) in enumerate(tokens.tappable(code, helpers)):
            for option in options:
                yield tokens.swap(code, i, option, helpers)

    seen, frontier = {lv["code"]}, [lv["code"]]
    for _depth in range(2):
        nxt = []
        for code in frontier:
            for other in steps(code):
                if other in seen:
                    continue
                seen.add(other)
                if other == lv["fix"] or other.split("\n") == lv["fix"].split("\n"):
                    return other
                nxt.append(other)
        frontier = nxt
    return None


@pytest.mark.parametrize("lv", ALL, ids=[lv["id"] for lv in ALL])
def test_the_repair_can_be_made_by_tapping(lv):
    code = reachable(lv)
    assert code is not None and check.passes(run(lv, code))


@pytest.mark.parametrize("lv", ALL, ids=[lv["id"] for lv in ALL])
def test_the_lines_on_screen_are_the_code_and_line_choices_all_apply(lv):
    helpers = levels.helper_code(lv["id"])
    shown = "\n".join("".join(p["t"] for p in line) for line in tokens.segments(lv["code"], helpers))
    assert shown == lv["code"]
    for block in tokens.blocks(lv["code"], lv["choices"]):
        assert block["options"]
    assert len(tokens.blocks(lv["code"], lv["choices"])) == len(lv["choices"])


def test_offers_stay_in_their_family_and_bad_choices_are_refused():
    lv = levels.BY_ID["n1"]
    found = tokens.tappable(lv["code"])
    plus = next((i, o) for i, (t, o) in enumerate(found) if t.string == "+")
    assert "-" in plus[1] and "<" not in plus[1]
    assert tokens.swap(lv["code"], plus[0], "open") is None and tokens.swap(lv["code"], 99, "-") is None
    assert all(t.line.lstrip()[:4] != "def " for t, _o in found)


def test_half_typed_code_offers_nothing_and_does_not_fail():
    assert tokens.tappable("def f(:\n  'x") == [] and tokens.segments("def f(:")[0] == [{"t": "def f(:"}]
