"""Every tape is proved: its reference pattern clears it (visible and hidden lines), its tempting wrong patterns do not, no line is filler, and no
reference can be trimmed. The game's matcher and Python's `re` agree on every one of these."""

import re
import sys
from pathlib import Path

import pytest

import check
import matcher
import tapes

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import shortest      # noqa: E402


def test_there_are_36_tapes_in_six_chapters_of_six():
    assert tapes.TOTAL == 36 and len(tapes.CHAPTERS) == 6
    assert [len(c["tapes"]) for c in tapes.CHAPTERS] == [6] * 6
    assert len(set(tapes.ORDER)) == 36 and len({t["title"] for t in tapes.ALL}) == 36
    assert 350 <= sum(len(check.lines_of(t)) + len(check.lines_of(t, True)) for t in tapes.ALL) <= 600


@pytest.mark.parametrize("tape", tapes.ALL, ids=tapes.ORDER)
def test_the_tape_is_well_formed(tape):
    visible = check.lines_of(tape)
    hidden = check.lines_of(tape, True)
    assert 8 <= len(visible) <= 16 and len(hidden) >= 4
    texts = [row[0] for row in visible + hidden]
    assert len(texts) == len(set(texts))
    assert sum(1 for r in visible if r[1]) >= 4 and sum(1 for r in visible if not r[1]) >= 4
    assert sum(1 for r in hidden if r[1]) >= 1 and sum(1 for r in hidden if not r[1]) >= 2
    assert all(len(t) <= 34 for t in texts)
    for key in ("title", "story", "nudge", "hint", "log"):
        assert tape[key].strip()
    if tape["labels"]:
        assert all(len(want) == len(tape["labels"]) for _t, keep, want in visible + hidden if keep)


@pytest.mark.parametrize("tape", tapes.ALL, ids=tapes.ORDER)
def test_the_reference_clears_it_and_the_tempting_wrong_ones_do_not(tape):
    assert check.clears(tape["ref"], tape), check.judge(tape["ref"], tape)
    assert 3 <= len(tape["wrong"]) <= 6
    for wrong in tape["wrong"]:
        assert not check.clears(wrong, tape), wrong
        matcher.compile(wrong)                       # a wrong pattern is a sensible one, not a typo


@pytest.mark.parametrize("tape", tapes.ALL, ids=tapes.ORDER)
def test_the_reference_means_the_same_to_python(tape):
    compiled = re.compile(tape["ref"])
    mine = matcher.compile(tape["ref"])
    for text, _keep, _want in check.lines_of(tape) + check.lines_of(tape, True):
        found = compiled.search(text)
        assert mine.search(text) == (None if found is None else (found.start(), found.end(), found.groups())), text


@pytest.mark.parametrize("tape", tapes.ALL, ids=tapes.ORDER)
def test_hard_coding_the_visible_lines_fails(tape):
    if tape["labels"]:
        return                                       # typed-out lines cannot pull values out
    keeps = [re.escape(t).replace("\\ ", " ").replace("\\-", "-") for t, keep, _w in check.lines_of(tape) if keep]
    listed = "^(" + "|".join(keeps) + ")$"
    if len(listed) <= matcher.MAX_PATTERN:
        assert not check.clears(listed, tape)


@pytest.mark.parametrize("tape", tapes.ALL, ids=tapes.ORDER)
def test_par_is_reachable_and_no_cut_of_it_is_known_to_be_shorter(tape):
    """Par is the length of a real pattern that clears the tape, and no version of it with characters cut or swapped for something shorter does."""
    short = tapes.short_of(tape)
    assert len(short) == tapes.par(tape) <= len(tape["ref"])
    assert check.clears(short, tape)
    assert [c for c in shortest.cuts(short) if shortest.passes(c, tape)] == []


def test_judging_reports_what_went_wrong():
    tape = tapes.BY_ID["c1t1"]
    assert check.judge("", tape)["status"] == "empty"
    assert check.judge("(", tape)["status"] == "error"
    assert check.judge(r"(.+)+!", tapes.BY_ID["c6t6"])["status"] == "tangled"
    wrong = check.judge("tern", tape)
    assert wrong["counts"]["missed"] == 4 and wrong["counts"]["static"] == 1 and wrong["hidden"] is None and not wrong["cleared"]
    partial = check.judge("ERN", tape)
    assert partial["counts"]["static"] == 1 and not partial["cleared"]


def test_a_pattern_that_only_fits_the_seen_lines_is_told_about_the_second_tape():
    tape = tapes.BY_ID["c2t2"]
    judged = check.judge("K[AIOU]T", tape)
    assert all(r["ok"] for r in judged["lines"]) and not judged["cleared"]
    assert judged["hidden"]["bad"] == 1 and judged["hidden"]["example"]["text"] == "KET up"


def test_extract_tapes_want_the_values_in_group_order():
    tape = tapes.BY_ID["c6t4"]
    swapped = check.judge(r"fuel (\d+) air (\d+)()", tape)
    assert swapped["cleared"]                        # an extra pair of brackets after the asked-for ones does no harm
    none = check.judge(r"fuel \d+ air \d+", tape)
    assert not none["cleared"] and none["counts"]["wrong_pull"] == 4
    shifted = check.judge(r"(fuel) (\d+) air (\d+)", tape)
    assert not shifted["cleared"]


def _near(ref):
    """Small changes to a reference: a character cut, or swapped for a looser one."""
    yield from shortest.cuts(ref)
    for start in range(len(ref)):
        for swap in (".", ".*", "\\w", "[^ ]"):
            yield ref[:start] + swap + ref[start + 1:]
        yield ref[:start] + ref[start + 1:]


def filler(tape):
    """Visible lines that no tempting pattern gets wrong."""
    rows = check.lines_of(tape)
    left = {row[0]: row for row in rows}
    for pattern in list(tape["wrong"]) + list(_near(tape["ref"])):
        judged = check.judge(pattern, tape)
        if judged["status"] == "ok":
            for row in judged["lines"]:
                if not row["ok"]:
                    left.pop(row["text"], None)
        if not left:
            break
    return sorted(left)


@pytest.mark.parametrize("tape", tapes.ALL, ids=tapes.ORDER)
def test_no_line_is_filler(tape):
    assert filler(tape) == []
