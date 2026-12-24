"""Fairness, proved for every slip: the reference answer passes on both archives, every plausible wrong answer is turned down, the expected table has
one reading whatever order SQLite happens to walk the rows in, and a typed-in answer cannot pass."""

import pytest

import archive
import check
import guard
import slips

ALL = slips.ALL


@pytest.mark.parametrize("slip", ALL, ids=[s["id"] for s in ALL])
def test_the_reference_query_passes(slip):
    verdict = check.judge(slip, slip["ref"])
    assert verdict["passed"], verdict
    assert verdict["result"]["rows"], "an empty answer would be a poor request"


@pytest.mark.parametrize("slip", ALL, ids=[s["id"] for s in ALL])
def test_every_near_miss_is_turned_down(slip):
    assert 3 <= len(slip["near"]) <= 6
    for text in slip["near"]:
        verdict = check.judge(slip, text)
        assert verdict["ran"], (text, verdict)
        assert not verdict["passed"], text


@pytest.mark.parametrize("slip", ALL, ids=[s["id"] for s in ALL])
def test_the_expected_table_does_not_depend_on_how_the_rows_are_walked(slip):
    for which in (archive.REAL, archive.TWIN):
        plain = check.expected(slip, which)
        conn = archive.build(which)
        conn.execute("PRAGMA query_only = OFF")
        conn.execute("PRAGMA reverse_unordered_selects = ON")
        backwards = guard.run(guard.lock(conn), slip["ref"])
        assert check.compare(backwards, plain, slip["ordered"]) == "", which


@pytest.mark.parametrize("slip", ALL, ids=[s["id"] for s in ALL])
def test_the_two_archives_want_different_tables(slip):
    """So typing the answer in by hand passes one archive and not the other."""
    real, twin = check.expected(slip, archive.REAL), check.expected(slip, archive.TWIN)
    assert check.compare(twin, real, slip["ordered"]) != ""


@pytest.mark.parametrize("slip", ALL, ids=[s["id"] for s in ALL])
def test_an_ordered_slip_says_so(slip):
    assert slip["ordered"] == ("ORDER BY" in slip["ref"])
    if slip["ordered"]:
        assert "first" in slip["wants"] or "order" in slip["wants"]
    for key in ("title", "ask", "wants", "hint", "note", "ref"):
        assert slip[key].strip(), key
    assert slip["wants"].startswith("Show: ")
    assert all(t in archive.TABLES for t in slip["tables"])


def test_a_typed_in_answer_is_caught_by_the_backup_archive():
    slip = slips.BY_ID["c1s4"]
    rows = check.expected(slip, archive.REAL)["rows"]
    typed = " UNION ALL ".join("SELECT %d AS bay, '%s' AS purpose" % (bay, purpose) for bay, purpose in rows)
    verdict = check.judge(slip, typed)
    assert verdict["ran"] and not verdict["passed"] and verdict["kind"] == "backup"


def test_column_order_is_forgiven_when_the_names_match():
    assert check.judge(slips.BY_ID["c1s2"], "SELECT role, name FROM crew")["passed"]


def test_the_checker_says_what_is_different():
    slip = slips.BY_ID["c1s1"]
    assert check.judge(slip, "SELECT name, role FROM crew")["kind"] == "columns"
    assert check.judge(slip, "SELECT name FROM visitors")["kind"] == "fewer"
    assert check.judge(slip, "SELECT role FROM crew")["kind"] == "values"
    assert check.judge(slip, "SELECT a.name FROM crew a, crew b")["kind"] == "more"
