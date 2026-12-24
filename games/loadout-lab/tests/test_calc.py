"""The calculator: the order of the steps, the rounding, the Heat limit and every pair bonus, on builds worked out by hand."""

import calc
import parts
import rigs


def stats(code, rig="plain"):
    return calc.evaluate(code, rig)


def code(core, drive, frame, tool):
    return "".join(str(parts.BY_PART_ID[p][1]) for p in (core, drive, frame, tool))


def test_plain_numbers_add_up():
    out = stats(code("frost", "legs", "reed", "arm"))
    assert out == {"power": 3, "haul": 8, "speed": 13, "heat": 0, "mass": 7}      # Speed 11, then the Light pair (legs and reed) x1.25


def test_the_heat_limit_halves_speed_and_rounds_down():
    build = code("pile", "piston", "plate", "winch")    # Heat 17, under the limit; the warm room takes it to 22
    cool = stats(build)
    why = []
    hot = calc.evaluate(build, "warm", why)
    assert cool["heat"] == 17 and hot["heat"] == 22 and cool["speed"] == 4 and hot["speed"] == 2
    assert any(line.startswith("Too hot") for line in why)


def test_a_conversion_reads_the_numbers_after_the_bench_condition():
    build = code("frost", "tread", "cage", "winch")
    plain = stats(build)
    assert plain["haul"] == (8 + 12 + plain["mass"]) * 5 // 4      # Winch adds Mass, then the Cargo pair multiplies
    assert stats(build, "door")["haul"] == (1 + 5 + plain["mass"]) * 5 // 4


def test_every_pair_bonus_can_happen_and_three_beats_two():
    fired = set()
    for one in parts.all_codes():
        fired.update(pair["tag"] for pair, _names in calc.pairs_in(one))
    assert fired == {p["tag"] for p in parts.PAIRS}
    two = calc.evaluate(code("frost", "tread", "cage", "fan"), "plain")
    three = calc.evaluate(code("frost", "tread", "cage", "arm"), "plain")
    assert two["haul"] == 20 * 5 // 4 and three["haul"] == 26 * 2


def test_nothing_goes_below_zero_and_all_numbers_are_whole():
    for rig in rigs.RIGS:
        for row in calc.table(rig).values():
            assert all(isinstance(v, int) and v >= 0 for v in row.values()), rig


def test_a_part_build_works_with_empty_slots():
    assert calc.evaluate("----", "plain") == {s: 0 for s in parts.STATS}
    assert calc.evaluate("5---", "plain")["power"] == 14


def test_every_part_is_distinct_and_there_are_twenty_four():
    every = [p for slot in parts.SLOTS for p in parts.PARTS[slot]]
    assert len(every) == 24 and len({p["id"] for p in every}) == 24 and len({p["name"] for p in every}) == 24
    assert len(parts.all_codes()) == 1296


def test_every_bench_condition_is_put_into_words():
    for rig in rigs.RIGS:
        assert rigs.line(rig).endswith(".")


def test_meets_reads_all_three_kinds_of_requirement():
    row = {"power": 5, "haul": 9, "speed": 0, "heat": 2, "mass": 3}
    assert calc.meets(row, (("power", "eq", 5), ("haul", "min", 9), ("heat", "max", 2)))
    assert not calc.meets(row, (("power", "eq", 6),)) and not calc.meets(row, (("haul", "min", 10),)) and not calc.meets(row, (("mass", "max", 2),))
