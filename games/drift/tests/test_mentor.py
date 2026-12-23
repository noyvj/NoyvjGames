"""GI-28: following one of your own finished runs as a build-order guide."""

import json


def _finished_entry(m, game_env, name="Old Harbour"):
    """An archived run made by really playing 50 rounds with a simple plan."""
    region = game_env.region
    region.region_name = name
    for _ in range(50):
        for _ in range(3):
            total = region.total_capacity()
            game_env.invest("services" if total == 0 or region.capacity["services"] / total < 0.5 else "housing")
        game_env.advance_round()
    return m.archive[-1]


def test_an_archived_run_keeps_its_build_order(game_env):
    m = game_env.module
    entry = _finished_entry(m, game_env)
    assert len(entry["build"]) == 50 and entry["thriving"] is not None
    assert sum(entry["build"][0]) == 3
    assert m.build_order() == entry["build"]


def test_following_a_mentor_shows_the_step_and_tags_the_run(game_env):
    m = game_env.module
    entry = _finished_entry(m, game_env)
    m.region.__init__()
    m.assisted_run = False
    index = m.archive.index(entry)
    assert m.follow_mentor(f"pick:{index}").startswith("Following Old Harbour")
    assert m.assisted_run is True
    assert m.mentor_line().startswith("Mentor guide (Old Harbour") and "round 1:" in m.mentor_line()
    m.render()
    assert "mentor-guide" in game_env.elements["legacy-capacity"].innerHTML
    assert "mentor:off" in game_env.elements["legacy-body"].innerHTML
    assert m.follow_mentor("off") == "The mentor guide is off." and m.region.mentor is None


def test_a_mentor_can_only_be_chosen_before_round_one(game_env):
    m = game_env.module
    entry = _finished_entry(m, game_env)
    assert m.follow_mentor(f"pick:{m.archive.index(entry)}") == ""  # the live region is past round 1
    assert m.follow_mentor("pick:99") == ""


def test_matching_the_mentor_banks_one_extra_point(game_env):
    m = game_env.module
    m.region.mentor = {"name": "x", "thriving": 6, "build": [[0, 0, 0]], "curve": [50.0]}
    m.region.thriving_round = 6
    assert m.mentor_bonus(50)[0] == 1
    m.region.thriving_round = 7
    assert m.mentor_bonus(50) == (0, "")


def test_the_guide_rides_the_save(game_env):
    m = game_env.module
    assert "mentor" not in m.get_state()
    m.region.mentor = {"name": "x", "thriving": 6, "build": [[1, 2, 0]], "curve": [50.0]}
    state = json.loads(json.dumps(m.get_state()))
    m.region.mentor = None
    assert m.load_state(state) and m.region.mentor["build"] == [[1, 2, 0]]
    assert m.load_state({**state, "mentor": {"name": 3}}) and m.region.mentor is None
