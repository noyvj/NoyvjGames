from content import CONTENT
from run import SALVAGE, Run, ring_problem

STARTERS = {m["id"] for m in CONTENT.module_rows if m["starter"]}
RING = CONTENT.ships["wren"]["default"]


def test_ring_rules():
    assert ring_problem(RING, "wren", STARTERS) == ""
    assert "needs 6" in ring_problem(RING[:5], "wren", STARTERS)
    assert "only two" in ring_problem(["laser"] * 3 + ["shield"] * 2 + ["repair"], "wren", STARTERS).lower()
    assert "do not have" in ring_problem(["missile"] + RING[1:], "wren", STARTERS)


def test_refit_engage_and_restore_point():
    run = Run("s01", "wren", RING)
    assert run.phase == "refit" and not run.fire()
    assert run.refit_swap(0, 5) and run.ring[0] == "repair"
    assert run.refit_set(0, "laser", STARTERS), "a third laser is refused"
    assert run.engage() and run.phase == "fight" and not run.refit_swap(0, 1)
    assert run.fire(True)
    assert run.retry()
    assert run.phase == "refit" and run.fight is None and run.turns == 0 and run.peak_heat == 0 and run.hull == 32


def test_reset_turn_puts_swaps_back():
    run = Run("s01", "wren", RING)
    run.engage()
    before = [s[0] for s in run.fight.ring]
    assert not run.reset_turn()
    run.swap(0)
    run.swap(2)
    assert run.reset_turn() and [s[0] for s in run.fight.ring] == before and run.fight.swaps_used == 0


def win(run):
    run.engage()
    run.fight.enemy_hp = 1
    run.fight.ring[0][0] = "laser"
    run.fire()


def test_fights_follow_on_with_salvage_and_the_ring_you_left():
    run = Run("s01", "wren", RING)
    run.hull = 20
    win(run)
    assert run.index == 1 and run.phase == "refit" and run.hull == 20 + SALVAGE and run.turns == 1
    win(run)
    win(run)
    assert run.phase == "cleared" and run.turns == 3


def test_score_medals_and_difficulty_factor():
    run = Run("s01", "wren", RING)
    for _ in range(3):
        win(run)
    assert run.medals() == ["clear", "quick", "cool"]
    par = CONTENT.sectors["s01"]["par"]
    plain = 300 + 5 * run.hull + 10 * (par - 3) + 50
    assert run.score() == plain == sum(p for _l, p in run.score_lines())
    run.difficulty = "hard"
    assert run.score() == plain * 5 // 4
    run.difficulty = "easy"
    assert run.score() == plain * 4 // 5
    run.peak_heat, run.turns, run.meltdowns = 7, par + 1, 1
    assert run.medals() == ["clear"]


def test_losing_costs_nothing():
    run = Run("s01", "wren", RING)
    run.hull = 3
    run.engage()
    run.fire()
    assert run.phase == "lost" and run.medals() == [] and run.score() == 0
    assert run.retry() and run.hull == 3 and run.turns == 0


def test_saved_run_round_trip_and_refusals():
    run = Run("s02", "wren", RING, "hard")
    run.engage()
    run.swap(1)
    run.fire(True)
    again = Run.from_data(run.to_data(), STARTERS)
    assert again.to_data() == run.to_data()
    for change in ({"sector": "nope"}, {"ship": "heron"}, {"index": 9}, {"hull": -1}, {"ring": ["missile"] * 6}, {"phase": "x"}):
        data = dict(run.to_data(), **change)
        assert Run.from_data(data, STARTERS) is None, change
    broken = dict(run.to_data(), fight={"junk": 1})
    assert Run.from_data(broken, STARTERS).phase == "refit"


def test_undo_takes_back_one_swap_even_after_a_load():
    run = Run("s01", "wren", RING)
    run.engage()
    start = [s[0] for s in run.fight.ring]
    assert not run.undo_swap()
    run.swap(0)
    once = [s[0] for s in run.fight.ring]
    run.swap(3)
    loaded = Run.from_data(run.to_data(), STARTERS)
    assert loaded.undo_swap() and [s[0] for s in loaded.fight.ring] == once and loaded.fight.swaps_used == 1
    assert loaded.reset_turn() and [s[0] for s in loaded.fight.ring] == start and loaded.fight.swaps_used == 0


def test_a_save_without_a_swap_list_still_loads_and_gives_no_swaps_back():
    run = Run("s01", "wren", RING)
    run.engage()
    run.swap(0)
    data = run.to_data()
    del data["swapped"]
    loaded = Run.from_data(data, STARTERS)
    assert loaded.phase == "fight" and loaded.fight.swaps_used == 1
    assert not loaded.undo_swap() and not loaded.reset_turn()
