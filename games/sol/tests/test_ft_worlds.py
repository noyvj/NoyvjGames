"""R4-SO-3 signature buildings."""
import json


def test_a_signature_building_only_touches_its_own_world(game_env):
    m = game_env.module
    assert json.loads(m.ft_action("signatures", "build", "Earth"))["ok"] is False
    game_env.earth["resource_count"] = 200
    before = m.generator_cost("Mars")
    assert json.loads(m.ft_action("signatures", "build", "Earth"))["ok"] is True
    assert game_env.earth["resource_count"] == 0
    assert m.factor("restore", "Earth") == 1.10 and m.factor("restore", "Mars") == 1.0
    assert m.generator_cost("Mars") == before
    assert m.get_state()["signatures"] == ["Earth"]
    m._do = None
    m.on_world_reset("Earth")
    assert "signatures" not in m.get_state()
