"""QI-56: watch mode plays a copy. The real settlement, its save and the browser's storage are never touched."""

import json
import sys
import types

import doctrines
import save
import transition
import watch


def _dump(data):
    return json.dumps(data, sort_keys=True)


def test_the_caretaker_grows_a_settlement_into_later_eras_on_ordinary_rules():
    campaign = save.Campaign()
    campaign.log.bootstrap(campaign.state, campaign.tree, campaign.tree.effects())
    for _season in range(350):
        effects = doctrines.apply_effects(campaign.tree.effects(), campaign.ui)
        watch.tend(campaign.state, campaign.tree, effects, campaign.ui)
        state = campaign.state
        assert state.assigned_workers() <= state.population
        assert all(amount >= 0 for amount in state.resources.values())
        state.advance_season(doctrines.apply_effects(campaign.tree.effects(), campaign.ui))
        transition.attempt_transition(campaign)
    assert campaign.state.era == "digital"
    assert campaign.state.population >= 100 and campaign.state.fed_fraction == 1.0


def test_watching_leaves_the_real_game_exactly_as_it_was(game_env):
    game = game_env.module
    game_env.assign("keepers")
    game_env.advance_season(3)
    before = _dump(game.get_state())
    stored = {"kept": "as it was"}
    sys.modules["js"].window = types.SimpleNamespace(
        localStorage=types.SimpleNamespace(getItem=stored.get, setItem=stored.__setitem__))
    assert game.watch_start() is True and game.watch_is_active() is True
    assert game.sandbox_is_active() is False  # no sandbox banner and no sandbox help
    for _season in range(120):
        assert game.watch_step()
        assert _dump(game.get_state()) == before  # a save or autosave while watching is the real game
    assert game.state.season > 100 and game.state.era != "tribal"  # the copy really did play
    assert game.watch_stop() is True
    assert game.watch_is_active() is False and game.sim_speed == 0
    assert _dump(game.get_state()) == before
    assert game.watch_step() == ""
    assert stored == {"kept": "as it was"}


def test_the_copy_gets_no_sandbox_help(game_env):
    game = game_env.module
    game.watch_start()
    game.state.resources["materials"] = 1.0
    game.render()
    assert game.state.resources["materials"] == 1.0
    game.watch_stop()


def test_loading_a_save_or_opening_the_sandbox_ends_watching(game_env):
    game = game_env.module
    saved = game.get_state()
    game.watch_start()
    game.watch_step()
    assert game.load_state(json.loads(json.dumps(saved))) is True
    assert game.watch_is_active() is False
    before = _dump(game.get_state())
    game.watch_start()
    game.watch_step()
    assert game.sandbox_enter() is True
    assert game.sandbox_is_active() is True and game.watch_is_active() is False
    assert game.sandbox_leave() is True
    assert _dump(game.get_state()) == before


def test_starting_from_the_sandbox_watches_the_real_game(game_env):
    game = game_env.module
    before = _dump(game.get_state())
    game.sandbox_enter()
    game.state.population = 40
    assert game.watch_start() is True
    assert game.state.population < 40
    game.watch_stop()
    assert game.sandbox_active is False
    assert _dump(game.get_state()) == before
