"""R4-PG-2: three open jobs, any order, each unlocking a keepsake; R4 record book."""
from .deck_helpers import body


def test_three_jobs_are_open_and_finishing_one_opens_another(game_env):
    m = game_env.module
    assert [j[0] for j in m.open_jobs()] == ["clean40", "battery2", "streak3"]
    game_env.build("battery")
    game_env.build("battery")
    assert m.job_done("battery2") and [j[0] for j in m.open_jobs()] == ["clean40", "streak3", "round10"]
    assert "Desk shelf: 1 of 18" in body(game_env, "orders-panel")
    assert "Work order done" in game_env.elements["deck-notices"].innerHTML


def test_every_job_is_measured_and_the_book_travels_with_the_career(game_env):
    m = game_env.module
    for job in m.JOBS:
        assert job[3](game_env.state) >= 0 and job[2] > 0
    m.book_set("order:wind5", 1)
    saved = m.get_state()
    assert saved["career"]["book"] == {"order:wind5": 1}
    m.career = m._default_career()
    m.load_state(saved)
    assert m.job_done("wind5")


def test_the_book_is_cleaned_merged_and_not_written_in_the_sandbox(game_env):
    m = game_env.module
    assert m.validate_book({"a": 1, "b": -1, "c": True, "d": "x", 5: 2}) == {"a": 1}
    assert m.merge_books({"min:x": 9, "y": 2}, {"min:x": 4, "y": 1}) == {"min:x": 4, "y": 2}
    assert "book" not in m.validate_career({})
    m.sandbox_active = True
    assert m.book_set("order:x", 1) is False
    m.sandbox_active = False
