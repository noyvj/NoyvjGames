"""Milestone 1 and 3: every module has exactly one answer, the answer depends on BOTH halves, and both players get the same job from the same code."""

import re
from pathlib import Path

import pytest

import jobs
import kind_keys
import seed

GAME_DIR = Path(__file__).resolve().parent.parent
SEEDS = 1500


def _many(kit, n):
    return [kit.generate(seed.Rng("test|%s|%d" % (kit.KIND, i))) for i in range(n)]


@pytest.mark.parametrize("kind", sorted(jobs.KINDS))
def test_the_pair_of_halves_gives_exactly_one_answer_and_neither_half_alone_does(kind):
    kit = jobs.KINDS[kind]
    made = _many(kit, SEEDS)
    for k, module in enumerate(made):
        assert kit.solve(module["panel"], module["manual"]) == [module["answer"]]
        # Keep this panel and swap manuals, then keep this manual and swap panels: each must change the answer somewhere.
        others = [made[(k + step) % len(made)] for step in range(1, 120)]
        assert any(a and a != [module["answer"]] for a in (kit.solve(module["panel"], o["manual"]) for o in others)), "the panel alone decides"
        assert any(a and a != [module["answer"]] for a in (kit.solve(o["panel"], module["manual"]) for o in others)), "the manual alone decides"


def test_every_clue_on_a_tie_lines_sheet_is_needed():
    kit = jobs.KINDS["lines"]
    for module in _many(kit, 400):
        clues = module["manual"]["clues"]
        assert 2 <= len(clues) <= 4
        for clue in clues:
            assert len(kit.solve(module["panel"], {"clues": [c for c in clues if c != clue]})) > 1


def test_crossing_routes_are_unique_among_all_simple_routes():
    kit = jobs.KINDS["cross"]
    for module in _many(kit, 300):
        assert kit.solve(module["panel"], module["manual"], limit=10 ** 6) == [module["answer"]]


def test_the_stamp_notes_make_one_chain():
    for module in _many(kind_keys, 300):
        assert sorted(kind_keys.order_from_facts(module["manual"]["facts"])) == sorted(kind_keys.words.KEY_IDS)


def test_36_jobs_in_six_chapters_and_every_one_is_built():
    assert jobs.TOTAL == 36 and len(set(jobs.ORDER)) == 36
    titles = [jobs.title(j) for j in jobs.ORDER]
    assert len(set(titles)) == 36
    for job_id in jobs.ORDER:
        made = jobs.modules(job_id)
        assert 2 <= len(made) <= 5 and sorted(m["kind"] for m in made) == sorted(jobs.CHAPTERS[jobs.chapter_of(job_id)][2])
        for m in made:
            assert jobs.KINDS[m["kind"]].solve(m["panel"], m["manual"]) == [m["answer"]]


def test_the_same_code_always_gives_the_same_job():
    codes = [jobs.code_number(n) for n in range(1, 201)]
    assert len(set(codes)) == 200 and all(jobs.normal_code(c) == c for c in codes)
    first = [jobs.modules("e:" + c) for c in codes]
    jobs._CACHE.clear()
    assert [jobs.modules("e:" + c) for c in codes] == first
    assert [jobs.kinds_of("e:" + c) for c in codes] == [tuple(m["kind"] for m in mods) for mods in first]


def test_the_engine_uses_no_clock_random_source_or_network():
    for path in GAME_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        found = re.findall(r"^\s*(?:import|from)\s+(random|time|datetime|secrets|urllib|requests|socket|http)\b", text, flags=re.M)
        assert not found, "%s imports %s" % (path.name, found)
        assert "new_seed(" not in text
