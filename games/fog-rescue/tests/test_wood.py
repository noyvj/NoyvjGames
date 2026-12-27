"""Golden walks: what each kind of creature does on small boards. The letters are listed at the top of wood.py."""

import wood


def make(rows, glow=4, reach=4, names=()):
    return wood.Wood({"id": "t", "map": rows, "glow": glow, "reach": reach, "names": names})


def lamp(wd, col, row):
    return wd.lanterns.index(row * wd.w + col)


def at(wd, col, row):
    return row * wd.w + col


def test_the_fawn_walks_all_the_way_along_the_path_and_round_trees():
    wd = make([".#...", "f#.*.", "...#.", "@...H"], glow=8, reach=8)
    state, trails = wd.light(wd.first_state(), lamp(wd, 3, 1))
    assert state[1] == at(wd, 3, 1)
    assert [wd.name_of(c) for c in trails[0]] == ["A3", "B3", "C3", "C2", "D2"]


def test_a_creature_that_cannot_see_the_light_stays():
    wd = make(["f...*", "#####", "@...H"], glow=4, reach=4)
    assert wd.light(wd.first_state(), 0) is None            # the lower lantern row is cut off from the upper one
    wd = make(["f....*", "@....H"], glow=2, reach=9)
    state, trails = wd.light(wd.first_state(), lamp(wd, 5, 0))
    assert state[1] == at(wd, 0, 0) and trails[0] == ()


def test_the_traveller_walks_three_steps_at_most():
    wd = make(["t....*", "@....H"], glow=9, reach=9, names=("bryn",))
    state, trails = wd.light(wd.first_state(), lamp(wd, 5, 0))
    assert state[1] == at(wd, 3, 0) and len(trails[0]) == 3


def test_anyone_who_steps_onto_the_cabin_stays_there():
    wd = make(["f.H.*", "@...."], glow=9, reach=9)
    state, trails = wd.light(wd.first_state(), lamp(wd, 4, 0))
    assert state[1] == wd.cabin and len(trails[0]) == 2
    assert wd.home(state)
    again = wd.light(state, lamp(wd, 0, 1))[0]
    assert again[1] == wd.cabin


def test_the_owl_glides_over_trees_but_only_from_two_tiles():
    wd = make(["o#*", "...", "@.H"], glow=9, reach=9)
    state, trails = wd.light(wd.first_state(), lamp(wd, 2, 0))
    assert state[1] == at(wd, 2, 0) and len(trails[0]) == 1          # straight over the tree
    wd = make(["o##*", "....", "@..H"], glow=9, reach=9)
    state, _ = wd.light(wd.first_state(), lamp(wd, 3, 0))
    assert state[1] == at(wd, 0, 0)                                  # three tiles is too far


def test_the_fox_stops_two_steps_short_and_backs_away_from_a_close_lamp():
    wd = make(["x.....*", "@.....H"], glow=9, reach=9)
    state, trails = wd.light(wd.first_state(), lamp(wd, 6, 0))
    assert state[1] == at(wd, 4, 0) and len(trails[0]) == 4
    wd = make([".x*....", "......H", "@......"], glow=9, reach=9)
    state, _ = wd.light(wd.first_state(), lamp(wd, 2, 0))
    assert wd.dist[state[1]][wd.lanterns[lamp(wd, 2, 0)]] == 2


def test_a_cornered_fox_stays_where_it_is():
    wd = make(["x*#.", "##..", "@..H"], glow=9, reach=9)
    assert wd.back_off(at(wd, 0, 0), wd.lanterns[0]) == []


def test_the_lamb_ignores_lamps_and_follows_the_nearest_other_after_they_move():
    wd = make(["l..f..*", "......H", "@......"], glow=4, reach=9)
    state, trails = wd.light(wd.first_state(), lamp(wd, 6, 0))
    fawn = state[1 + wd.kinds.index("fawn")]
    assert fawn == at(wd, 6, 0)
    assert state[1 + wd.kinds.index("lamb")] == at(wd, 0, 0), "the fawn walked out of earshot"
    wd = make(["l.f..*", ".....H", "@....."], glow=5, reach=9)
    state, _ = wd.light(wd.first_state(), lamp(wd, 5, 0))
    assert state[1] == state[2] == at(wd, 5, 0)


def test_a_lamb_follows_the_nearest_and_the_first_on_a_tie():
    wd = make(["f.l.t", "@...H"], glow=4, reach=9, names=("tam",))
    assert wd.kinds == ["fawn", "lamb", "traveller"]
    assert wd.followed(1, list(wd.starts)) == 0


def test_two_lambs_do_not_follow_each_other():
    wd = make(["ll...", "@...H"])
    assert wd.followed(0, list(wd.starts)) is None


def test_the_flame_only_jumps_as_far_as_its_reach():
    wd = make(["@..*....*", "f.......H"], reach=3)
    first = wd.first_state()
    assert wd.light(first, lamp(wd, 3, 0)) is not None
    assert wd.light(first, lamp(wd, 8, 0)) is None
    assert wd.light(first, first[0]) is None, "the flame has to move"
    assert wd.light(first, 99) is None and wd.light(first, "1") is None


def test_a_walk_is_the_same_every_time():
    rows = ["o.f.*", "#x..l", "@.#.H", "t...*"]
    one = make(rows, reach=6, names=("mags",))  # reach 4 leaves the flame nowhere to go on this board
    two = make(rows, reach=6, names=("mags",))
    state = one.first_state()
    assert one.links[state[0]]
    for n in one.links[state[0]]:
        assert one.light(state, n) == two.light(state, n)
