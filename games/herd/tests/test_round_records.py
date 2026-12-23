import herd_model as m


def test_fresh_farm_round_records(game_env):
    """A fresh farm starts with one round record: [0, BASE_COUPLING_RATIO, 0.0]."""
    assert game_env.farm.round_records == [[0, game_env.module.BASE_COUPLING_RATIO, 0.0]]


def test_round_records_after_growth_and_advance(game_env):
    """Growing the herd twice and advancing a round appends a record matching current state."""
    game_env.grow_herd()
    game_env.grow_herd()
    game_env.advance_round()

    farm = game_env.farm
    assert len(farm.round_records) == len(farm.methane_history) == 2
    assert farm.round_records[1][0] == 2
    assert farm.round_records[1][1] == farm.coupling_ratio()
    assert farm.round_records[1][2] == farm.pressure_fraction()


def test_clone_farm_copies_round_records(game_env):
    """clone_farm copies round_records into a new list, not the same object."""
    game_env.grow_herd()
    game_env.advance_round()

    original = game_env.farm.round_records
    twin = m.clone_farm(game_env.farm)
    assert twin.round_records == original
    assert twin.round_records is not original


def test_fresh_save_has_no_round_records_key(game_env):
    """A farm that has not advanced writes no round_records key, so old and fresh saves stay identical."""
    assert "round_records" not in game_env.module.get_state()


def test_round_records_save_and_load_round_trip(game_env):
    """After two advances the save carries 3 records and loading it (twice) gives the same list."""
    game_env.grow_herd()
    game_env.advance_round()
    game_env.advance_round()
    state = game_env.module.get_state()
    assert len(state["round_records"]) == 3
    game_env.module.load_state(state)
    first = [list(r) for r in game_env.farm.round_records]
    assert first == state["round_records"]
    game_env.module.load_state(state)
    assert game_env.farm.round_records == first


def test_missing_round_records_are_padded_like_funds_history(game_env):
    """Deleting the key gives None for rounds already played and a real record for the current one."""
    game_env.grow_herd()
    game_env.advance_round()
    game_env.advance_round()
    state = game_env.module.get_state()
    del state["round_records"]
    game_env.module.load_state(state)
    records = game_env.farm.round_records
    assert records[0] is None and records[1] is None
    assert records[2] == [game_env.farm.herd_size, game_env.farm.coupling_ratio(), game_env.farm.pressure_fraction()]


def test_bad_round_record_entries_load_as_none(game_env):
    """A string, a wrong-length list, a bool or an out-of-range pressure in the save never crashes and loads as None."""
    game_env.grow_herd()
    game_env.advance_round()
    game_env.advance_round()
    state = game_env.module.get_state()
    good = state["round_records"][0]
    state["round_records"][1] = "x"
    game_env.module.load_state(state)
    assert game_env.farm.round_records[1] is None
    assert game_env.farm.round_records[0] == good and isinstance(game_env.farm.round_records[2], list)
    for bad in ([1, 0.8], [True, 0.8, 0.1], [1, 0.8, 2.0], [-1, 0.8, 0.1], [1, 0.0, 0.1]):
        state["round_records"][1] = bad
        game_env.module.load_state(state)
        assert game_env.farm.round_records[1] is None
