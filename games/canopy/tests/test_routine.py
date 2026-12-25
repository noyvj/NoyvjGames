"""R4-PC-16: pick three chores; they tick off each visit and completed routines are counted."""
import json


def _card(m):
    return json.loads(m.routine_json())


def test_only_three_chores_can_be_picked(game_env):
    m = game_env.module
    for chore in ("tend", "replant", "water", "rings", "nonsense"):
        m.routine_toggle(chore)
    assert _card(m)["picked"] == ["tend", "replant", "water"]
    m.routine_toggle("tend")
    assert _card(m)["picked"] == ["replant", "water"]


def test_doing_the_chores_ticks_and_counts_once(game_env):
    m = game_env.module
    for chore in ("tend", "replant", "water"):
        m.routine_toggle(chore)
    game_env.select(0)
    game_env.clear()
    game_env.replant()
    assert _card(m)["routines"] == 0 and not _card(m)["complete"]
    assert m.tend_plot(0) is True
    card = _card(m)
    assert card["complete"] and card["routines"] == 1 and all(c["done"] for c in card["chores"] if c["picked"])
    m.routine_note("tend")
    assert _card(m)["routines"] == 1


def test_selecting_a_grown_plot_reads_its_rings(game_env):
    m = game_env.module
    m.plots[3].ticks_intact = m.MATURITY_TICKS
    game_env.select(3)
    assert "rings" in m.visit_done
