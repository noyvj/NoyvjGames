"""R4-PS-26 transfer windows."""
import json


def test_every_destination_has_a_window_within_one_cycle_and_booking_cheapens_shipments(game_env):
    m = game_env.module
    for to in m.AU:
        cycle = m.figures(to)[2]
        assert any(abs(m.gap(to, day)) <= m.TOLERANCE for day in range(int(cycle) + 2)), to
    assert round(m.figures("Mars")[1]) == 44 and 255 < m.figures("Mars")[0] * 365.25 < 262
    day = next(d for d in range(900) if abs(m.gap("Mars", d)) <= 1)
    assert json.loads(m.ft_action("windows", "book", ""))["ok"] is False
    for step in (100, 10, 1):
        while day - json.loads(m.ft_data("windows"))["day"] >= step:
            m.ft_action("windows", "step", str(step))
    assert json.loads(m.ft_action("windows", "book", ""))["ok"] is True
    assert m.depot_keep() == 0.85 or abs(m.depot_keep() - 0.85) < 1e-9
    m.runstate.unlocked_bodies = {"Mars"}
    game_env.earth["resource_count"] = 40
    for _ in range(3):
        m.ft_action("depot", "park", "Earth:10")
    assert abs(m.depot_keep() - 0.70) < 1e-9


def test_live_distances_are_taken_only_when_plausible(game_env):
    m = game_env.module
    m.ft_action("windows", "distances", "Mars=1.5237;Venus=99;junk=1;Saturn=abc")
    assert m.live == {"Mars": 1.5237}
