"""The colony album: wishlists and gifts (R4-PE-1)."""


def _state(env, colony_id):
    return env.module.colony_states[colony_id]


def test_a_delivery_fills_wishes_and_counts_visits(game_env):
    m = game_env.module
    ship = m.ships["1"]
    ship.automated = True
    state = _state(game_env, "ferrum")
    state.need_satisfaction = 1.0
    lines = m.album_note_delivery(ship, "ferrum", m.ORE, 14)
    assert lines  # the big load
    assert 1 in m.wishes_done("ferrum")
    assert m.album["wishes"]["ferrum"]["count"] == 1
    assert m.album["wishes"]["ferrum"]["ships"] == {"1"}


def test_a_good_the_colony_does_not_want_counts_nothing(game_env):
    m = game_env.module
    assert m.album_note_delivery(m.ships["1"], "ferrum", m.WATER, 20) == []
    assert m.album["wishes"] == {}


def test_every_colony_has_three_different_wishes_and_a_gift(game_env):
    m = game_env.module
    assert set(m.WISHLISTS) == set(m.ALL_COLONIES) == set(m.GIFTS)
    for colony_id, wishes in m.WISHLISTS.items():
        assert len({kind for kind, _n in wishes}) == 3, colony_id


def test_the_gift_needs_all_three_wishes_and_level_five(game_env):
    m = game_env.module
    state = _state(game_env, "ferrum")
    m.album["wishes"]["ferrum"] = {"done": {0, 1, 2}, "ships": {"1"}, "count": 10}
    assert m.album_sync() == []
    state.development_level = 2
    state.cumulative_delivered = m.development_threshold() * 2
    assert m.colony_level("ferrum") == 3
    assert m.album_sync() == []
    state.cumulative_delivered = m.development_threshold() * 4
    assert m.colony_level("ferrum") == 5
    assert m.album_sync()
    assert "ferrum" in m.album["gifts"]
    assert m.album_sync() == []


def test_the_panel_lists_wishes_and_goal(game_env):
    game_env.elements["album-toggle-button"].dispatch("click", None)
    html = game_env.elements["album-body"].innerHTML
    assert not game_env.elements["album-panel"].hidden
    assert html.count('class="album-card"') == 5
    assert "level 5" in html and "Wanted:" in html
    game_env.elements["album-toggle-button"].dispatch("click", None)
    assert game_env.elements["album-panel"].hidden


def test_album_saves_and_loads_and_old_saves_have_none(game_env):
    m = game_env.module
    old = m.get_state()
    assert "album" not in old
    m.album["gifts"].add("aurum")
    m.album["wishes"]["cryo"] = {"done": {1}, "ships": {"2"}, "count": 3}
    saved = m.get_state()
    assert saved["album"]["gifts"] == ["aurum"]
    m.load_state(old)
    assert m.album["gifts"] == set() and m.album["wishes"] == {}
    m.load_state(saved)
    assert m.album["gifts"] == {"aurum"}
    assert m.wishes_done("cryo") == {1}


def test_a_tampered_album_is_cleaned(game_env):
    m = game_env.module
    data = m.get_state()
    data["album"] = {"gifts": ["nowhere", 3, "aurum"], "wishes": {
        "nowhere": {"count": 1}, "cryo": {"count": True}, "ferrum": {"count": 2, "done": [9, "1", 2], "ships": ["7", 1, "3"]}}}
    m.load_state(data)
    assert m.album["gifts"] == {"aurum"}
    assert list(m.album["wishes"]) == ["ferrum"]
    assert m.album["wishes"]["ferrum"]["done"] == {2}
    assert m.album["wishes"]["ferrum"]["ships"] == {"3"}


def test_gifts_survive_a_new_charter_but_wish_progress_does_not(game_env):
    m = game_env.module
    m.album["gifts"].add("aurum")
    m.album["wishes"]["cryo"] = {"done": {1}, "ships": {"2"}, "count": 3}
    kept = m.album_lifetime()
    m.album_restore_lifetime(kept)
    assert m.album["gifts"] == {"aurum"} and m.album["wishes"] == {}
