"""R4-PS-12 Mastery web."""
import json


def test_points_from_achievements_and_visits_buy_lasting_nodes_in_order(game_env):
    m = game_env.module
    data = json.loads(m.ft_data("mastery"))
    assert data["total"] == 30 and data["points"] == 1  # Earth
    assert json.loads(m.ft_action("mastery", "take", "drill2"))["ok"] is False
    assert json.loads(m.ft_action("mastery", "take", "drill1"))["ok"] is True
    assert m.factor("yield", "Earth") == 1.02 and json.loads(m.ft_data("mastery"))["points"] == 0
    assert json.loads(m.ft_action("mastery", "take", "moss1"))["ok"] is False
    game_env.earth.update(resource_count=5, generator_count=1)
    assert json.loads(m.ft_data("mastery"))["points"] >= 2
    saved = m.get_state()
    m.on_prestige()
    assert m.get_state()["mastery_nodes"] == saved["mastery_nodes"] == ["drill1"]
