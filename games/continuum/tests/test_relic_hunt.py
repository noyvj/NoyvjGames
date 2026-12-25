"""R4-PO-2: the relic hunt."""

import sys
import types

import relics


def relics_module():
    return sys.modules["continuum_relics"]


def click(game_env, relic_id):
    node = types.SimpleNamespace(getAttribute=lambda name: relic_id)
    game_env.module.on_relics_click(types.SimpleNamespace(target=types.SimpleNamespace(closest=lambda sel: node)))


def looking_back(game_env, era="tribal"):
    campaign = game_env.module.campaign
    campaign.record_era_snapshot(era)
    assert campaign.enter_revisit(era)
    game_env.module.render()


def test_eight_unique_relics_for_every_era():
    import sim
    assert list(relics.RELICS) == sim.ERA_ORDER
    assert all(len(rows) == 8 and all(all(row) for row in rows) for rows in relics.RELICS.values())
    assert len(relics.ALL_IDS) == 64 == len(set(relics.ALL_IDS))
    assert len({row[2] for rows in relics.RELICS.values() for row in rows}) == 64


def test_nothing_glows_before_a_look_back(game_env):
    assert relics_module().open_era() is None
    click(game_env, "tribal.seed_jar")
    assert relics_module().found_relics() == []


def test_looking_back_shows_eight_and_a_counter_and_tapping_fills_the_case(game_env):
    looking_back(game_env)
    finds = game_env.elements["relic-finds"]
    assert finds.innerHTML.count('class="relic-glow"') == 8 and "Tribal relics left: 8" in finds.innerHTML
    click(game_env, "agrarian.grain_scoop")  # not this era
    click(game_env, "tribal.seed_jar")
    click(game_env, "tribal.seed_jar")
    assert relics_module().found_relics() == ["tribal.seed_jar"]
    assert "Tribal relics left: 7" in finds.innerHTML and "Clay seed jar" in finds.innerHTML
    assert game_env.elements["museum-summary"].innerText == "Museum case: 1 of 64 relics"


def test_the_case_survives_leaving_the_look_back_and_a_save_round_trip(game_env):
    looking_back(game_env)
    click(game_env, "tribal.bone_whistle")
    module = game_env.module
    module.on_exit_revisit()
    data = module.get_state()
    assert data["ui"]["relics"] == ["tribal.bone_whistle"]
    assert module.load_state(data)
    assert relics_module().found_relics() == ["tribal.bone_whistle"]


def test_old_and_bad_saves_load(game_env):
    module = game_env.module
    old = module.get_state()
    assert "relics" not in old["ui"]
    assert module.load_state({**old, "ui": {**old["ui"], "relics": ["nope", 3, "tribal.seed_jar", "tribal.seed_jar"]}})
    assert relics_module().found_relics() == ["tribal.seed_jar"]
    assert module.load_state({**old, "ui": {**old["ui"], "relics": "x"}})


def test_every_relic_can_be_collected(game_env):
    module = game_env.module
    for era in list(relics.RELICS)[:-1]:
        looking_back(game_env, era)
        for row in relics.RELICS[era]:
            click(game_env, f"{era}.{row[0]}")
        module.on_exit_revisit()
    module.state.era = "relay"
    module.render()
    assert "has no Look Back" in game_env.elements["relic-finds"].innerHTML
    for row in relics.RELICS["relay"]:
        click(game_env, f"relay.{row[0]}")
    assert len(relics_module().found_relics()) == 64


def test_the_practice_sandbox_collects_nothing(game_env):
    looking_back(game_env)
    import continuum_runstate
    continuum_runstate.sandbox_active = True
    assert relics_module().open_era() is None
    continuum_runstate.sandbox_active = False
