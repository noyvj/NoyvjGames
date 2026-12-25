"""Night freight (R4-PE-4): a calm view that follows one ship."""


def _open(env):
    env.elements["night-toggle-button"].dispatch("click", None)


def test_it_opens_quiet_and_needs_no_click_to_follow_a_ship(game_env):
    _open(game_env)
    assert not game_env.elements["night-panel"].hidden
    assert "docked" in game_env.elements["night-caption"].innerText
    game_env.load("1")
    game_env.depart("ferrum", "1")
    game_env.tick(1)
    assert game_env.elements["night-caption"].innerText.startswith("Ship 1 is carrying")
    assert "night-dot" in game_env.elements["night-view"].innerHTML
    game_env.tick(1)
    assert "night-ship--glide" in game_env.elements["night-view"].innerHTML


def test_it_moves_on_by_itself_and_the_button_picks_another(game_env):
    m = game_env.module
    _open(game_env)
    game_env.load("1")
    game_env.depart("ferrum", "1")
    game_env.load("2")
    game_env.depart("ferrum", "2")
    m.render_night()
    assert m.night_ship == "1" and not game_env.elements["night-next-button"].disabled
    game_env.elements["night-next-button"].dispatch("click", None)
    assert m.night_ship == "2"
    game_env.elements["night-next-button"].dispatch("click", None)
    assert m.night_ship == "1"
    m.ships["1"].location = "ferrum"  # it has docked
    m.render_night()
    assert m.night_ship == "2"


def test_it_changes_nothing_in_the_game_and_is_not_saved(game_env):
    m = game_env.module
    before = m.get_state()
    _open(game_env)
    assert m.get_state() == before
    _open(game_env)
    assert game_env.elements["night-panel"].hidden
