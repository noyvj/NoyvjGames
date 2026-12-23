"""GH-8 Bottleneck mode: throughput caps, widening, the backed-up display, and a level that can be solved at par."""
import itertools
import math

from .pagefiles import game_css


def start(env):
    env.module.on_puzzle_start("factory_floor")
    return env.chain


def click(env, element_id):
    env.elements[element_id].dispatch("click", None)


def test_the_mode_is_open_from_the_start_and_is_the_tenth_level(game_env):
    m = game_env.module
    assert m.PUZZLES[9]["id"] == "factory_floor" and m.PUZZLES[9]["kind"] == "mode"
    assert m.puzzle_unlocked("factory_floor")
    assert m.levels_view()["levels"][9]["requires_count"] == 0


def test_a_measure_over_its_cap_backs_up(game_env):
    chain = start(game_env)
    chain.funds = 300
    for _ in range(4):
        game_env.invest_circularity("recycle")
    assert chain.measure_supply("recycle") == 12.0 and chain.measure_overflow("recycle") == 8.0
    assert chain.internal_circular_supply() == 12.0
    el = game_env.elements
    assert "12 of 12 units pass, 8 backed up" in el["factory-recycle-text"].innerText
    assert el["factory-recycle-queue"].innerText == "\u25cf" * 4
    assert "backed-up" in el["loop-ring-node-recycle"].classList
    assert "backed-up" not in el["loop-ring-node-repair"].classList


def test_widening_lets_more_through_and_stops_at_four(game_env):
    chain = start(game_env)
    chain.funds = 500
    for _ in range(4):
        game_env.invest_circularity("recycle")
    for _ in range(6):
        click(game_env, "factory-recycle-widen")
    assert chain.widen["recycle"] == 4 and chain.throughput_cap("recycle") == 36.0
    assert chain.funds == 500 - 4 * 30 - 4 * 40 and chain.measure_overflow("recycle") == 0
    assert game_env.elements["factory-recycle-widen"].disabled


def test_ordinary_chains_have_no_cap(game_env):
    chain = game_env.chain
    chain.funds = 1000
    for _ in range(12):
        game_env.invest_circularity("recycle")
    assert chain.measure_supply("recycle") == 60.0 and chain.throughput_cap("recycle") is None
    assert chain.invest_widen("recycle") is False
    assert game_env.elements["puzzle-factory"].hidden is True
    start(game_env)
    assert game_env.elements["puzzle-factory"].hidden is False
    click(game_env, "puzzle-leave-button")
    assert game_env.elements["puzzle-factory"].hidden is True
    assert "backed-up" not in game_env.elements["loop-ring-node-recycle"].classList


def plans(env):
    """Every way to widen that can reach the target, as a shopping list: units first, then each widening and its units."""
    chain = start(env)
    measures = ("repair", "reuse", "recycle")
    for widths in itertools.product(range(5), repeat=3):
        caps = [12.0 + 6.0 * w for w in widths]
        if sum(caps) >= chain.target and sum(caps) - 6.0 < chain.target:
            yield dict(zip(measures, widths))


def cycles_for(env, widths, order):
    chain = start(env)
    want = {m: math.ceil((12.0 + 6.0 * widths[m]) / chain.supply_per_unit(m)) for m in widths}
    for cycle in range(1, chain.puzzle["limit"] + 1):
        for m in order:
            while True:
                if chain.circularity_investment[m] < want[m] and chain.measure_overflow(m) == 0 \
                        and chain.measure_supply(m) < chain.throughput_cap(m):
                    if not chain.invest_circularity(m):
                        break
                elif chain.widen[m] < widths[m]:
                    if not chain.invest_widen(m):
                        break
                else:
                    break
        env.advance_cycle()
        if chain.puzzle_outcome() == "won":
            return cycle
    return None


def test_the_factory_floor_can_be_solved_at_par(game_env):
    level = game_env.module.PUZZLE_BY_ID["factory_floor"]
    best = min(
        c for widths in list(plans(game_env)) for order in itertools.permutations(("repair", "reuse", "recycle"))
        if (c := cycles_for(game_env, widths, order)) is not None
    )
    assert best == level["par"] <= level["limit"]


def test_the_backed_up_look_stops_under_reduced_motion():
    css = game_css()
    assert ".loop-ring-node.backed-up" in css
    assert 'html[data-reduced-motion="true"] .loop-ring-node.backed-up { animation: none; }' in css
