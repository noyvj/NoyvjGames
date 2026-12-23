"""FY-27: opt-in trading with computer neighbours: one fixed offer a round, a 2-unit link, settled at round end."""
import copy

from .test_compare_runs import _Click


def _quiet(state):
    state.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0)


def _quiet_funds(state, accept):
    """Funds after one quiet round, with or without the offer, from the same starting state."""
    other = copy.deepcopy(state)
    if accept:
        assert other.accept_offer()
    _quiet(other)
    return other


def test_off_by_default_and_nothing_is_saved_or_changed(game_env):
    g = game_env.module
    s = game_env.state
    assert s.neighbours_on is False and not s.accept_offer()
    assert not [k for k in g.get_state() if k.startswith("neighbour")]
    g.render()
    assert game_env.elements["neighbours-summary"].innerText == "Neighbour trading: off"


def test_offers_are_a_fixed_cycle_and_sales_stay_below_the_retail_price(game_env):
    g = game_env.module
    size = len(g.NEIGHBOUR_OFFERS)
    assert [g.neighbour_offer(r) for r in range(1, 20)] == [g.neighbour_offer(r + size) for r in range(1, 20)]
    assert all(price < 2 for _n, _k, price, _e in g.NEIGHBOUR_OFFERS)
    assert g.NEIGHBOUR_LINK == 20


def test_an_accepted_buy_offer_sells_spare_power_up_to_the_link(game_env):
    s = game_env.state
    s.set_neighbours(True)
    s.plant_counts["coal"] = 10  # 200 capacity, far more than demand
    plain, traded = _quiet_funds(s, False), _quiet_funds(s, True)
    assert traded.funds - plain.funds == 20 * 1.4
    assert traded.emissions == plain.emissions
    recap = traded.last_round_recap
    assert recap["neighbour_earned"] == 28 and recap["net"] == plain.last_round_recap["net"] + 28
    assert traded.funds_history[-1] == traded.funds
    assert "Sold 20 units to Northvale" in traded.neighbour_message
    assert traded.neighbour_accept_round == 0 and not traded.offer_accepted()


def test_an_accepted_sell_offer_covers_a_shortfall_and_brings_its_emissions(game_env):
    s = game_env.state
    s.set_neighbours(True)
    _quiet(s)  # round 2: Port Ellery sells gas-fired power at 1.2
    plain, traded = _quiet_funds(s, False), _quiet_funds(s, True)
    assert traded.funds - plain.funds == 20 * 2 - 20 * 1.2
    assert traded.emissions - plain.emissions == 20 * 1.5
    assert traded.neighbour_paid == 24 and traded.neighbour_deals == 1


def test_no_spare_power_means_no_sale(game_env):
    s = game_env.state
    s.set_neighbours(True)
    traded = _quiet_funds(s, True)  # round 1 buys, and nothing is built
    assert traded.neighbour_deals == 0 and "nothing went" in traded.neighbour_message


def test_accepting_twice_takes_it_back(game_env):
    s = game_env.state
    s.set_neighbours(True)
    assert s.accept_offer() and s.offer_accepted()
    assert s.accept_offer() and not s.offer_accepted()


def test_closed_in_challenges(game_env):
    g = game_env.module
    s = game_env.state
    s.set_neighbours(True)
    s.challenge = next(iter(g.CHALLENGES))
    assert not s.accept_offer() and not s.set_neighbours(True)
    g.render()
    assert "closed" in game_env.elements["neighbours-body"].innerHTML


def test_saves_round_trip_including_the_recap_line(game_env):
    g = game_env.module
    s = game_env.state
    s.set_neighbours(True)
    s.plant_counts["coal"] = 10
    s.accept_offer()
    _quiet(s)
    saved = copy.deepcopy(g.get_state())
    recap = saved["last_round_recap"]
    g._start_new_run()
    g.load_state(saved)
    loaded = game_env.state
    assert loaded.neighbours_on and loaded.neighbour_deals == 1 and loaded.neighbour_earned == 28
    assert loaded.last_round_recap["neighbour_earned"] == recap["neighbour_earned"]


def test_the_panel_turns_trading_on_and_accepts(game_env):
    g = game_env.module
    g.render()
    body = game_env.elements["neighbours-body"]
    body.dispatch("click", _Click("toggle"))
    assert game_env.state.neighbours_on and "offers to buy your spare power" in body.innerHTML
    body.dispatch("click", _Click("accept"))
    assert game_env.state.offer_accepted()
    assert "offer accepted" in game_env.elements["neighbours-summary"].innerText
    body.dispatch("click", _Click("nothing"))
    assert game_env.state.offer_accepted()


def test_the_round_recap_mentions_the_trade(game_env):
    g = game_env.module
    s = game_env.state
    s.set_neighbours(True)
    s.plant_counts["coal"] = 10
    s.accept_offer()
    _quiet(s)
    assert "Neighbour trading: +28" in g.round_recap_text()[1]
