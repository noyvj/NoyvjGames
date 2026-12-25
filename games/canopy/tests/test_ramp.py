"""R4-PC-25: the optional guided ramp for a new keeper."""
import json


def test_offered_once_to_a_new_keeper(game_env):
    m = game_env.module
    game_env.tick(3)  # time passing alone is not experience
    assert m.ramp_offer() is True and m.ramp_stage() == m.RAMP_LAST_STAGE
    m.ramp_choose(False)
    assert m.ramp_offer() is False and m.ramp_stage() == m.RAMP_LAST_STAGE


def test_tools_appear_over_half_an_hour(game_env):
    m = game_env.module
    m.ramp_choose(True)
    assert m.ramp_stage() == 0
    for _ in range(m.RAMP_STAGE_SECONDS):
        m.ramp_second()
    assert m.ramp_stage() == 1
    m.grove_set("ramp", {"choice": "on", "seconds": 1800})
    assert json.loads(m.ramp_json()) == {"offer": False, "stage": 6, "last": 6}


def test_not_offered_to_someone_who_has_played(game_env):
    m = game_env.module
    game_env.select(0)
    game_env.clear()
    assert m.ramp_offer() is False
