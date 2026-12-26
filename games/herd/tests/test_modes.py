"""GF-30 daily perk, GF-27 certification crate, GF-11 challenge ladder, GF-8 disasters, GF-7 commodity contracts and
F-5 snapshots: the rules, the saves and the panel wiring (the fake DOM stands in for the page)."""
import datetime
import json
import types
from pathlib import Path

from pagefiles import page_text

DAY = datetime.date(2026, 12, 23)


class Target:
    def __init__(self, act, checked=False):
        self.act, self.checked = act, checked

    def getAttribute(self, name):
        return self.act if name == "data-act" else None


def click(m, act, checked=False):
    m.on_modes_click(types.SimpleNamespace(target=Target(act, checked)))


def fix_day(game_env, day=DAY):
    game_env.module.today = lambda: day


# ---- GF-30 daily perk ----------------------------------------------------------------------------
def test_the_daily_pair_is_a_fixed_rotation_over_the_date(game_env):
    m = game_env.module
    seen = set()
    for n in range(10):
        pair = m.daily_pair(DAY + datetime.timedelta(days=n))
        assert len(pair) == 2 and pair[0] != pair[1] and all(b in m.DAILY_BOONS for b in pair)
        seen.add(tuple(pair))
    assert len(seen) == 10
    assert m.daily_pair(DAY) == m.daily_pair(DAY)
    assert m.daily_pair(DAY) == m.daily_pair(DAY + datetime.timedelta(days=10))


def test_picking_a_daily_perk_applies_it_only_today(game_env):
    m = game_env.module
    fix_day(game_env)
    boon = m.daily_pair(DAY)[0]
    game_env.farm.herd_size = 10
    base_income = game_env.farm.income_breakdown()["total"]
    m.runstate.daily_boon = [m.day_key(DAY), "fair_prices"]
    assert abs(game_env.farm.income_breakdown()["total"] - base_income * 1.05) < 1e-9
    fix_day(game_env, DAY + datetime.timedelta(days=1))
    assert abs(game_env.farm.income_breakdown()["total"] - base_income) < 1e-9
    assert boon in m.DAILY_BOONS


def test_each_daily_boon_does_what_it_says(game_env):
    m = game_env.module
    fix_day(game_env)
    farm = game_env.farm
    farm.decoupling_investment["feed"] = 5
    plain = (farm.coupling_ratio(), farm.grow_herd_cost(), farm.decoupling_cost("caps"), farm.welfare())
    for boon_id in m.DAILY_BOONS:
        m.runstate.daily_boon = [m.day_key(DAY), boon_id]
        now = (farm.coupling_ratio(), farm.grow_herd_cost(), farm.decoupling_cost("caps"), farm.welfare())
        if boon_id == "feed_boost":
            assert now[0] < plain[0] and abs(plain[0] - now[0] - 5 * 0.04 * 0.05) < 1e-9
        elif boon_id == "cheap_calves":
            assert abs(now[1] - plain[1] * 0.95) < 1e-9
        elif boon_id == "steady_levers":
            assert abs(now[2] - plain[2] * 0.95) < 1e-9
        elif boon_id == "cool_barns":
            assert now[3] == plain[3] + 5
        else:
            assert now[:1] + now[2:] == plain[:1] + plain[2:]


def test_the_daily_buttons_pick_swap_and_put_down(game_env):
    m = game_env.module
    fix_day(game_env)
    first, second = m.daily_pair(DAY)
    m.render()
    html = game_env.elements["daily-box"].innerHTML
    assert f'data-act="daily:{first}"' in html and f'data-act="daily:{second}"' in html and "Tomorrow" in html
    click(m, f"daily:{first}")
    assert m.runstate.daily_boon == [m.day_key(DAY), first]
    assert 'aria-pressed="true"' in game_env.elements["daily-box"].innerHTML
    click(m, f"daily:{second}")
    assert m.runstate.daily_boon[1] == second
    click(m, f"daily:{second}")
    assert m.runstate.daily_boon is None
    click(m, "daily:not_a_boon")
    assert m.runstate.daily_boon is None


