"""load_state(): restores a save into the live game, then redraws."""

import loop_runstate as runstate
from loop_achievements import _seed_achievement_toast_baseline
from loop_autopilot import catch_up_message, due_cycles, now_ms, run_cycles, show_message
from loop_career import _finite_number, _update_career, load_career
from loop_juggle import load_juggle
from loop_ledger import ledger_from_save, past_chains, past_chains_from_save
from loop_planner import plan_clear
from loop_puzzles import leave_puzzle
from loop_renderer import render
from loop_history import history_clear
from loop_rules import (
    ALL_GOODS, ASSIST_MODES, AUTOPILOT_TIERS, CHAIN_SIZES, CIRCULARITY_INVESTMENTS, CULTURE_MAX_LEVEL, DEFAULT_CHAIN_SIZE,
    DEFAULT_GOODS_CATEGORY, DEFAULT_GOODS_TIER, FRANCHISE_MAX_LEVEL, GOODS_TIERS, LAB_BAY, LAB_FUND_STEPS, LAB_VARIANTS,
    LANDFILL_HEAP, LANDFILL_RIG_MAX,
    PASSPORT_MAX_ENTRIES,
    PASSPORT_SOURCES, REDESIGN_MAX_LEVEL, clean_tuning,
)
from loop_savegame import buy_log_from_save, buys_now_from_save, integrity_report, load_report
from loop_slots import load_slots, slot_report, state_is_usable


stop_watching = None  # set by loop_watch.py, which is imported after this module


def _count(value, default=0):
    """QA-2: a saved tally as a whole number from 0 up, else `default`."""
    return int(value) if _finite_number(value, 0, 1_000_000) and value == int(value) else default


def _amount(value):
    return value if _finite_number(value, 0.0, 1e12) else 0.0


