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
    assert m.album_sync()  # only the postcard
    assert m.album["gifts"] == set()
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


class _Click:
    def __init__(self, act):
        self.target = self
        self.act = act

    def closest(self, _selector):
        return self

    def getAttribute(self, _name):
        return self.act


def test_a_relief_run_is_free_and_builds_goodwill(game_env):
    m = game_env.module
    state = _state(game_env, "cryo")
    state.need_satisfaction = 0.1
    before = m.total_profit
    assert m.short_good("cryo") == m.ENERGY
    m.on_album_click(_Click("relief:cryo"))
    assert m.album["relief"]["colony"] == "cryo"
    assert not m.send_relief("cryo")  # one at a time
    game_env.tick(m.travel_ticks())
    assert m.album["relief"] is None
    assert m.album["goodwill"] == {"cryo": 1}
    assert state.need_satisfaction > 0.5
    assert m.total_profit == before
    assert m.goodwill_multiplier("cryo") == 1.01
    assert m.thank_you_note("cryo")


def test_relief_needs_a_shortage_and_goodwill_tops_out(game_env):
    m = game_env.module
    assert not m.send_relief("aurum")
    for _ in range(7):
        _state(game_env, "aurum").need_satisfaction = 0.0
        assert m.send_relief("aurum")
        game_env.tick(m.travel_ticks())
    assert m.album["goodwill"]["aurum"] == m.GOODWILL_MAX
    html_env = game_env.elements["album-toggle-button"]
    html_env.dispatch("click", None)
    assert "goodwill 5 of 5" in game_env.elements["album-body"].innerHTML


def test_relief_and_goodwill_save_and_load(game_env):
    m = game_env.module
    _state(game_env, "cryo").need_satisfaction = 0.0
    m.send_relief("cryo")
    m.album["goodwill"]["aurum"] = 2
    saved = m.get_state()
    m.album_clear()
    m.load_state(saved)
    assert m.album["relief"]["colony"] == "cryo"
    assert m.album["goodwill"] == {"aurum": 2}
    saved["album"]["relief"] = {"colony": "cryo", "good": "nothing", "left": -1}
    saved["album"]["goodwill"] = {"aurum": 99, "nowhere": 1}
    m.load_state(saved)
    assert m.album["relief"] is None and m.album["goodwill"] == {}


def test_a_developed_colony_sends_a_postcard_once(game_env):
    m = game_env.module
    assert m.postcards_held() == set()
    _state(game_env, "helion").development_level = 2
    lines = m.album_sync()
    assert lines and "Helion" in lines[0]
    assert m.album_sync() == []
    assert m.get_state()["album"]["postcards"] == ["helion"]
    game_env.elements["album-toggle-button"].dispatch("click", None)
    html = game_env.elements["album-body"].innerHTML
    assert "1 of 14" in html and "wears hats indoors" in html


def test_postcards_outlive_a_new_charter_and_every_colony_has_one(game_env):
    m = game_env.module
    assert set(m.POSTCARDS) == set(m.ALL_COLONIES)
    _state(game_env, "helion").development_level = 2
    kept = m.album_lifetime()  # banked even before a tick has collected it
    m.album_restore_lifetime(kept)
    assert m.album["postcards"] == {"helion"}
    saved = m.get_state()
    saved["album"]["postcards"] = ["helion", "nowhere", None]
    m.load_state(saved)
    assert m.album["postcards"] == {"helion"}


def test_an_automated_ship_wakes_a_mind_and_ten_runs_collects_it(game_env):
    m = game_env.module
    ship = m.ships["1"]
    assert m.minds_sync(m.ships.values()) == []
    ship.automated = True
    lines = m.minds_sync(m.ships.values())
    assert lines and m.album["aboard"]["1"][1] == 0
    mind = m.album["aboard"]["1"][0]
    assert not m.wake_another_mind("1")  # not known yet
    for _ in range(m.MIND_TRIPS):
        m.minds_note_delivery(ship)
    assert m.album["minds"] == {mind}
    assert m.minds_note_delivery(ship) == []
    m.on_album_click(_Click("mind:1"))
    assert m.album["aboard"]["1"] == [m.album["aboard"]["1"][0], 0]
    assert m.album["aboard"]["1"][0] != mind


def test_minds_save_load_and_carry_over(game_env):
    m = game_env.module
    m.album["minds"] = {"fig"}
    m.album["aboard"] = {"2": ["quill", 4]}
    saved = m.get_state()
    m.load_state(saved)
    assert m.album["minds"] == {"fig"} and m.album["aboard"] == {"2": ["quill", 4]}
    saved["album"]["aboard"] = {"2": ["nobody", 4], "3": ["quill", 99], "4": ["quill", 1], "9": ["fig", 1], "5": "x"}
    m.load_state(saved)
    assert m.album["aboard"] == {"3": ["quill", 0]}
    kept = m.album_lifetime()
    m.album_restore_lifetime(kept)
    assert m.album["minds"] == {"fig"} and m.album["aboard"] == {}
    game_env.elements["album-toggle-button"].dispatch("click", None)
    assert "1 of 14 collected" in game_env.elements["album-body"].innerHTML