def test_the_daily_pick_saves_and_a_bad_one_is_dropped(game_env):
    m = game_env.module
    fix_day(game_env)
    assert "daily_boon" not in m.get_state()
    m.runstate.daily_boon = [m.day_key(DAY), "cool_barns"]
    state = m.get_state()
    assert state["daily_boon"] == ["2026-12-23", "cool_barns"]
    m.runstate.daily_boon = None
    m.load_state(state)
    assert m.runstate.daily_boon == ["2026-12-23", "cool_barns"]
    for bad in ("x", ["2026-12-23"], ["yesterday", "cool_barns"], ["2026-12-23", "free_money"], [1, 2], None):
        state["daily_boon"] = bad
        m.load_state(state)
        assert m.runstate.daily_boon is None


def test_a_missed_day_is_never_mentioned(game_env):
    m = game_env.module
    fix_day(game_env)
    m.runstate.daily_boon = [m.day_key(DAY - datetime.timedelta(days=9)), "fair_prices"]
    m.render()
    text = game_env.elements["daily-box"].innerHTML.lower()
    for word in ("missed", "streak", "expired", "lost", "yesterday"):
        assert word not in text


# ---- GF-27 certification crate -------------------------------------------------------------------
def test_the_crate_needs_certification_and_offers_three_hinted_prizes(game_env):
    m = game_env.module
    assert m.crate_ready() is False and m.open_crate("blue_ribbon") is None
    game_env.farm.certified = True
    assert m.crate_ready() is True
    offer = m.crate_offer()
    assert offer == ["blue_ribbon", "county_medal", "seed_funds"]
    assert all(m.CRATE_PRIZES[p]["hint"] for p in offer)
    assert m.open_crate("spare_feed") is None  # not in this crate


def test_opening_a_crate_adds_to_the_shelf_once_per_farm(game_env):
    m = game_env.module
    game_env.farm.certified = True
    assert m.open_crate("county_medal") == "County Medal"
    assert m.runstate.crate_shelf == ["county_medal"] and m.crates_opened == 1
    assert m.crate_ready() is False and m.open_crate("blue_ribbon") is None


def test_every_prize_can_be_collected_without_luck(game_env):
    m = game_env.module
    for _ in range(8):
        game_env.farm.certified = True
        game_env.farm.crate_taken = False
        for prize in m.COSMETIC_ORDER:
            if prize in m.crate_offer():
                m.open_crate(prize)
                break
        else:
            m.open_crate(m.crate_offer()[0])
    assert set(m.runstate.crate_shelf) == set(m.COSMETIC_ORDER)
    game_env.farm.crate_taken = False
    assert sorted(m.crate_offer()) == ["seed_funds", "spare_feed"]  # a complete shelf: the two repeatable perks


