"""R4-PG-20: three slots per plant type, parts opened by fixed milestones."""
import pytest

from .deck_helpers import body, press, quiet_round


def test_three_parts_per_slot_and_a_milestone_each(game_env):
    m = game_env.module
    for slot, _name in m.SLOTS:
        assert sum(1 for part in m.PARTS.values() if part[0] == slot) == 3
    assert all(part[7] for part in m.PARTS.values())
    assert m.parts_found() == 0 and m.state.parts == {}


def test_parts_open_at_milestones_and_stay_open(game_env):
    m = game_env.module
    for _ in range(3):
        game_env.build("coal")
    assert m.part_unlocked("fittings") and not m.part_unlocked("meter")
    m.state = m.GridState()
    assert m.part_unlocked("fittings")


def test_every_part_can_be_unlocked(game_env):
    m = game_env.module
    state = m.state
    state.cumulative_built.update({"solar": 3})
    state.plant_counts.update({"solar": 5})
    state.round_number, state.maintenance_actions_count = 25, 4
    assert m.parts_found() == len(m.PARTS)


def test_fit_from_the_panel_and_output_rises(game_env):
    m = game_env.module
    for _ in range(3):
        game_env.build("solar")
    m.render()
    before = m.state.effective_capacity_for_revenue()
    press(game_env, "parts-panel", "parts-equip", "fittings")
    assert m.state.parts == {"solar": {"output": "fittings"}}
    assert m.state.effective_capacity_for_revenue() == pytest.approx(before * 1.03)
    assert "Polished fittings" in body(game_env, "parts-panel")
    press(game_env, "parts-panel", "parts-equip", "fittings")
    assert m.state.parts == {}


def test_slots_and_plant_types_are_checked(game_env):
    m = game_env.module
    state = m.state
    assert not m.equip_part(state, "solar", "extra", "filter")  # fossil only
    assert not m.equip_part(state, "battery", "output", "fittings")
    assert not m.equip_part(state, "coal", "care", "fittings")
    assert m.equip_part(state, "coal", "extra", "filter")


def test_age_money_and_emissions_effects(game_env):
    m = game_env.module
    plain, fitted = m.GridState(), m.GridState()
    for state in (plain, fitted):
        state.plant_counts["coal"] = 5
    m.equip_part(fitted, "coal", "care", "mast")
    m.equip_part(fitted, "coal", "extra", "filter")
    for state in (plain, fitted):
        quiet_round(state)
    assert fitted.plant_age["coal"] == plain.plant_age["coal"] - 0.4
    assert fitted.emissions == plain.emissions * 0.9 and fitted.emissions_history[-1] == fitted.emissions
    money = m.GridState()
    money.plant_counts["solar"] = 4
    m.equip_part(money, "solar", "extra", "meter")
    funds = money.funds
    quiet_round(money)
    assert money.funds == funds + money.last_round_recap["base_revenue"] + 2
    assert money.last_round_recap["parts_income"] == 2


def test_parts_save_load_and_no_effect_on_an_untouched_save(game_env):
    m = game_env.module
    assert "parts" not in m.get_state()
    m.equip_part(m.state, "wind", "care", "grease")
    saved = m.get_state()
    saved["parts"]["wind"]["output"] = "nonsense"
    m.state = m.GridState()
    m.load_state(saved)
    assert m.state.parts == {"wind": {"care": "grease"}}
