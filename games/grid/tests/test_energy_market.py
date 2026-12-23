"""GC-18 energy market: a seeded random-walk spot price, a four-round contract that locks a price and adds a 10% delivery
bonus, riding the spot price instead, saves, and that the market off changes no number."""
import copy
import json
from pathlib import Path

from .pagefiles import page_text

QUIET = dict(rng=lambda: 1.0, age_rng=lambda: 1.0, weather_rng=lambda: 0.5)


def _grid(game_env, market=True):
    s = game_env.state
    s.market_enabled = market
    s.plant_counts["coal"] = 10  # 200 capacity against demand 100
    s.funds = 0
    return s


def test_market_off_changes_no_number_and_saves_nothing(game_env):
    assert not {"market_enabled", "market_price", "market_contract", "market_history"} & set(game_env.module.get_state())
    s = _grid(game_env, market=False)
    s.market_price = 1.5  # even a stray price is ignored while off
    s.advance_round(**QUIET)
    assert s.funds == 100 * 2
    assert s.market_history == [] and s.market_price == 1.5  # the walk does not run while off


def test_revenue_follows_the_spot_price(game_env):
    s = _grid(game_env)
    s.market_price = 1.5
    s.advance_round(**QUIET)
    assert s.funds == 100 * 2 * 1.5


def test_the_price_walks_a_little_each_round_stays_in_range_and_is_seeded(game_env):
    s = _grid(game_env)
    prices = []
    for _ in range(40):
        s.advance_round(**QUIET)
        prices.append(s.market_price)
        assert 0.6 <= s.market_price <= 1.6
    assert all(abs(b - a) <= 0.21 for a, b in zip([1.0] + prices, prices))
    assert len(set(prices)) > 5
    t = game_env.module.GridState()
    t.seed = s.seed
    t.market_enabled = True
    t.plant_counts["coal"] = 10
    replay = []
    for _ in range(40):
        t.advance_round(**QUIET)
        replay.append(t.market_price)
    assert replay == prices
    assert s.market_history == [round(p, 2) for p in ([1.0] + prices)[-9:-1]]


def test_a_contract_locks_the_price_adds_the_bonus_and_ends_after_four_rounds(game_env):
    s = _grid(game_env)
    s.market_price = 1.2
    assert s.sign_contract() is True and s.sign_contract() is False
    assert s.market_contract == {"price": 1.2, "left": 4}
    s.advance_round(**QUIET)
    assert round(s.funds, 6) == round(100 * 2 * 1.2 * 1.1, 6)
    assert s.market_contract["left"] == 3
    for _ in range(3):
        s.advance_round(**QUIET)
    assert s.market_contract is None and s.can_sign_contract() is True


def test_no_bonus_when_demand_is_not_met_but_nothing_is_taken_away(game_env):
    s = game_env.state
    s.market_enabled = True
    s.plant_counts["coal"] = 2  # 40 against 100
    s.market_price = 1.0
    s.funds = 0
    s.sign_contract()
    s.advance_round(**QUIET)
    assert s.funds == 40 * 2 * 1.0  # locked price, no 10% bonus, no penalty
    assert s.market_contract["left"] == 3


def test_the_running_gain_of_contracts_over_the_spot_price(game_env):
    s = _grid(game_env)
    s.market_price = 1.2
    s.sign_contract()
    s.advance_round(**QUIET)  # locked 1.2 x 1.1 against a spot that was 1.2
    assert round(s.market_contract_earned, 6) == round(200 * (1.2 * 1.1 - 1.2), 6)
    assert s.market_contract_cost == 0.0
    t = game_env.module.GridState()
    t.market_enabled = True
    t.plant_counts["coal"] = 10
    t.funds = 0
    t.market_price = 1.2
    t.sign_contract()
    t.market_price = 1.5  # the spot price jumped after signing: the lock now earns less than riding it
    t.market_contract["price"] = 1.0
    t.advance_round(**QUIET)
    assert t.market_contract_cost > 0 and t.market_contract_earned == 0.0


def test_contracts_cannot_be_signed_with_the_market_off(game_env):
    s = _grid(game_env, market=False)
    assert s.can_sign_contract() is False and s.sign_contract() is False and s.market_contract is None


def test_market_state_round_trips_and_bad_values_fall_back(game_env):
    m = game_env.module
    s = _grid(game_env)
    s.market_price = 1.25
    s.sign_contract()
    s.advance_round(**QUIET)
    data = m.get_state()
    assert data["market_enabled"] is True and data["market_contract"]["left"] == 3
    saved = (s.market_price, dict(s.market_contract), list(s.market_history), s.market_contract_earned, s.market_contract_cost)
    s.market_enabled, s.market_contract, s.market_price, s.market_history = False, None, 1.0, []
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert (m.state.market_price, m.state.market_contract, m.state.market_history, m.state.market_contract_earned, m.state.market_contract_cost) == saved
    bad = copy.deepcopy(data)
    bad.update({"market_price": 99, "market_contract": {"price": 5, "left": 2}, "market_history": ["a", 1.0, 9], "market_enabled": 1})
    m.load_state(bad)
    assert (m.state.market_price, m.state.market_contract, m.state.market_history, m.state.market_enabled) == (1.6, None, [1.0], False)


def test_the_panel_buttons_and_text(game_env):
    el = game_env.elements
    m = game_env.module
    m.render()
    assert el["market-summary"].innerText == "Energy market"
    assert "The energy market is off" in el["market-text"].innerText
    assert el["market-contract-button"].disabled is True
    el["market-toggle-button"].dispatch("click", None)
    assert game_env.state.market_enabled and el["market-toggle-button"].innerText == "Energy market: ON"
    assert el["market-summary"].innerText == "Energy market: spot x1.00"
    assert "Spot price: x1.00." in el["market-text"].innerText and "No contract" in el["market-text"].innerText
    el["market-contract-button"].dispatch("click", None)
    assert game_env.state.market_contract == {"price": 1.0, "left": 4}
    assert el["market-summary"].innerText == "Energy market: spot x1.00 (contract)"
    assert el["market-contract-button"].disabled is True
    assert "locked at x1.00 for 4 more round(s)" in el["market-text"].innerText


def test_markup_and_pc_config():
    html = page_text("index.html")
    for id_ in ("market-panel", "market-summary", "market-text", "market-toggle-button", "market-contract-button"):
        assert f'id="{id_}"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert any(c["id"] == "pc-market-panel" and "#market-panel" in c["members"] for c in config["composites"])