def test_the_perk_prizes_pay_out(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.certified = True
    funds = farm.funds
    m.open_crate("seed_funds")
    assert farm.funds == funds + 40
    farm.crate_taken = False
    m.crates_opened = 1
    feed = farm.decoupling_investment["feed"]
    assert m.open_crate("spare_feed") == "Spare feed"
    assert farm.decoupling_investment["feed"] == feed + 1


def test_the_crate_survives_a_handover_and_saves(game_env):
    m = game_env.module
    game_env.farm.certified = True
    click(m, "crate:blue_ribbon")
    state = m.get_state()
    assert state["crate_shelf"] == ["blue_ribbon"] and state["crates_opened"] == 1 and state["crate_taken"] is True
    m.hand_over_farm()
    assert m.runstate.crate_shelf == ["blue_ribbon"] and game_env.farm.crate_taken is False
    state["crate_shelf"] = ["blue_ribbon", "nonsense", "blue_ribbon", 4]
    m.load_state(state)
    assert m.runstate.crate_shelf == ["blue_ribbon"]


def test_the_crate_box_shows_the_choices_and_stays_shut_in_the_sandbox(game_env):
    m = game_env.module
    m.render()
    assert "data-act=\"crate:" not in game_env.elements["crate-box"].innerHTML
    game_env.farm.certified = True
    m.render()
    html = game_env.elements["crate-box"].innerHTML
    assert html.count('data-act="crate:') == 3 and "Prestige shelf: 0 of 4" in html
    click(m, "crate:blue_ribbon")
    assert "crate-pop" in game_env.elements["crate-box"].innerHTML  # the new ribbon pops in once
    assert m.runstate.crate_opening is None  # and the one-tick flag is cleared once drawn
    m.sandbox_enter()
    assert m.crate_ready() is False


# ---- GF-11 challenge ladder ----------------------------------------------------------------------
def test_decouple_fast_reads_the_round_record(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.round_number = 9
    farm.herd_size = 15
    farm.decoupling_investment["capture"] = 5
    farm.round_records = [[0, 1.0, 0.0]] + [[15, 0.5, 0.0]] * 8
    farm.methane_history = [0.0] * 9
    status = m.challenge_status("decouple_fast")
    assert status["medal"] == 3 and status["state"] == "done"
    farm.herd_size = 10
    farm.decoupling_investment["capture"] = 0
    farm.round_records = [[0, 1.0, 0.0]] + [[10, 0.9, 0.0]] * 8
    status = m.challenge_status("decouple_fast")
    assert status["medal"] == 0 and status["state"] == "open" and "Herd 10 of 15" in status["text"]


def test_decouple_fast_medal_tiers(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.herd_size = 0
    for rounds, medal in ((9, 3), (10, 2), (12, 2), (13, 1), (15, 1)):
        farm.round_number = 17
        farm.round_records = [[0, 1.0, 0.0]] + [[5, 0.9, 0.0]] * (rounds - 1) + [[15, 0.5, 0.0]] + [[5, 0.9, 0.0]] * (16 - rounds)
        assert m.challenge_status("decouple_fast")["medal"] == medal, rounds


def test_a_closed_window_is_said_plainly_and_gently(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.round_number = 20
    status = m.challenge_status("decouple_fast")
    assert status["state"] == "closed" and "try again" in status["text"]


def test_cap_profit_needs_every_round_under_the_cap(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.methane_history = [i * 10.0 for i in range(22)]
    farm.funds_history = [300.0] * 20 + [520.0, 520.0]
    farm.round_number = 22
    status = m.challenge_status("cap_profit")
    assert status["state"] == "done" and status["medal"] == 3
    farm.funds_history[20] = 440.0
    assert m.challenge_status("cap_profit")["medal"] == 2
    farm.funds_history[20] = 360.0
    assert m.challenge_status("cap_profit")["medal"] == 1
    farm.funds_history[20] = 200.0
    assert m.challenge_status("cap_profit")["medal"] == 0
    farm.methane_history[5] += 8.0
    assert m.challenge_status("cap_profit")["state"] == "closed"


def test_poultry_only_closes_the_moment_a_cow_is_bought(game_env):
    m = game_env.module
    farm = game_env.farm
    assert m.challenge_status("poultry_only")["state"] == "open"
    m.runstate.legacy_perks = {"heritage_flock": 1}
    farm.grow_herd()
    assert m.challenge_status("poultry_only")["state"] == "closed"


def test_poultry_only_medal_from_the_round_20_score(game_env):
    m = game_env.module
    m.runstate.legacy_perks = {"heritage_flock": 1}
    farm = game_env.farm
    farm.poultry_size = 20
    farm.round_number = 21
    farm.methane_history = [0.0] * 20 + [30.0]
    farm.funds_history = [100.0] * 20 + [470.0]
    assert m.challenge_status("poultry_only")["medal"] == 3  # 470 - 2 * 30 = 410
    farm.funds_history[20] = 390.0
    assert m.challenge_status("poultry_only")["medal"] == 2
    farm.funds_history[20] = 270.0
    assert m.challenge_status("poultry_only")["medal"] == 1
    farm.funds_history[20] = 190.0
    assert m.challenge_status("poultry_only")["medal"] == 0


def _play_flock(game_env, birds, biofilters):
    m = game_env.module
    m.runstate.legacy_perks = {"heritage_flock": 1}
    farm = game_env.farm
    for _ in range(birds):
        assert farm.grow_poultry()
    for _ in range(biofilters):
        assert farm.invest_poultry("biofilter")
    for _ in range(20):
        farm.advance_round()
    return m.challenge_status("poultry_only")["medal"]


def test_one_bird_and_waiting_does_not_win_gold(game_env):
    assert _play_flock(game_env, 1, 0) == 1


def test_poultry_gold_can_be_won_by_playing_the_flock(game_env):
    assert _play_flock(game_env, 12, 5) == 3


def test_medals_are_kept_for_good_and_a_save_can_only_add(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.methane_history = [i * 10.0 for i in range(22)]
    farm.funds_history = [300.0] * 20 + [520.0, 520.0]
    farm.round_number = 22
    m.render()
    assert m.runstate.challenge_medals == {"cap_profit": 3}
    state = m.get_state()
    assert state["challenge_medals"] == {"cap_profit": 3}
    m.runstate.farm = m.FarmState()
    m.render()
    assert m.runstate.challenge_medals["cap_profit"] == 3
    state["challenge_medals"] = {"cap_profit": 1, "decouple_fast": 2, "bogus": 3, "poultry_only": 9, "x": "gold"}
    m.load_state(state)
    assert m.runstate.challenge_medals == {"cap_profit": 3, "decouple_fast": 2}


def test_unranked_farms_earn_no_medals(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.loadout = "poultry_start"
    farm.methane_history = [i * 10.0 for i in range(22)]
    farm.funds_history = [300.0] * 20 + [520.0, 520.0]
    farm.round_number = 22
    m.render()
    assert m.runstate.challenge_medals == {}
    assert "earns no medals" in game_env.elements["ladder-box"].innerHTML


def test_the_ladder_box_lists_every_challenge(game_env):
    m = game_env.module
    m.render()
    html = game_env.elements["ladder-box"].innerHTML
    for challenge in m.CHALLENGES:
        assert challenge["label"] in html
    assert "Trophy shelf: 0 of 3" in html


# ---- GF-8 disasters ------------------------------------------------------------------------------
def test_the_disaster_schedule_is_fixed_and_rotates(game_env):
    m = game_env.module
    hits = [(r, m.disaster_kind_for_round(r)) for r in range(1, 40) if m.disaster_kind_for_round(r)]
    assert hits == [(8, "heatwave"), (14, "disease"), (20, "feed_spike"), (26, "flood"), (32, "heatwave"), (38, "disease")]
    assert m.disaster_forecast(5) is None
    assert m.disaster_forecast(6) == ("heatwave", 2) and m.disaster_forecast(7) == ("heatwave", 1) and m.disaster_forecast(8) == ("heatwave", 0)
    assert m.disaster_forecast(9) is None and m.disaster_forecast(12) == ("disease", 2)


def test_a_disaster_trims_one_rounds_income_unless_blunted(game_env):
    farm = game_env.farm
    farm.disasters_enabled = True
    farm.herd_size = 10
    farm.round_number = 7
    normal = farm.income_breakdown()["total"]
    farm.round_number = 8
    assert abs(farm.income_breakdown()["total"] - normal * 0.75) < 1e-6
    farm.decoupling_investment["caps"] = 2
    assert farm.income_breakdown()["disaster"] == 1.0
    farm.disasters_enabled = False
    farm.decoupling_investment["caps"] = 0
    assert farm.income_breakdown()["disaster"] == 1.0


def test_each_disaster_has_its_one_blunting_lever(game_env):
    m = game_env.module
    farm = game_env.farm
    assert not any(m.disaster_blunted(d["id"], farm) for d in m.DISASTERS)
    farm.decoupling_investment["caps"] = 2
    assert m.disaster_blunted("heatwave", farm)
    farm.genetics_active = 1
    assert m.disaster_blunted("disease", farm)
    farm.genetics_active = 0
    farm.decoupling_investment["feed"] = 12  # welfare 50 + 12 * 5 = 110, capped, so the disease shield also holds
    assert m.disaster_blunted("feed_spike", farm) and m.disaster_blunted("disease", farm)
    farm.decoupling_investment["feed"] = 0
    farm.hedge_rounds_left = 2
    assert m.disaster_blunted("feed_spike", farm)
    farm.decoupling_investment["capture"] = 2
    assert m.disaster_blunted("flood", farm)


def test_advancing_through_a_disaster_counts_it_and_never_takes_cows_or_funds(game_env):
    farm = game_env.farm
    farm.disasters_enabled = True
    farm.herd_size = 6
    farm.round_number = 8
    before = farm.funds
    farm.advance_round()
    assert farm.disaster_hits == 1 and farm.disaster_blunts == 0 and farm.herd_size == 6 and farm.funds > before
    assert farm.just_disaster == ("heatwave", False)
    farm.round_number = 14
    farm.genetics_active = 1
    farm.advance_round()
    assert farm.disaster_blunts == 1 and farm.just_disaster == ("disease", True)


def test_a_disaster_never_pushes_funds_below_zero(game_env):
    farm = game_env.farm
    farm.disasters_enabled = True
    farm.funds = 0.0
    farm.round_number = 8
    farm.advance_round()
    assert farm.funds >= 0.0


def test_disaster_box_telegraphs_two_rounds_ahead(game_env):
    m = game_env.module
    m.render()
    assert 'data-act="toggle:disasters"' in game_env.elements["disaster-box"].innerHTML
    click(m, "toggle:disasters", checked=True)
    assert game_env.farm.disasters_enabled is True
    game_env.farm.round_number = 6
    m.render()
    html = game_env.elements["disaster-box"].innerHTML
    assert "Heatwave" in html and "in 2 rounds" in html and "not covered" in html
    game_env.farm.decoupling_investment["caps"] = 2
    m.render()
    assert "You are covered" in game_env.elements["disaster-box"].innerHTML
    game_env.farm.round_number = 2
    m.render()
    assert "All quiet" in game_env.elements["disaster-box"].innerHTML


def test_disasters_save_only_when_set(game_env):
    m = game_env.module
    state = m.get_state()
    assert not {"disasters_enabled", "disaster_hits", "disaster_blunts"} & set(state)
    game_env.farm.disasters_enabled = True
    game_env.farm.disaster_hits, game_env.farm.disaster_blunts = 2, 1
    state = m.get_state()
    m.load_state({k: v for k, v in state.items() if k not in ("disasters_enabled", "disaster_hits", "disaster_blunts")})
    assert game_env.farm.disasters_enabled is False and game_env.farm.disaster_hits == 0
    m.load_state(state)
    assert game_env.farm.disasters_enabled is True and (game_env.farm.disaster_hits, game_env.farm.disaster_blunts) == (2, 1)
    state["disaster_hits"] = -4
    state["disasters_enabled"] = "yes"
    m.load_state(state)
    assert game_env.farm.disaster_hits == 0 and game_env.farm.disasters_enabled is False


# ---- GF-7 commodity contracts --------------------------------------------------------------------
def test_prices_follow_fixed_cycles_and_average_to_about_one(game_env):
    m = game_env.module
    farm = game_env.farm
    for kind, spec in m.COMMODITIES.items():
        assert abs(sum(spec["cycle"]) / len(spec["cycle"]) - 1.0) < 0.03, kind
        assert m.market_price(kind, 3, farm) == m.market_price(kind, 3 + len(spec["cycle"]), farm)


def test_seasons_and_surges_move_prices_only_when_seasons_are_on(game_env):
    m = game_env.module
    farm = game_env.farm
    surge_round = next(r for r in range(1, 40) if m.demand_surge_active(r))
    quiet = m.market_price("meat", surge_round, farm)
    farm.variation_enabled = True
    assert m.market_price("meat", surge_round, farm) != quiet
    assert m.market_price("eggs", surge_round, farm) > m.market_price("meat", surge_round, farm) * 0.9


def test_commodity_income_is_off_until_enabled(game_env):
    farm = game_env.farm
    farm.herd_size = 8
    assert farm.income_breakdown()["commodity"] == 1.0
    farm.commodities_enabled = True
    cycle_meat = game_env.module.market_price("meat", farm.round_number, farm)
    cycle_dairy = game_env.module.market_price("dairy", farm.round_number, farm)
    assert abs(farm.income_breakdown()["commodity"] - (cycle_meat + cycle_dairy) / 2) < 1e-9


def test_a_contract_locks_the_price_for_three_rounds_then_ends(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.herd_size = 8
    farm.commodities_enabled = True
    locked = m.market_price("meat", farm.round_number, farm)
    assert m.sign_contract(farm, "meat") is True and m.sign_contract(farm, "meat") is False
    assert farm.contracts["meat"] == [locked, 3]
    for expected_left in (2, 1):
        farm.advance_round()
        assert farm.contracts["meat"][1] == expected_left and m.effective_price("meat", farm) == locked
    farm.advance_round()
    assert "meat" not in farm.contracts
    assert m.effective_price("meat", farm) == m.market_price("meat", farm.round_number, farm)


def test_contracts_cannot_be_signed_with_the_mode_off(game_env):
    m = game_env.module
    assert m.sign_contract(game_env.farm, "meat") is False and game_env.farm.contracts == {}
    assert m.sign_contract(game_env.farm, "wheat") is False


def test_the_ticker_shows_prices_and_contract_buttons(game_env):
    m = game_env.module
    m.render()
    assert 'data-act="toggle:commodities"' in game_env.elements["market-box"].innerHTML
    click(m, "toggle:commodities", checked=True)
    html = game_env.elements["market-box"].innerHTML
    for kind in m.COMMODITIES:
        assert f'data-act="contract:{kind}"' in html
    click(m, "contract:dairy")
    assert "dairy" in game_env.farm.contracts and 'data-act="contract:dairy"' not in game_env.elements["market-box"].innerHTML
    assert "Contract: locked at" in game_env.elements["market-box"].innerHTML
    click(m, "toggle:commodities", checked=False)
    assert game_env.farm.contracts == {} and game_env.farm.commodities_enabled is False


def test_the_inspector_total_still_matches_with_every_modifier_on(game_env):
    m = game_env.module
    fix_day(game_env)
    farm = game_env.farm
    farm.herd_size, farm.poultry_size, farm.round_number = 10, 4, 8
    farm.commodities_enabled = farm.disasters_enabled = True
    m.runstate.daily_boon = [m.day_key(DAY), "fair_prices"]
    before = farm.funds
    expected = farm.income_breakdown()["total"]
    farm.advance_round()
    assert abs(farm.funds - before - expected) < 1e-6


def test_contracts_save_and_bad_ones_are_dropped(game_env):
    m = game_env.module
    farm = game_env.farm
    assert not {"commodities_enabled", "contracts"} & set(m.get_state())
    farm.commodities_enabled = True
    m.sign_contract(farm, "eggs")
    state = m.get_state()
    m.load_state(state)
    assert game_env.farm.contracts == {"eggs": [state["contracts"]["eggs"][0], 3]}
    for bad in ({"eggs": [1.0]}, {"wheat": [1.0, 2]}, {"eggs": [9.0, 2]}, {"eggs": [1.0, 9]}, "x", {"eggs": ["a", "b"]}):
        state["contracts"] = bad
        m.load_state(state)
        assert game_env.farm.contracts == {}


# ---- F-5 snapshots -------------------------------------------------------------------------------
def test_a_snapshot_code_carries_the_state_and_the_score_to_beat(game_env):
    m = game_env.module
    game_env.grow_herd()
    game_env.advance_round()
    code = m.make_snapshot(m.get_state())
    assert code.startswith("HERDSNAP1:")
    ok, payload = m.read_snapshot(code)
    assert ok and payload["round"] == 1 and payload["beat"] == m.best_score()
    assert payload["state"]["herd_size"] == 1 and payload["state"]["challenge_beat"] == [payload["beat"], 1]


def test_the_score_to_beat_is_never_negative(game_env):
    m = game_env.module
    game_env.farm.funds = 0.0
    game_env.farm.methane = 500.0
    assert game_env.farm.score() < 0 and m.best_score() == 0.0
    game_env.farm.challenge_beat = None
    state = m.get_state()
    state["challenge_beat"] = [-5.0, 3]
    m.load_state(state)
    assert game_env.farm.challenge_beat == [0.0, 3]


def test_the_best_score_counts_the_ledger_too(game_env):
    m = game_env.module
    game_env.farm.funds = 100
    here = m.best_score()
    m.ledger_record(dict(m.ledger_entry(finished=True), score=here + 500.0, gen=9, round=9))
    assert m.best_score() == here + 500.0


def test_bad_snapshot_codes_fail_soft(game_env):
    m = game_env.module
    import base64
    for bad in ("", "hello", "HERDSNAP1:", "HERDSNAP1:@@@@", "HERDSETS1:abc",
                "HERDSNAP1:" + base64.b64encode(b"[1,2]").decode(),
                "HERDSNAP1:" + base64.b64encode(json.dumps({"v": 2, "state": {}, "beat": 1}).encode()).decode(),
                "HERDSNAP1:" + base64.b64encode(json.dumps({"v": 1, "state": [], "beat": 1}).encode()).decode(),
                "HERDSNAP1:" + base64.b64encode(json.dumps({"v": 1, "state": {}, "beat": "x"}).encode()).decode()):
        ok, message = m.read_snapshot(bad)
        assert ok is False and isinstance(message, str) and message


def test_loading_a_snapshot_replaces_the_farm_and_shows_the_score_to_beat(game_env):
    m = game_env.module
    game_env.grow_herd()
    game_env.grow_herd()
    game_env.advance_round()
    code = m.make_snapshot(m.get_state())
    beat = m.read_snapshot(code)[1]["beat"]
    m.runstate.farm = m.FarmState()
    m.render()
    assert game_env.farm.herd_size == 0
    game_env.elements["snapshot-code-box"].value = code
    game_env.elements["snapshot-load-button"].dispatch("click")
    assert game_env.farm.herd_size == 2 and game_env.farm.challenge_beat == [beat, 1]
    assert f"Score to beat: {beat:g}" in game_env.elements["challenge-line"].innerText
    assert "Snapshot loaded" in game_env.elements["snapshot-status"].innerText


def test_a_bad_code_changes_nothing(game_env):
    game_env.grow_herd()
    game_env.elements["snapshot-code-box"].value = "HERDSNAP1:@@@"
    game_env.elements["snapshot-load-button"].dispatch("click")
    assert game_env.farm.herd_size == 1
    assert "does not look like" in game_env.elements["snapshot-status"].innerText


def test_make_writes_a_code_into_the_box(game_env):
    game_env.grow_herd()
    game_env.elements["snapshot-make-button"].dispatch("click")
    assert game_env.elements["snapshot-code-box"].value.startswith("HERDSNAP1:")
    assert "Copy it whole" in game_env.elements["snapshot-status"].innerText


def test_the_snapshot_refuses_inside_the_sandbox(game_env):
    m = game_env.module
    m.sandbox_enter()
    game_env.elements["snapshot-make-button"].dispatch("click")
    assert game_env.elements["snapshot-code-box"].value == ""
    assert "sandbox" in game_env.elements["snapshot-status"].innerText.lower()
    m.sandbox_leave()


def test_challenge_beat_saves_only_when_set_and_is_validated(game_env):
    m = game_env.module
    assert "challenge_beat" not in m.get_state()
    game_env.farm.challenge_beat = [120.5, 7]
    state = m.get_state()
    assert state["challenge_beat"] == [120.5, 7]
    for bad in ([1], "x", [None, 3], [5, -1], [float("inf"), 2], {"a": 1}):
        state["challenge_beat"] = bad
        m.load_state(state)
        assert game_env.farm.challenge_beat is None
    del state["challenge_beat"]
    m.load_state(state)
    assert game_env.farm.challenge_beat is None


def test_the_sandbox_leaves_every_mode_field_untouched(game_env):
    m = game_env.module
    fix_day(game_env)
    m.runstate.daily_boon = [m.day_key(DAY), "fair_prices"]
    game_env.farm.disasters_enabled = True
    before = json.dumps(m.get_state(), sort_keys=True)
    m.sandbox_enter()
    click(m, "daily:fair_prices")
    click(m, "toggle:commodities", checked=True)
    assert m.runstate.sandbox_active and game_env.farm.commodities_enabled is False
    m.sandbox_leave()
    assert json.dumps(m.get_state(), sort_keys=True) == before


# ---- markup and Desktop --------------------------------------------------------------------------
def test_the_modes_panel_markup_and_desktop_zone():
    page = page_text("index.html")
    for element_id in ("modes-panel", "daily-box", "crate-box", "ladder-box", "market-box", "disaster-box",
                       "snapshot-code-box", "snapshot-make-button", "snapshot-load-button", "snapshot-status", "challenge-line"):
        assert f'id="{element_id}"' in page
    config = json.loads((Path(__file__).resolve().parent.parent / "pc-config.json").read_text(encoding="utf-8"))
    assert "#modes-panel" in config["zones"]["side"]
    assert page.count('aria-label="Snapshot code"') == 1


def test_the_reduced_motion_switch_covers_the_crate_animation():
    from pagefiles import game_css
    css = game_css()
    assert ".crate-pop { animation: none; }" in css
    assert 'html[data-reduced-motion="true"] .crate-pop' in css and "prefers-reduced-motion" in css


def test_the_income_inspector_names_each_active_modifier(game_env):
    m = game_env.module
    fix_day(game_env)
    farm = game_env.farm
    farm.herd_size, farm.round_number = 10, 8
    farm.commodities_enabled = farm.disasters_enabled = True
    m.runstate.daily_boon = [m.day_key(DAY), "fair_prices"]
    m.runstate.explain_kind = "income"
    m.render()
    text = game_env.elements["explain-output"].innerHTML
    for label in ("Daily perk", "Commodity prices", "Disaster"):
        assert label in text