def load_state(data):
    """Take the dict from get_state() (possibly from a previous session)
    and restore `chain` to that point — the exact inverse of
    get_state() — then re-render so the UI reflects the loaded state
    immediately.

    `circularity_investment` is merged key-by-key against the current
    CIRCULARITY_INVESTMENTS schema rather than wholesale-replaced: every
    render() reads chain.circularity_investment[measure] for every measure
    currently in CIRCULARITY_INVESTMENTS, so a snapshot missing a key (an
    older/hand-edited save) would otherwise leave that key absent entirely
    and crash the very next render with a KeyError. Merging also drops any
    stale key no longer in CIRCULARITY_INVESTMENTS (e.g. a retired
    measure) instead of letting it linger in the live dict forever.

    Every field added after the original save contract (regional trade
    investment, goods category, the lifetime tallies/streaks, the two
    module-level reset-survivor counters) defaults defensively via
    `.get(..., <safe default>)` so a save from before that field existed
    loads cleanly instead of raising KeyError."""

    if not state_is_usable(data):  # QA-2: fail before anything changes, so a damaged save leaves the game as it was
        raise ValueError("This is not a Loop save that can be loaded.")
    if runstate.watch_active and stop_watching is not None:  # QI-56
        stop_watching()
    leave_puzzle()  # GH-6: a load always lands on the player's own chain

    history_clear()  # a loaded chain has no steps to undo
    runstate.chain.cycle_number = int(data["cycle_number"])
    runstate.chain.funds = data["funds"]
    runstate.chain.total_extracted = data["total_extracted"]
    runstate.chain.total_produced = data["total_produced"]
    saved_investment = data["circularity_investment"]
    runstate.chain.circularity_investment = {
        measure: _count(saved_investment.get(measure, 0)) for measure in CIRCULARITY_INVESTMENTS
    }
    runstate.chain.circular_fraction_log = list(data["circular_fraction_log"])
    # A save from before the trade-network field existed (Pass 2) won't
    # have this key — default to 0 (a fresh chain's own starting value)
    # rather than raising KeyError and failing the whole load.
    runstate.chain.trade_link_investment = _count(data.get("trade_link_investment"))
    runstate.chain.regional_trade_investment = _count(data.get("regional_trade_investment"))
    runstate.chain.overseas_trade_investment = _count(data.get("overseas_trade_investment"))
    runstate.chain.first_loop_closed_cycle = _count(data.get("first_loop_closed_cycle")) or None
    runstate.regional_hint_seen = bool(data.get("regional_hint_seen", False))
    goods = data.get("goods_category")
    runstate.chain.goods_category = goods if isinstance(goods, str) and goods in ALL_GOODS else DEFAULT_GOODS_CATEGORY
    # H13/H23: strictly booleans; anything else loads as off.
    runstate.chain.challenge_mode = data.get("challenge_mode") is True
    runstate.chain.zero_waste = data.get("zero_waste") is True
    saved_focus = data.get("waste_focus")
    runstate.chain.waste_focus = saved_focus if isinstance(saved_focus, str) and saved_focus in CIRCULARITY_INVESTMENTS else None
    saved_culture = data.get("culture_level")
    runstate.chain.culture_level = (
        saved_culture
        if isinstance(saved_culture, int) and not isinstance(saved_culture, bool) and 0 <= saved_culture <= CULTURE_MAX_LEVEL
        else 0
    )
    runstate.chain.passport = []
    saved_passport = data.get("passport")
    if isinstance(saved_passport, list):
        for entry in saved_passport:
            if (
                isinstance(entry, dict)
                and isinstance(entry.get("cycle"), int) and not isinstance(entry.get("cycle"), bool)
                and entry["cycle"] >= 1
                and isinstance(entry.get("source"), str) and entry["source"] in PASSPORT_SOURCES
            ):
                runstate.chain.passport.append({"cycle": entry["cycle"], "source": entry["source"]})
        del runstate.chain.passport[:-PASSPORT_MAX_ENTRIES]
    runstate.chain.redesign_level = {m: 0 for m in CIRCULARITY_INVESTMENTS}
    saved_redesign = data.get("redesign_level")
    if isinstance(saved_redesign, dict):
        for m in CIRCULARITY_INVESTMENTS:
            level = saved_redesign.get(m)
            if isinstance(level, int) and not isinstance(level, bool) and 0 <= level <= REDESIGN_MAX_LEVEL:
                runstate.chain.redesign_level[m] = level
    picked = data.get("picked_category")
    runstate.chain.picked_category = picked if isinstance(picked, str) and picked in ALL_GOODS else runstate.chain.goods_category
    head_start = data.get("head_start")
    runstate.chain.head_start = float(head_start) if _finite_number(head_start, 0.0, 1000.0) else 0.0
    perfect = data.get("perfect_bonus")
    runstate.chain.perfect_bonus = float(perfect) if _finite_number(perfect, 0.0, 1e9) else 0.0
    runstate.chain.insurance_used = data.get("insurance_used") is True
    runstate.chain.insurance_armed = data.get("insurance_armed") is True
    if runstate.chain.insurance_armed:
        runstate.chain.insurance_used = True
    first_extracted = data.get("first_close_extracted")
    runstate.chain.first_close_extracted = (
        float(first_extracted) if _finite_number(first_extracted, 0.0, 1e12) else None
    )
    trade_free = data.get("first_close_trade_free")
    runstate.chain.first_close_trade_free = trade_free if isinstance(trade_free, bool) else None
    runstate.chain.last_cycle_mix = None
    runstate.chain.last_combo_gain = 0.0
    runstate.chain.last_insurance_saved = False
    runstate.chain.rewind_used = data.get("rewind_used") is True
    runstate.chain.market_shocks = data.get("market_shocks") is True
    runstate.chain.rival_on = data.get("rival_on") is True
    runstate.chain.ledger = ledger_from_save(data.get("ledger"))
    past_chains[:] = past_chains_from_save(data.get("past_chains"))
    crossover = data.get("rival_crossover_cycle")
    runstate.chain.rival_crossover_cycle = (
        crossover if isinstance(crossover, int) and not isinstance(crossover, bool) and 1 <= crossover <= 1_000_000 else None
    )
    shrugged = data.get("shocks_shrugged")
    runstate.chain.shocks_shrugged = (
        shrugged if isinstance(shrugged, int) and not isinstance(shrugged, bool) and 0 <= shrugged <= 1_000_000 else 0
    )
    runstate.chain.rewind_snapshot = None  # the undo point is a visit-only thing: advance a cycle to set a new one
    saved_assist = data.get("assist")
    runstate.chain.assist = saved_assist if isinstance(saved_assist, str) and saved_assist in ASSIST_MODES else "off"
    runstate.chain.assist_used = data.get("assist_used") is True or runstate.chain.assist != "off"
    runstate.chain.buy_log = buy_log_from_save(data.get("buy_log"))
    runstate.chain.buys_now = buys_now_from_save(data.get("buys_now"))
    saved_size = data.get("chain_size")  # H-25: an unknown size loads as Standard
    runstate.chain.size = saved_size if isinstance(saved_size, str) and saved_size in CHAIN_SIZES else DEFAULT_CHAIN_SIZE
    runstate.chain.target = CHAIN_SIZES[runstate.chain.size]["target"]
    # GH-10: the franchise level the chain started at, and its goods tier (a tier needs its franchise level).
    saved_level = data.get("franchise")
    runstate.chain.franchise = (
        saved_level if isinstance(saved_level, int) and not isinstance(saved_level, bool) and 0 <= saved_level <= FRANCHISE_MAX_LEVEL else 0
    )
    saved_tier = data.get("goods_tier")
    runstate.chain.tier = (
        saved_tier if isinstance(saved_tier, str) and saved_tier in GOODS_TIERS and runstate.chain.franchise >= GOODS_TIERS[saved_tier]["unlock"]
        else DEFAULT_GOODS_TIER
    )
    # H-2: the tuner's settings (all four numbers in range, else the normal rules); they set the target and cap again.
    runstate.chain.tuning = clean_tuning(data.get("tuning"))
    if runstate.chain.tuning:
        runstate.chain.target = runstate.chain.tuning["target"]
    # GH-4: the Loop Lab options of this chain (anything odd loads as none).
    bonus = data.get("lab_funds")
    runstate.chain.lab_funds = bonus if type(bonus) is int and bonus in LAB_FUND_STEPS.values() else 0
    variants = data.get("lab_variants")
    runstate.chain.lab_variants = [m for m in LAB_VARIANTS if isinstance(variants, list) and m in variants]
    bay = data.get("lab_bay")
    runstate.chain.lab_bay = bay if type(bay) is int and 0 <= bay <= LAB_BAY["max"] else 0
    # GH-26: both landfill values, or an ordinary chain.
    heap = data.get("landfill")
    heap = heap if isinstance(heap, dict) else {}
    rigs, dug = heap.get("rigs"), heap.get("dug")
    valid = type(rigs) is int and 0 <= rigs <= LANDFILL_RIG_MAX and _finite_number(dug, 0.0, LANDFILL_HEAP)
    runstate.chain.landfill = valid
    runstate.chain.landfill_rigs = rigs if valid else 0
    runstate.chain.landfill_dug = float(dug) if valid else 0.0
    # GH-9: all three autopilot values, or none of them.
    auto = data.get("autopilot")
    auto = auto if isinstance(auto, dict) else {}
    tier, last = auto.get("tier"), auto.get("last")
    valid = type(tier) is int and tier in AUTOPILOT_TIERS and type(last) is int and 0 <= last < 10**14
    runstate.chain.auto_tier = tier if valid else 0
    runstate.chain.auto_last = last if valid else 0
    runstate.chain.auto_on = valid and auto.get("on") is True
    plan_clear()
    load_career(data.get("career"))
    load_juggle(data.get("juggle"))  # GH-27
    runstate.chain.lifetime_investment_spend = _amount(data.get("lifetime_investment_spend"))
    runstate.chain.lifetime_export_revenue = _amount(data.get("lifetime_export_revenue"))
    runstate.chain.donate_surplus = data.get("donate_surplus") is True
    runstate.chain.station = data.get("scrap_station") is True  # R4-PL-2
    donated = data.get("lifetime_pool_donated")
    runstate.chain.lifetime_pool_donated = (
        float(donated)
        if isinstance(donated, (int, float)) and not isinstance(donated, bool) and donated == donated and 0 <= donated < 1e12
        else 0.0
    )
    runstate.chain.last_donation = 0.0
    runstate.chain.closed_loop_streak = _count(data.get("closed_loop_streak"))
    runstate.chain.best_closed_loop_streak = _count(data.get("best_closed_loop_streak"))

    runstate.chains_completed_count = _count(data.get("chains_completed_count"))
    # Backfill (same pattern as SOL's visited_bodies): a save predating
    # this field won't list the restored chain's own category as
    # "tried" yet — add it unconditionally so goods_explorer's count
    # never undercounts a category the player is demonstrably playing.
    # The PICKED one: a cosmetic relabel never counts (QA-2).
    tried = data.get("goods_categories_tried")
    runstate.goods_categories_tried = {g for g in (tried if isinstance(tried, list) else []) if isinstance(g, str) and g in ALL_GOODS}
    runstate.goods_categories_tried.add(runstate.chain.picked_category)

    load_slots(data)  # H-5: the other chains waiting in their slots
    load_report[:] = integrity_report(data)
    load_report.extend(slot_report)
    owed = due_cycles(now_ms())  # GH-9: the autopilot makes up the time away (after the integrity check above)
    run_cycles(owed)
    if owed:
        _update_career()
    render()
    show_message(catch_up_message(owed))
    _seed_achievement_toast_baseline()
    return True
