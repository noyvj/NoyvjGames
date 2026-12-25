"""R4-CA-5: a meadow strip on a cleared plot: quick, good for wildlife, little value."""


def _plant(game_env, index, species):
    game_env.select(index)
    game_env.clear()
    game_env.module.runstate.species_choice = species
    game_env.replant()


def test_a_meadow_is_quicker_richer_in_life_and_poorer_in_value(game_env):
    m = game_env.module
    _plant(game_env, 0, "meadow")
    _plant(game_env, 14, "standard")
    meadow, tree = m.plots[0], m.plots[14]
    assert meadow.species == "meadow" and meadow.replant_ticks_remaining < tree.replant_ticks_remaining
    game_env.tick(40)
    assert meadow.value < tree.value / 2 and meadow.biodiversity > tree.biodiversity
    assert game_env.elements["plot-0"].innerText.startswith("\U0001F33C")


def test_a_meadow_is_not_a_tree_species(game_env):
    m = game_env.module
    _plant(game_env, 0, "meadow")
    _plant(game_env, 14, "oak")
    game_env.tick(30)
    assert m.mixed_forest_multiplier() == 1.0
    for index in range(20, 26):
        _plant(game_env, index, "meadow")
    game_env.tick(30)
    assert all(0 not in patch and 20 not in patch for patch in m.species_patches())


def test_it_saves_and_loads(game_env):
    m = game_env.module
    _plant(game_env, 0, "meadow")
    state = m.get_state()
    m.reset_session()
    m.load_state(state)
    assert m.plots[0].species == "meadow"
