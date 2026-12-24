"""Every frozen case is re-proved here: one answer, nothing idle, no one-statement shortcut, a chain short enough for hints, and a fair story."""

import itertools

import pytest

import cases
import casetext
import crewfiles
import gen
import seed
import solver
import statements
from crew import CREW, CREW_IDS, FAILURES


@pytest.fixture(scope="module")
def probes():
    return {i: solver.Case(cases.BY_ID[i]) for i in cases.ORDER}


def test_there_are_forty_cases_in_five_chapters_of_eight():
    assert cases.TOTAL == 40 and [len(c[2]) for c in cases.CHAPTERS] == [8] * 5 and len(set(cases.ORDER)) == 40
    assert set(casetext.CASE_TEXT) == set(cases.ORDER) and len(CREW_IDS) == 24


@pytest.mark.parametrize("case_id", cases.ORDER)
def test_exactly_one_choice_of_saboteur_stands(case_id, probes):
    probe, data = probes[case_id], cases.BY_ID[case_id]
    assert probe.survivors() == [tuple(data["answer"])]


@pytest.mark.parametrize("case_id", cases.ORDER)
def test_no_single_statement_settles_it_and_every_statement_is_used(case_id, probes):
    probe, data = probes[case_id], cases.BY_ID[case_id]
    assert not probe.solvable_by_one()
    assert probe.used(tuple(data["answer"])) == set(range(len(data["statements"])))


@pytest.mark.parametrize("case_id", cases.ORDER)
def test_the_world_it_was_built_from_is_consistent_with_the_rules(case_id, probes):
    data, probe = cases.BY_ID[case_id], probes[case_id]
    culprits, world = tuple(data["answer"]), data["world"]
    assert not probe.barred(culprits)
    for k, p in enumerate(culprits):
        room, shift = data["scenes"][k]
        assert world[p][shift] == room and data["rooms"][room] == FAILURES[data["failures"][k]][0]
    for fact in data["log"]:
        assert statements.truth(data, fact, world, culprits), fact
    speakers = [st[0] for st in data["statements"]]
    assert all(1 <= speakers.count(p) <= 3 for p in range(len(data["crew"])))
    for st in data["statements"]:
        truth = statements.truth(data, st[1:], world, culprits)
        if probe.unbound(st[0], culprits):
            continue
        if st[0] == data.get("joker"):
            assert not truth
        elif st[0] == probe.fainter and statements.room_of(st[1:]) == data.get("forgot"):
            continue
        else:
            assert truth, st
    # every saboteur has said something that is not true: that is what fills the crew files
    assert all(any(st[0] == p and not statements.truth(data, st[1:], world, culprits) for st in data["statements"]) for p in culprits)


def test_the_solver_agrees_with_brute_force_on_every_small_case(probes):
    """A second, much slower opinion: try every arrangement of up to five people on one shift."""
    checked = 0
    for case_id in cases.ORDER:
        data, probe = cases.BY_ID[case_id], probes[case_id]
        n = len(data["crew"])
        if data["shifts"] != 1 or n > 5 or data.get("roles"):
            continue
        standing = set()
        for spots in itertools.product(range(len(data["rooms"])), repeat=n):
            world = [[r] for r in spots]
            for culprit in range(n):
                room, shift = data["scenes"][0]
                if world[culprit][shift] != room or not all(statements.truth(data, f, world, (culprit,)) for f in data["log"]):
                    continue
                if all(statements.truth(data, st[1:], world, (culprit,)) for st in data["statements"] if st[0] != culprit):
                    standing.add((culprit,))
        assert standing == set(probe.survivors()), case_id
        checked += 1
    assert checked >= 8


@pytest.mark.parametrize("case_id", cases.ORDER)
def test_the_hint_chain_reaches_the_answer(case_id, probes):
    data, probe = cases.BY_ID[case_id], probes[case_id]
    truth = tuple(data["answer"])
    chain = probe.chain(truth)
    ruled = set()
    for core, gone in chain:
        for choice in gone:
            assert not probe.satisfiable(choice, tuple(core))
        ruled.update(gone)
    assert ruled == {c for c in probe.candidates() if c != truth and not probe.barred(c)}
    if cases.chapter_of(case_id) < 3:
        assert len(chain) + 1 <= 6


def test_the_crew_files_can_all_be_filled_and_every_role_appears():
    beats = set()
    for data in cases.BY_ID.values():
        beats |= crewfiles.beats_of(data)
    assert len(beats) == crewfiles.TOTAL_BEATS == 72
    roles = [r for d in cases.BY_ID.values() for r in (d.get("roles") or {})]
    assert {"eng", "joker", "fainter", "pair"} <= set(roles)
    assert all(len(d["answer"]) == 2 for d in cases.CHAPTERS[4][2]) and all(len(d["answer"]) == 1 for c in cases.CHAPTERS[:4] for d in c[2])
    kinds = {st[1] for d in cases.BY_ID.values() for st in d["statements"]}
    assert kinds == {"in", "notin", "with", "apart", "saw", "count", "shorter", "taller"}


def test_the_words_are_gentle_and_complete():
    banned = ("kill", "blood", "weapon", "gun", "knife", "dead", "die", "murder", "bomb", "poison", "hurt", "attack")
    for case_id, (title, opening, reasons, line) in casetext.CASE_TEXT.items():
        text = " ".join((title, opening, line) + tuple(reasons)).lower().split()
        assert not {w.strip(".,:;'\"?!") for w in text} & set(banned), case_id
        assert len(reasons) == len(cases.BY_ID[case_id]["answer"])
        assert all("{%d}" % k in reason for k, reason in enumerate(reasons)), case_id
    for person in CREW.values():
        assert len(person["lines"]) == 2 and person["height"] > 140
    assert len({p["height"] for p in CREW.values()}) == len(CREW)


def test_frozen_cases_are_what_the_generator_makes():
    """The first chapter rebuilds identically from its labels, so the data cannot silently drift from the rules."""
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("make_cases", Path(__file__).resolve().parent.parent / "tools" / "make_cases.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    for number, one in enumerate(tool.CHAPTERS[0], 1):
        built = tool.build(one, 1, number)
        frozen = cases.CHAPTERS[0][2][number - 1]
        assert built["statements"] == frozen["statements"] and built["answer"] == frozen["answer"]
    assert seed.prefix_for(gen.GAME) == "SABOTEURPUZZ"
