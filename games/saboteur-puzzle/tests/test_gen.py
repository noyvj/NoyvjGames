"""Endless: 2,000 seed codes, each giving a case with exactly one answer, and the same case every time."""

import pytest

import gen
import solver

SEEDS = 2000


def test_two_thousand_seeds_each_give_a_case_with_one_answer():
    codes = [gen.code_number(n) for n in range(1, SEEDS + 1)]
    assert len(set(codes)) > SEEDS * 0.99
    for code in codes:
        case = gen.endless(code)
        assert case is not None, code
        assert solver.Case(case).survivors() == [tuple(case["answer"])], code


def test_a_code_always_makes_the_same_case():
    for n in (1, 7, 30):
        code = gen.code_number(n)
        assert gen.endless(code) == gen.endless(code)
    assert gen.endless(gen.code_number(1)) != gen.endless(gen.code_number(2))


def test_no_single_statement_settles_an_endless_case():
    for n in range(1, 40):
        probe = solver.Case(gen.endless(gen.code_number(n)))
        assert not probe.solvable_by_one()
        assert probe.used(tuple(probe.data["answer"])) == set(range(len(probe.statements)))


@pytest.mark.parametrize("typed", ["SABOTEURPUZZ-K7F2Q", "saboteurpuzzle-k7f2q", "k7f2q", " K7F2Q ", "saboteurpuzz k7f2q"])
def test_typed_codes_are_forgiven(typed):
    assert gen.normal_code(typed) == "SABOTEURPUZZ-K7F2Q"


@pytest.mark.parametrize("typed", ["", "zz", "K7F2", "K7F2O", "TIDE-K7F2Q", None, 5, "x" * 60])
def test_bad_codes_are_refused(typed):
    assert gen.normal_code(typed) is None
