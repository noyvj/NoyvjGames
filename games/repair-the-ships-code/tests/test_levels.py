"""Every one of the 36 repairs is proved: the broken code fails, the stored repair passes, no part of the repair can be left out, and wrong repairs
(including ones that only answer the shown tests) do not get through."""

import ast
from collections import Counter

import pytest

import check
import levels
from helpers import edited, run

ALL = levels.ALL
IDS = [lv["id"] for lv in ALL]


def test_there_are_36_levels_in_six_chapters_with_unique_names():
    assert levels.TOTAL == 36 and [len(c["levels"]) for c in levels.CHAPTERS] == [6] * 6
    assert len(set(IDS)) == 36 and len({lv["func"] for lv in ALL}) == 36


@pytest.mark.parametrize("lv", ALL, ids=IDS)
def test_broken_fails_and_the_reference_repair_passes(lv):
    broken = run(lv, lv["code"])
    assert not all(t["ok"] for t in broken["tests"][:5]), "a shown test must go red"
    fixed = run(lv, lv["fix"])
    assert check.passes(fixed), [(t, lv["tests"][i]) for i, t in enumerate(fixed["tests"]) if not t["ok"]]
    assert lv["fix"] != lv["code"]
    assert 11 <= len(lv["tests"]) <= 17 and len({repr(a) for a, _e in lv["tests"]}) == len(lv["tests"])


@pytest.mark.parametrize("lv", ALL, ids=IDS)
def test_the_repair_is_small_and_every_part_of_it_is_needed(lv):
    assert 1 <= len(lv["edits"]) <= 2
    lines = lv["code"].split("\n")
    for number, text in lv["edits"].items():
        assert 1 < number <= len(lines) and text != lines[number - 1]
        if len(lv["edits"]) > 1:
            rest = {n: t for n, t in lv["edits"].items() if n != number}
            assert not check.passes(run(lv, edited(lv, rest)))


def _hard_coded(lv):
    """The shortcut a test list must catch: answer exactly the shown cases, and give the first answer to everything else."""
    node = next(n for n in ast.parse(lv["code"]).body if isinstance(n, ast.FunctionDef))
    names = [a.arg for a in node.args.args]
    out = ["def %s(%s):" % (lv["func"], ", ".join(names))]
    for args, expected in lv["tests"][:5]:
        out.append("    if %s:" % " and ".join("%s == %r" % (n, a) for n, a in zip(names, args)))
        out.append("        return %r" % (expected,))
    out.append("    return %r" % (lv["tests"][0][1],))
    return "\n".join(out)


@pytest.mark.parametrize("lv", ALL, ids=IDS)
def test_wrong_repairs_and_shortcuts_fail(lv):
    shortcut = _hard_coded(lv)
    result = run(lv, shortcut)
    assert all(t["ok"] for t in result["tests"][:5]) and not check.passes(result), "hidden tests must catch the shortcut"
    constant = "def %s(*ignored):\n    return 0" % lv["func"]
    assert not check.passes(run(lv, constant))
    first = shortcut.split("\n")[0] + "\n    return %r" % (lv["tests"][0][1],)
    assert not check.passes(run(lv, first))
    assert len(lv["wrong"]) >= 2
    for wrong in lv["wrong"]:
        code = edited(lv, wrong)
        assert code not in (lv["code"], lv["fix"]) and not check.passes(run(lv, code)), wrong


def test_each_of_twelve_bug_kinds_appears_three_times():
    counts = Counter(lv["bug"] for lv in ALL)
    assert len(counts) == 12 and set(counts.values()) == {3}


ALLOWED_BY_CHAPTER = (
    set(), {"If", "Compare", "BoolOp", "Not"}, {"For", "While"}, {"Subscript", "List", "Attribute"}, {"Slice"}, {"Dict"},
)
LATER = set().union(*ALLOWED_BY_CHAPTER)


def test_early_chapters_never_ask_for_later_ideas():
    for c, chapter in enumerate(levels.CHAPTERS):
        allowed = set().union(*ALLOWED_BY_CHAPTER[: c + 1])
        for lv in chapter["levels"]:
            used = {type(n).__name__ for n in ast.walk(ast.parse(lv["fix"]))}
            assert not (used & LATER) - allowed, (lv["id"], (used & LATER) - allowed)


def test_helpers_are_the_repaired_functions_and_load():
    for lv in ALL:
        for used in levels.helper_ids(lv["id"]):
            assert levels.ORDER.index(used) < levels.ORDER.index(lv["id"])
        levels.helper_trees(lv["id"])
    assert levels.helper_ids("s6") == ["n1", "l3", "w3", "w5", "w6"]


def test_every_level_has_words_for_the_player():
    for lv in ALL:
        assert len(lv["system"]) > 30 and len(lv["note"]) > 60 and len(lv["hint"]) > 20 and lv["title"], lv["id"]
