"""R4-PX-30: three contact settings, each of them still deducible, and Standard unchanged."""
import json

import pytest

import achievements
import deduce
import deduce_bridge
import deduce_compound
import game
import levels

CHECK = {"pulse": deduce.determinate, "compound": deduce_compound.determinate, "bridge": deduce_bridge.determinate}


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


@pytest.mark.parametrize("planet", sorted(CHECK))
@pytest.mark.parametrize("setting", levels.SETTINGS)
def test_every_setting_stays_deducible(planet, setting):
    assert CHECK[planet](levels.scenes(planet, setting))


def test_settings_change_the_number_of_transmissions():
    for planet, standard in (("pulse", game.SCENES), ("compound", game.CSCENES), ("bridge", game.BSCENES)):
        assert levels.scenes(planet, "standard") == standard
        assert len(levels.scenes(planet, "sharp")) < len(standard) < len(levels.scenes(planet, "gentle"))
        assert levels.scenes(planet, "gentle")[:len(standard)] == standard


def test_gentle_never_shows_what_the_market_world_asks_for():
    seen = {item.label() for scene in levels.scenes("compound", "gentle") for item in scene.after.items}
    assert not {"big water", "big fire"} & seen
    for scene in levels.scenes("pulse", "gentle")[len(game.SCENES):]:
        assert not game.pulse_goal_met(scene.after)


def test_a_spare_sign_is_offered_only_in_sharp_and_no_world_reads_it():
    view = call(action="set_setting", setting="sharp", planet="pulse")
    assert view["contact_setting"] == "sharp" and view["scenes_total"] == 4
    game.state.contact["pulse"] = True
    out = call(action="open", planet="compound")
    assert out["decoys"] == ["x"] and "x" in out["components"]
    assert call(action="speak", planet="compound", glyph="xx")["reaction"]["understood"] is False
    assert call(action="open", planet="bridge")["decoys"] == ["r"]
    assert call(action="speak", planet="bridge", message="ko r")["reaction"]["understood"] is False
    assert call(action="set_setting", setting="standard", planet="compound")["decoys"] == []


def test_a_setting_is_kept_in_the_save_and_an_old_save_loads_unchanged():
    assert "setting" not in game.get_state()
    call(action="set_setting", setting="gentle")
    for _ in range(12):
        call(action="next_scene")
    saved = json.loads(json.dumps(game.get_state()))
    assert saved["setting"] == "gentle" and saved["scenes_seen"] == 8
    call(action="reset")
    game.load_state(saved)
    assert game.state.setting == "gentle" and game.state.scenes_seen == 8
    call(action="reset")
    game.load_state({"version": 3, "scenes_seen": 6, "setting": "nonsense"})
    assert game.state.setting == "standard" and game.state.scenes_seen == 6


def test_changing_setting_never_takes_a_mark_away_and_full_completion_stays_reachable():
    game.state.contact["pulse"] = True
    call(action="set_setting", setting="sharp")
    for _ in range(6):
        call(action="next_scene")
        call(action="next_scene", planet="compound")
    marks = lambda: achievements.earned(game.state, game.station, game.tray)
    assert "patient_listener" in marks()
    view = call(action="open")
    parts = {p["label"]: p for p in view["completion"]["parts"]}
    assert parts["Transmissions"]["done"] == 7
    view = call(action="set_setting", setting="gentle")
    assert "patient_listener" in marks()
    assert view["scenes_total"] == 8 and len(view["scenes"]) == 4
