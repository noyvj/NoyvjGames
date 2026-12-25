"""R4-PI-25: the boatyard."""


def click(env, action, arg=""):
    handled, sentence = env.module.handle_harbour(action, arg)
    env.module.render()
    return handled, sentence


def test_six_boats_each_with_exactly_one_fitting_part_per_need(game_env):
    m = game_env.module
    assert len(m.YARD_BOATS) == 6 and len({b[0] for b in m.YARD_BOATS}) == 6
    for boat in m.YARD_BOATS:
        assert boat[5] and set(boat[4]) == set(m.NEEDS)
        for need in m.NEEDS:
            assert sum(m.passes(boat[3], value) for _w, value in boat[4][need]) == 1


def test_wrong_parts_are_named_and_right_ones_restore_the_boat(game_env):
    m = game_env.module
    for i, boat in enumerate(m.YARD_BOATS):
        click(game_env, "boatyard:boat", str(i))
        right = m.answer(boat)
        assert click(game_env, "boatyard:check")[1] == ""
        for need in m.NEEDS:
            click(game_env, "boatyard:fit", f"{need}.{1 - right[need] if need == 'mast' else right[need]}")
        assert "the mast breaks" in click(game_env, "boatyard:check")[1]
        click(game_env, "boatyard:fit", f"mast.{right['mast']}")
        assert click(game_env, "boatyard:check")[1].endswith(boat[5])
    assert len(m.keep_ids("boatyard")) == 6


def test_shelf_travels_in_a_save_and_old_saves_load(game_env):
    m = game_env.module
    for need, i in m.answer(m.YARD_BOATS[0]).items():
        click(game_env, "boatyard:fit", f"{need}.{i}")
    click(game_env, "boatyard:check")
    data = m.get_state()
    assert data["keep"]["boatyard"] == ["teal"]
    m.load_state({k: v for k, v in data.items() if k != "keep"})
    assert "harbour" not in m.get_state()
