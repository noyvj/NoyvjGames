"""Every Workbench job is proved solvable: its stored reference board passes every check, and near-miss boards do not."""

import pytest

import board as boards
import jobs
import parts
import readings
import solver


def run(job, text):
    board = boards.from_text(text)
    return jobs.results(job, board, solver.solve(board))


def test_thirty_jobs_in_five_sets_of_six():
    assert len(jobs.SETS) == 5 and all(len(m) == 6 for _i, _n, m in jobs.SETS)
    assert len(jobs.ALL) == len(jobs.BY_ID) == 30 and len({j["name"] for j in jobs.ALL}) == 30


@pytest.mark.parametrize("job", jobs.ALL, ids=jobs.IDS)
def test_the_reference_board_passes(job):
    board = boards.from_text(job["ref"])
    assert len(board.parts) == len(job["ref"].split("|")[0].split(";")), "every part in the reference is read"
    assert len(board.wires) == len(job["ref"].split("|")[1].split(",")), "every wire in the reference is read"
    assert all(met for _w, met in run(job, job["ref"])), run(job, job["ref"])


@pytest.mark.parametrize("job", jobs.ALL, ids=jobs.IDS)
def test_near_misses_fail(job):
    assert job["near"]
    for text in job["near"] + ("", ):
        assert not all(met for _w, met in run(job, text)), text


@pytest.mark.parametrize("job", jobs.ALL, ids=jobs.IDS)
def test_every_job_has_words_and_fits_the_board(job):
    assert job["brief"] and job["nudge"] and len(job["checks"]) >= 2
    board = boards.from_text(job["ref"])
    assert len(board.parts) <= parts.SLOTS
    for words, _met in run(job, job["ref"]):
        assert words and words[0].isupper()


def test_placing_a_reference_board_never_shows_a_burn_out():
    for job in jobs.ALL:
        board = boards.from_text(job["ref"])
        assert not [w for w in readings.warnings(board, solver.solve(board)) if w.get("burn")], job["id"]
