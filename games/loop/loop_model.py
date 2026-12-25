"""ChainState: the supply chain itself (one run): money, circularity, extraction, scoring, saving of one chain."""

import copy

from loop_rules import (
    ASSIST_MODES, BUY_KINDS, CHALLENGE_MODE_SUPPLY_MULTIPLIER, CIRCULARITY_BONUS_WEIGHT,
    CHAIN_SIZES, CIRCULARITY_INVESTMENTS, COMBO_BONUS_PER_LEVEL, COMBO_CAP, CULTURE_BASE_COST, CULTURE_DEMAND_REDUCTION,
    CULTURE_MAX_LEVEL, DEFAULT_CHAIN_SIZE, DEFAULT_GOODS_CATEGORY, DEFAULT_GOODS_TIER, ENVIRONMENTAL_DAMAGE_SCALE, EXPORT_PRICE_PER_UNIT,
    EXTRACTION_COST_PER_UNIT, FRANCHISE_MAX_LEVEL, FRANCHISE_REVENUE_BONUS, FRANCHISE_SCORE_BARS, GOODS_TIERS,
    IMPORT_SUPPLY_PER_UNIT, INSURANCE_COST, LAB_BAY, LAB_FUND_STEPS, LAB_VARIANTS, LANDFILL_HEAP, LANDFILL_RIG_COST,
    LANDFILL_RIG_MAX, LANDFILL_RIG_UNITS, LANDFILL_SAFE_SHARE, LANDFILL_TOXIC_COST, LEDGER_MAX, MAX_COST_MULTIPLIER,
    OVERSEAS_IMPORT_SUPPLY_PER_UNIT, PARTNER_COSTS, PASSPORT_MAX_ENTRIES,
    PASSPORT_SOURCES, PRODUCTION_TARGET, REDESIGN_BASE_COST, REDESIGN_MAX_LEVEL, REDESIGN_SUPPLY_BONUS,
    REGIONAL_IMPORT_SUPPLY_PER_UNIT, SALE_PRICE_PER_UNIT, SHOCK_DEMAND_MULTIPLIER,
    SHOCK_PRICE_MULTIPLIER, STARTING_FUNDS, WASTE_STREAM_SPECIALIZATION_BONUS,
    ZERO_WASTE_EXTRACTION_CAP, _GOLDEN, BOTTLENECK_CAP, WIDEN_COST, WIDEN_MAX, WIDEN_UNITS, clean_note, clean_tuning, tuning_in_range, rival_funds_after, shock_for_cycle,
)


class ChainState:
    def __init__(self):
        self.cycle_number = 1
        self.funds = STARTING_FUNDS
        self.total_extracted = 0.0
        self.total_produced = 0.0
        self.circularity_investment = {c: 0 for c in CIRCULARITY_INVESTMENTS}
        self.circular_fraction_log = []
        self.trade_link_investment = 0
        self.regional_trade_investment = 0
        self.overseas_trade_investment = 0
        # H16: the cycle number the loop first closed on (None until then).
        self.first_loop_closed_cycle = None
        self.goods_category = DEFAULT_GOODS_CATEGORY
        # Lifetime tallies + streak tracking added for the achievements
        # rollout and H19's closed-loop-streak tracker — all reset with a
        # fresh chain, same as every other field here (only
        # chains_completed_count/goods_categories_tried, module-level
        # below, are meant to survive a "Start New Chain" reset, since
        # their entire point is to measure things *across* resets).
        self.lifetime_investment_spend = 0.0
        self.lifetime_export_revenue = 0.0
        # H11: opt-in donation of the cycle's surplus to the shared regional
        # recycling pool instead of selling it. `last_donation` is the units
        # given in the most recent cycle (transient, never saved).
        self.donate_surplus = False
        self.lifetime_pool_donated = 0.0
        self.last_donation = 0.0
        self.closed_loop_streak = 0
        self.best_closed_loop_streak = 0
        # H13/H23: opt-in start-of-chain modes (see can_choose_mode()).
        self.challenge_mode = False
        self.zero_waste = False
        # H9: the one circularity measure currently carrying the specialization
        # bonus (None = no emphasis).
        self.waste_focus = None
        # H3: redesign level per measure (0..REDESIGN_MAX_LEVEL).
        self.redesign_level = {m: 0 for m in CIRCULARITY_INVESTMENTS}
        # H17: demand-side campaign level (0..CULTURE_MAX_LEVEL).
        self.culture_level = 0
        # H21: [{"cycle": int, "source": one of PASSPORT_SOURCES}], oldest first.
        self.passport = []
        # GH-14: the goods category PICKED at chain start (the relabel panel only changes
        # goods_category, so it cannot be used to unlock or record anything), and the
        # secret category's built-in scrap supply (units per cycle, 0 for the others).
        self.picked_category = DEFAULT_GOODS_CATEGORY
        self.head_start = 0.0
        # GH-12 / GH-24: banked combo score, and the once-per-chain streak insurance.
        self.perfect_bonus = 0.0
        self.insurance_used = False
        self.insurance_armed = False
        # Transient notes about the cycle that just ran (never saved).
        self.last_cycle_mix = None  # shares by source when that cycle needed no extraction
        self.last_combo_gain = 0.0
        self.last_insurance_saved = False
        # GH-20: the chain's first close, for the speed achievements (saved when set).
        self.first_close_extracted = None
        self.first_close_trade_free = None
        # GH-3 / FY-37: the opt-in market-shock mode (saved when on), and how many closed
        # cycles landed on a shock (saved when above zero).
        self.market_shocks = False
        self.shocks_shrugged = 0
        # H-10 / H-28: one dict per completed cycle (see LEDGER_COLUMNS), capped at LEDGER_MAX.
        self.ledger = []
        # GH-5 / FY-38: the opt-in Rival Corporation race, and the completed-cycle count at which the
        # player first pulled ahead of it (saved when on / when set).
        self.rival_on = False
        self.rival_crossover_cycle = None
        # GH-18 / FY-39: one rewind per chain. The undo point is a transient copy of the whole chain
        # taken just before each Advance Cycle (never saved); only the spent token is saved.
        self.rewind_used = False
        self.rewind_snapshot = None
        # H-26 / GH-28: purchases per completed cycle (a row of BUY_KINDS counts each), plus the
        # cycle in progress. Saved when anything was bought.
        self.buy_log = []
        self.buys_now = [0] * len(BUY_KINDS)
        # H-8: Assist mode, and the chain's tag once assistance has been on at any point.
        self.assist = "off"
        self.assist_used = False
        # H-25: the chain size (a key of CHAIN_SIZES) and its production target in units per cycle.
        self.size = DEFAULT_CHAIN_SIZE
        self.target = PRODUCTION_TARGET
        # H-2: the Sandbox Tuner's settings (None = the normal rules). A chain with a tuning is "custom".
        self.tuning = None
        # GH-10: the franchise level this chain started with (the career's, set by loop_career.new_chain) and the goods tier.
        self.franchise = 0
        self.tier = DEFAULT_GOODS_TIER
        # GH-4: the Loop Lab options this chain opted into: extra starting funds, variant measures, bay units.
        self.lab_funds = 0
        self.lab_variants = []
        self.lab_bay = 0
        # GH-9: the autopilot (tier 0 = never switched on; auto_last is the epoch ms the timer counts from).
        self.auto_on = False
        self.auto_tier = 0
        self.auto_last = 0
        # GH-6: the puzzle this chain is playing (a PUZZLES entry), or None for an ordinary chain. Never saved.
        self.puzzle = None
        # GH-7: a side scenario's own starting damage (units of extraction that happened before it began; it counts for the
        # damage meter only, never for the circular shares) and its own shock calendar (cycle -> shock). Never saved.
        self.legacy_damage = 0.0
        self.shock_plan = None
        # GH-26: the Landfill Mining start (chosen before the first cycle): dig rigs owned and heap units mined so far.
        self.landfill = False
        self.landfill_rigs = 0
        self.landfill_dug = 0.0
        self.station = False  # R4-PL-2: set on the orbital scrap station: a look only, the rules are the same
        self.widen = {m: 0 for m in CIRCULARITY_INVESTMENTS}  # GH-8: widenings per measure (a bottleneck level only)

    def throughput_cap(self, measure):
        """GH-8: units a cycle the measure can pass in Bottleneck mode, or None for no limit."""
        if self.puzzle is None or not self.puzzle.get("bottleneck"):
            return None
        return BOTTLENECK_CAP + WIDEN_UNITS * self.widen[measure]

    def measure_overflow(self, measure):
        """GH-8: units a cycle queued behind the measure's cap (0 without one)."""
        cap = self.throughput_cap(measure)
        return 0.0 if cap is None else max(0.0, self._uncapped_supply(measure) - cap)

    def can_widen(self, measure):
        return (
            measure in self.widen and self.throughput_cap(measure) is not None and not self.puzzle_outcome()
            and self.widen[measure] < WIDEN_MAX and self.funds >= WIDEN_COST
        )

    def invest_widen(self, measure):
        if not self.can_widen(measure):
            return False
        self.funds -= WIDEN_COST
        self.widen[measure] += 1
        self.lifetime_investment_spend += WIDEN_COST
        return True

    def allows(self, kind):
        """GH-6: a puzzle may rule some purchases out."""
        return self.puzzle is None or kind in self.puzzle["allowed"]

    def puzzle_outcome(self):
        """GH-6: "won" or "failed" once the puzzle is decided, else "" (also "" for an ordinary chain). A GH-7 daily
        chain has no goal: it is "done" after its last cycle."""
        level = self.puzzle
        if level is None or not self.circular_fraction_log:
            return ""
        if level["goal"] is None:
            return "done" if len(self.circular_fraction_log) >= level["limit"] else ""
        budget = level.get("max_extracted")
        if budget is not None and self.total_extracted > budget:
            return "failed"
        if self.circular_fraction_log[-1] >= level["goal"] - 1e-9:
            return "won"
        return "failed" if len(self.circular_fraction_log) >= level["limit"] else ""

    def lab_used(self):
        return bool(self.lab_funds or self.lab_variants or self.lab_bay)

    def set_lab_funds(self, bonus):
        """GH-4: 0 or one of the Lab's steps, only before the chain starts (never on a custom chain)."""
        if self.tuning or not self.can_tune() or (bonus and bonus not in LAB_FUND_STEPS.values()):
            return False
        self.funds += bonus - self.lab_funds
        self.lab_funds = bonus
        return True

    def set_lab_variant(self, measure, on):
        """GH-4: swaps a measure for its variant before anything is bought."""
        if measure not in LAB_VARIANTS or not self.can_tune():
            return False
        self.lab_variants = [m for m in LAB_VARIANTS if (m == measure and on) or (m != measure and m in self.lab_variants)]
        return True

    def bay_cost(self):
        return self._scaled(LAB_BAY["cost"])

    def invest_bay(self):
        """GH-4: the fourth slot. The caller checks that the Lab has unlocked it."""
        cost = self.bay_cost()
        if self.puzzle is not None or self.lab_bay >= LAB_BAY["max"] or self.funds < cost:
            return False
        self.funds -= cost
        self.lab_bay += 1
        self.lifetime_investment_spend += cost
        return True

    def supply_per_unit(self, measure):
        source = LAB_VARIANTS if measure in self.lab_variants else None
        return source[measure]["supply"] if source else CIRCULARITY_INVESTMENTS[measure]["supply_per_unit"]

    def revenue_multiplier(self):
        """GH-10: +15% on everything sold per franchise level."""
        return 1.0 + FRANCHISE_REVENUE_BONUS * self.franchise

    def set_tier(self, tier):
        """GH-10: a goods tier, only before the first cycle and only once its franchise level is reached."""
        if not (isinstance(tier, str) and tier in GOODS_TIERS) or not self.can_choose_mode():
            return False
        if self.franchise < GOODS_TIERS[tier]["unlock"]:
            return False
        self.tier = tier
        return True

    def is_custom(self):
        """A chain on its own rules (the Sandbox Tuner, or the GH-26 heap): filed in Past Chains, never in the records."""
        return self.tuning is not None or self.landfill

    def set_landfill(self, on):
        """GH-26: only before the first cycle; it cannot be switched off once a rig has been bought."""
        if not self.can_choose_mode() or (self.landfill_rigs and not on):
            return False
        self.landfill = bool(on)
        return True

    def heap_left(self):
        return max(0.0, LANDFILL_HEAP - self.landfill_dug) if self.landfill else 0.0

    def rig_cost(self):
        return self._scaled(LANDFILL_RIG_COST)

    def can_buy_rig(self):
        return (
            self.landfill and self.puzzle is None and self.landfill_rigs < LANDFILL_RIG_MAX and self.heap_left() > 0
            and self.funds >= self.rig_cost()
        )

    def buy_rig(self):
        if not self.can_buy_rig():
            return False
        cost = self.rig_cost()
        self.funds -= cost
        self.landfill_rigs += 1
        self.lifetime_investment_spend += cost
        return True

    def landfill_mined(self):
        """GH-26: heap units the rigs bring in this cycle: never more than the rigs, the heap, or what is still needed
        after every other source, so dug material is never sold on as surplus."""
        if not (self.landfill and self.landfill_rigs):
            return 0.0
        others = sum(self._base_supply(m) for m in CIRCULARITY_INVESTMENTS) + self.imported_supply()
        return max(0.0, min(self.landfill_rigs * LANDFILL_RIG_UNITS, self.heap_left(), self.material_need() - others))

    def toxic_cost_per_unit(self):
        """GH-26: the bill on each mined unit; Repair and Reuse bring it down to nothing."""
        cover = (self.measure_supply("repair") + self.measure_supply("reuse")) / (LANDFILL_SAFE_SHARE * self.target)
        return LANDFILL_TOXIC_COST * max(0.0, 1.0 - cover)

    def franchise_bar(self):
        """The score (on the 50-unit scale) that opens the next franchise level; None at the top level."""
        return FRANCHISE_SCORE_BARS[self.franchise] if self.franchise < FRANCHISE_MAX_LEVEL else None

    def standard_score(self):
        return self.score_per_unit() * PRODUCTION_TARGET

    def franchise_ready(self):
        """GH-10: the loop has closed, the score passes the bar, and the chain is one that counts (not assisted, not custom)."""
        bar = self.franchise_bar()
        return (
            self.puzzle is None and bar is not None and self.first_loop_closed_cycle is not None and not self.assist_used
            and self.auto_tier == 0
            and not self.is_custom() and self.standard_score() >= bar
        )

    def can_tune(self):
        """H-2: the tuning changes prices and the starting funds, so it is only open before the first cycle AND
        before anything has been bought."""
        return self.can_choose_mode() and self.lifetime_investment_spend == 0

    def set_tuning(self, values):
        """H-2: applies a tuning (funds, target, cap, cost). Returns False when the values are out of range or the
        chain has begun; values equal to the normal rules clear the tuning instead."""
        if not self.can_tune() or not isinstance(values, dict):
            return False
        if tuning_in_range(values) is None:
            return False
        clean = clean_tuning(values)
        if clean is None:  # the normal rules: nothing custom about it
            return self.clear_tuning()
        self.tuning = clean
        self.lab_funds = 0  # a custom chain sets its own funds
        self.funds = clean["funds"]
        self.target = clean["target"]
        return True

    def clear_tuning(self):
        """H-2: back to the normal rules (funds and target return to the chain size's own)."""
        if not self.can_tune():
            return False
        self.tuning = None
        self.funds = STARTING_FUNDS + self.lab_funds
        self.target = CHAIN_SIZES[self.size]["target"]
        return True

    def cost_cap(self):
        """The hard ceiling of the extraction cost multiplier (normally MAX_COST_MULTIPLIER)."""
        return self.tuning["cap"] if self.tuning else MAX_COST_MULTIPLIER

    def _scaled(self, base):
        return base if not self.tuning else max(1, round(base * self.tuning["cost"]))

    def set_size(self, size):
        """H-25: Short / Standard / Long, only before anything has been produced (like the modes). A tuned chain
        has its own target, so the size buttons wait until the tuning is cleared."""
        if self.tuning or not (isinstance(size, str) and size in CHAIN_SIZES) or not self.can_choose_mode():
            return False
        self.size = size
        self.target = CHAIN_SIZES[size]["target"]
        return True

    def score_per_unit(self):
        """H-25: the score divided by the production target, so chains of different sizes compare."""
        return self.score() / self.target

    def can_choose_mode(self):
        """H13/H23: the modes change the rules of the whole chain, so they
        can only be picked before anything has been produced."""
        return self.puzzle is None and self.total_produced == 0 and self.cycle_number == 1

    def set_assist(self, mode):
        """H-8: Off / Hints / Guided. Switching it on at any point tags the chain as assisted for good
        (switching it off again does not untag it); unknown values are refused."""
        if not (isinstance(mode, str) and mode in ASSIST_MODES):
            return False
        self.assist = mode
        if mode != "off":
            self.assist_used = True
        return True

    def set_challenge_mode(self, on):
        if not self.can_choose_mode():
            return False
        self.challenge_mode = bool(on)
        return True

    def set_zero_waste(self, on):
        if not self.can_choose_mode():
            return False
        self.zero_waste = bool(on)
        return True

    def supply_multiplier(self):
        return (CHALLENGE_MODE_SUPPLY_MULTIPLIER if self.challenge_mode else 1.0) * GOODS_TIERS[self.tier]["supply"]

    def zero_waste_holding(self):
        """H23: still within the extraction cap. Soft by design: going over
        ends the challenge's own bragging rights, never blocks play."""
        return self.total_extracted <= ZERO_WASTE_EXTRACTION_CAP

    def measure_multiplier(self, measure):
        """H9: the focused measure's supply counts WASTE_STREAM_SPECIALIZATION_BONUS
        higher; the other two stay at their base rate."""
        focus = WASTE_STREAM_SPECIALIZATION_BONUS if self.waste_focus == measure else 0.0
        return 1.0 + focus + REDESIGN_SUPPLY_BONUS * self.redesign_level.get(measure, 0)

    def passport_source(self):
        """Where the traced unit comes from THIS cycle, drawn from the current
        supply mix (call before the cycle counter advances)."""
        need = self.material_need()
        extraction = self.new_extraction_needed()
        if need <= 0:
            return "extraction"
        shares = {"extraction": extraction / need}
        circular = 1.0 - shares["extraction"]
        parts = {m: self.measure_supply(m) for m in CIRCULARITY_INVESTMENTS}
        parts["trade"] = self.imported_supply()
        total = sum(parts.values())
        for name in ("repair", "reuse", "recycle", "trade"):
            shares[name] = circular * (parts[name] / total) if total > 0 else 0.0
        point = (self.cycle_number * _GOLDEN) % 1.0
        running = 0.0
        for name in PASSPORT_SOURCES:
            running += shares.get(name, 0.0)
            if point < running:
                return name
        return "extraction" if shares["extraction"] > 0 else max(PASSPORT_SOURCES[1:], key=lambda n: shares.get(n, 0.0))

    def passport_summary(self):
        """Counts over the recorded journey: (mined, recovered, longest run of recoveries)."""
        mined = sum(1 for e in self.passport if e["source"] == "extraction")
        recovered = len(self.passport) - mined
        longest = run = 0
        for e in self.passport:
            run = run + 1 if e["source"] != "extraction" else 0
            longest = max(longest, run)
        return mined, recovered, longest

    def material_need(self):
        """H17: units of material one cycle's production actually needs, after
        any demand-side culture campaign. Equals PRODUCTION_TARGET with none."""
        need = self.target * (1.0 - CULTURE_DEMAND_REDUCTION * self.culture_level)
        shock = self.active_shock()
        if shock is not None and shock["kind"] == "demand_surge":
            need *= SHOCK_DEMAND_MULTIPLIER
        return need

    def active_shock(self):
        """GH-3: this cycle's shock, or None (always None with the mode off)."""
        return self._shock_at(self.cycle_number) if self.market_shocks else None

    def _shock_at(self, cycle):
        return shock_for_cycle(cycle) if self.shock_plan is None else self.shock_plan.get(cycle)

    def next_shock(self):
        """GH-3: a NEW shock that starts next cycle (the early warning), else None."""
        if not self.market_shocks:
            return None
        coming = self._shock_at(self.cycle_number + 1)
        return coming if coming is not None and coming["step"] == 1 else None

    def blocked_partner(self):
        """GH-3: the trade partner a port strike has shut this cycle, or None."""
        shock = self.active_shock()
        return shock["partner"] if shock is not None and shock["kind"] == "port_strike" else None

    def shock_price_multiplier(self):
        shock = self.active_shock()
        return SHOCK_PRICE_MULTIPLIER if shock is not None and shock["kind"] == "price_spike" else 1.0

    def price_multiplier(self):
        """What a unit of new extraction actually costs this cycle: the damage multiplier times
        any price spike."""
        return self.extraction_cost_multiplier() * self.shock_price_multiplier()

    def purchase_units(self, kind):
        """Units a cycle one more purchase of `kind` supplies, with every multiplier applied."""
        if kind in CIRCULARITY_INVESTMENTS:
            return self.supply_multiplier() * self.supply_per_unit(kind) * self.measure_multiplier(kind)
        per_unit = {
            "trade": IMPORT_SUPPLY_PER_UNIT, "regional": REGIONAL_IMPORT_SUPPLY_PER_UNIT,
            "overseas": OVERSEAS_IMPORT_SUPPLY_PER_UNIT,
        }[kind]
        return self.supply_multiplier() * per_unit

    def purchase_gain(self, kind, count=1):
        """What `count` more purchases would really add this cycle: nothing when the kind is ruled out (a puzzle) or
        its partner is struck, and no more than the room under a Bottleneck cap."""
        if not self.allows(kind) or kind == self.blocked_partner():
            return 0.0
        units = self.purchase_units(kind) * count
        cap = self.throughput_cap(kind) if kind in CIRCULARITY_INVESTMENTS else None
        return units if cap is None else min(units, max(0.0, cap - self._uncapped_supply(kind)))

    def partner_supply(self, kind):
        """Units one trade partner imports per cycle (0 while a port strike shuts it)."""
        if kind == self.blocked_partner():
            return 0.0
        owned, per_unit = {
            "trade": (self.trade_link_investment, IMPORT_SUPPLY_PER_UNIT),
            "regional": (self.regional_trade_investment, REGIONAL_IMPORT_SUPPLY_PER_UNIT),
            "overseas": (self.overseas_trade_investment, OVERSEAS_IMPORT_SUPPLY_PER_UNIT),
        }[kind]
        return self.supply_multiplier() * owned * per_unit

    def culture_cost(self):
        return self._scaled(CULTURE_BASE_COST * (self.culture_level + 1))

    def invest_culture(self):
        if self.puzzle is not None or self.culture_level >= CULTURE_MAX_LEVEL:
            return False
        cost = self.culture_cost()
        if self.funds < cost:
            return False
        self.funds -= cost
        self.culture_level += 1
        self.lifetime_investment_spend += cost
        return True

    def redesign_unlocked(self):
        """H3: opens once the loop has closed at least once."""
        return self.puzzle is None and self.first_loop_closed_cycle is not None

    def redesign_cost(self, measure):
        return self._scaled(REDESIGN_BASE_COST * (self.redesign_level[measure] + 1))

    def redesign(self, measure):
        if measure not in self.redesign_level or not self.redesign_unlocked():
            return False
        if self.redesign_level[measure] >= REDESIGN_MAX_LEVEL:
            return False
        cost = self.redesign_cost(measure)
        if self.funds < cost:
            return False
        self.funds -= cost
        self.redesign_level[measure] += 1
        self.lifetime_investment_spend += cost
        return True

    def set_waste_focus(self, measure):
        """Freely switchable and free (the trade-off is structural: only one
        measure can carry the bonus at a time). None clears it."""
        if self.puzzle is not None or (measure is not None and not (isinstance(measure, str) and measure in CIRCULARITY_INVESTMENTS)):
            return False
        self.waste_focus = measure
        return True

    def _uncapped_supply(self, measure):
        """Units one measure supplies per cycle. Mined heap material (GH-26) counts as recycling, so every view of the
        supply (maps, passport, contribution lines) keeps summing to the same total."""
        supply = self._base_supply(measure)
        return supply + self.landfill_mined() if measure == "recycle" else supply

    def _base_supply(self, measure):
        """Units from the investments themselves, after every multiplier. The secret yard's built-in scrap line (GH-14)
        counts as recycling."""
        base = self.circularity_investment[measure] * self.supply_per_unit(measure) * self.measure_multiplier(measure)
        if measure == "reuse":
            base += self.lab_bay * LAB_BAY["supply"]  # GH-4: the fourth slot counts with reuse in every view
        if measure == "recycle":
            base += self.head_start
        return self.supply_multiplier() * base

    def measure_supply(self, measure):
        """Units one measure delivers per cycle: what it recovers, held to its throughput cap in Bottleneck mode."""
        supply = self._uncapped_supply(measure)
        cap = self.throughput_cap(measure)
        return supply if cap is None else min(supply, cap)

    def internal_circular_supply(self):
        """Units of this cycle's production target met by repair/reuse/
        recycling instead of new extraction — the chain's own capacity,
        before anything crossing in from the trade network."""
        return sum(self.measure_supply(c) for c in CIRCULARITY_INVESTMENTS)

    def supply_mix(self):
        """GH-15: each source's share (0..1) of the circular supply right now, over
        repair, reuse, recycle and trade; empty when nothing is supplied."""
        units = {m: self.measure_supply(m) for m in CIRCULARITY_INVESTMENTS}
        units["trade"] = self.imported_supply()
        total = sum(units.values())
        if total <= 0:
            return {}
        return {name: value / total for name, value in units.items()}

    def combo_level(self):
        """GH-12: the Perfect Cycle combo, the closed-loop streak counted up to COMBO_CAP."""
        return min(self.closed_loop_streak, COMBO_CAP)

    def next_combo_gain(self):
        """Bonus the NEXT perfect cycle would bank (0 for the first of a run)."""
        level = min(self.closed_loop_streak + 1, COMBO_CAP)
        return COMBO_BONUS_PER_LEVEL * max(0, level - 1)

    def can_buy_insurance(self):
        """GH-24: once per chain, and only with a streak worth protecting."""
        return (
            not self.insurance_used and self.closed_loop_streak >= 1 and self.funds >= INSURANCE_COST
        )

    def buy_insurance(self):
        if not self.can_buy_insurance():
            return False
        self.funds -= INSURANCE_COST
        self.insurance_used = True
        self.insurance_armed = True
        return True

    def note_loop_closed(self):
        """Records the chain's FIRST close (called by the closing action)."""
        if self.first_loop_closed_cycle is not None:
            return False
        self.first_loop_closed_cycle = self.cycle_number
        self.first_close_extracted = self.total_extracted
        self.first_close_trade_free = (
            self.trade_link_investment == 0
            and self.regional_trade_investment == 0
            and self.overseas_trade_investment == 0
        )
        return True

    def imported_supply(self):
        return sum(self.partner_supply(kind) for kind in PARTNER_COSTS)

    def circular_supply(self):
        """Total supply toward closing the loop: internal circularity
        plus whatever the trade link imports from the neighboring
        system(s)."""
        return self.internal_circular_supply() + self.imported_supply()

    def exportable_surplus(self):
        """H1 fix — the import/export asymmetry: this used to read
        `max(0.0, self.internal_circular_supply() - PRODUCTION_TARGET)`,
        so only excess *internal* circularity supply was ever sold
        outward for revenue. Excess *imported* supply (from either trade
        partner) simply evaporated — no revenue, no carry-over — even
        though the player paid real funds for that import capacity.
        That was an unjustified, wasteful asymmetry: internal overshoot
        was monetized every single cycle it persisted, imported
        overshoot never was. Fixed by looking at total circular_supply()
        (internal + imported) beyond the production target instead, so
        any supply this chain doesn't need this cycle — regardless of
        source — is sold outward rather than silently discarded."""
        return max(0.0, self.circular_supply() - self.material_need())

    def new_extraction_needed(self):
        """The straight-line default: whatever circular supply doesn't
        cover has to come from newly extracted raw material. Floored at
        zero — enough circularity investment closes the loop entirely."""
        return max(0.0, self.material_need() - self.circular_supply())

    def invest_trade_link(self):
        cost = self.unit_cost("trade")
        if self.funds < cost or not self.allows("trade"):
            return False
        self.funds -= cost
        self.trade_link_investment += 1
        self.lifetime_investment_spend += cost
        self.buys_now[BUY_KINDS.index("trade")] += 1
        return True

    def invest_regional_trade(self):
        """H8: the second trading partner — costs more per investment
        than the Local Trade Link but supplies more import capacity per
        unit (see REGIONAL_TRADE_COST/REGIONAL_IMPORT_SUPPLY_PER_UNIT
        above for the exact trade-off)."""
        cost = self.unit_cost("regional")
        if self.funds < cost or not self.allows("regional"):
            return False
        self.funds -= cost
        self.regional_trade_investment += 1
        self.lifetime_investment_spend += cost
        self.buys_now[BUY_KINDS.index("regional")] += 1
        return True

    def invest_overseas_trade(self):
        """H1: the third trading partner (see OVERSEAS_TRADE_COST)."""
        cost = self.unit_cost("overseas")
        if self.funds < cost or not self.allows("overseas"):
            return False
        self.funds -= cost
        self.overseas_trade_investment += 1
        self.lifetime_investment_spend += cost
        self.buys_now[BUY_KINDS.index("overseas")] += 1
        return True

    def unit_cost(self, kind):
        """H-14: the price of ONE purchase of `kind` (a circularity measure or a trade partner)."""
        if kind in CIRCULARITY_INVESTMENTS:
            return self._scaled((LAB_VARIANTS if kind in self.lab_variants else CIRCULARITY_INVESTMENTS)[kind]["cost"])
        return self._scaled(PARTNER_COSTS[kind])

    def affordable_count(self, kind, wanted):
        """H-14: how many of `wanted` purchases of `kind` the funds cover right now."""
        cost = self.unit_cost(kind)
        return max(0, min(int(wanted), int(self.funds // cost))) if self.allows(kind) else 0

    def invest_many(self, kind, count):
        """H-14: buys up to `count` of `kind`, one after the other, stopping when the funds run
        out. Returns how many were bought. Every purchase is the ordinary single purchase, so
        the lifetime tallies and the rules are exactly the same as clicking `count` times."""
        step = {
            "trade": self.invest_trade_link,
            "regional": self.invest_regional_trade,
            "overseas": self.invest_overseas_trade,
        }.get(kind)
        bought = 0
        for _ in range(max(0, int(count))):
            ok = step() if step else self.invest_circularity(kind)
            if not ok:
                break
            bought += 1
        return bought

    def extraction_cost_trend(self):
        """H8: 'rising' if last cycle's extraction pushed the per-unit
        extraction cost multiplier up, else 'steady' (also before any
        cycle has run). Damage never decays, so it can never get cheaper
        -- the honest options are pricier or unchanged."""
        if not self.circular_fraction_log:
            return "steady"
        last_extraction = self.target * (1.0 - self.circular_fraction_log[-1])
        prev_damage = min(1.0, (max(0.0, self.total_extracted - last_extraction) + self.legacy_damage) / ENVIRONMENTAL_DAMAGE_SCALE)
        prev_mult = 1.0 + prev_damage * (self.cost_cap() - 1.0)
        return "rising" if self.extraction_cost_multiplier() > prev_mult + 1e-9 else "steady"

    def is_loop_closed(self):
        return self.new_extraction_needed() <= 0.0

    def circular_fraction_this_cycle(self):
        """0..1 — the share of *this* cycle's production target that
        circularity investment covers, capped at 1 (fully closed)."""
        # Floored at zero: a demand surge can need more than the target in new material.
        return max(0.0, (self.target - self.new_extraction_needed()) / self.target)

    def lifetime_circular_fraction(self):
        """0..1 — the share of all production ever run through the chain
        that came from circular supply rather than new extraction."""
        if self.total_produced == 0:
            return 0.0
        circular_total = self.total_produced - self.total_extracted
        return max(0.0, circular_total / self.total_produced)

    def invest_circularity(self, measure):
        cost = self.unit_cost(measure)
        if self.funds < cost or not self.allows(measure):
            return False
        self.funds -= cost
        self.circularity_investment[measure] += 1
        self.lifetime_investment_spend += cost
        self.buys_now[BUY_KINDS.index(measure)] += 1
        return True

    def damage_fraction(self):
        """0..1 — cumulative land/emissions damage from lifetime new
        extraction, capped so extraction never becomes literally
        impossible, just steadily more expensive."""
        return min(1.0, (self.total_extracted + self.legacy_damage) / ENVIRONMENTAL_DAMAGE_SCALE)

    def extraction_cost_multiplier(self):
        return 1.0 + self.damage_fraction() * (self.cost_cap() - 1.0)

    def _snapshot(self):
        """A deep copy of every chain field except the undo point itself."""
        return copy.deepcopy({k: v for k, v in self.__dict__.items() if k != "rewind_snapshot"})

    def rewind_block_reason(self):
        """GH-18: None when a rewind is possible, else a short plain reason."""
        if self.rewind_used:
            return "used"
        if self.rewind_snapshot is None:
            return "no_point"
        if self.last_donation > 0:
            return "donated"
        return None

    def can_rewind(self):
        return self.rewind_block_reason() is None

    def rewind(self):
        """GH-18 / FY-39: one per chain. Puts the chain back exactly as it was before the last
        Advance Cycle (purchases made since are undone too) and spends the token. The career
        records, name plates and goods tried are NOT taken back: they record what happened."""
        if not self.can_rewind():
            return False
        saved = self.rewind_snapshot
        mark = self.auto_last
        self.__dict__.clear()
        self.__dict__.update(copy.deepcopy(saved))
        if self.auto_tier:
            self.auto_last = mark  # GH-9: the undone cycle is not owed again by the timer
        self.rewind_used = True
        self.rewind_snapshot = None
        return True

    def advance_cycle(self, note=""):
        if self.puzzle_outcome():
            return  # GH-6: a decided puzzle stops here
        self.rewind_snapshot = self._snapshot()
        funds_before = self.funds
        # H-10: what the cycle looked like going in (the supply mix, the partners that delivered, the price).
        ledger_units = {m: self.measure_supply(m) for m in CIRCULARITY_INVESTMENTS}
        ledger_trade = self.imported_supply()
        ledger_partners = "".join(
            letter for kind, letter in (("trade", "T"), ("regional", "R"), ("overseas", "O"))
            if self.partner_supply(kind) > 0
        )
        ledger_damage = self.damage_fraction() * 100.0
        ledger_multiplier = self.price_multiplier()
        extraction = self.new_extraction_needed()
        cost = extraction * EXTRACTION_COST_PER_UNIT * self.price_multiplier()
        mined = self.landfill_mined()  # GH-26
        cost += mined * self.toxic_cost_per_unit() if mined else 0.0
        if extraction <= 0.0 and self.active_shock() is not None:
            self.shocks_shrugged += 1  # GH-3: a closed cycle that landed on a shock
        revenue = self.target * SALE_PRICE_PER_UNIT * self.revenue_multiplier()
        surplus = self.exportable_surplus()
        if self.donate_surplus and surplus > 0:
            # H11: the surplus goes to the regional pool, not to market.
            export_revenue = 0.0
            self.last_donation = surplus
            self.lifetime_pool_donated += surplus
        else:
            export_revenue = surplus * EXPORT_PRICE_PER_UNIT * self.revenue_multiplier()
            self.last_donation = 0.0
        # A bad cycle (high damage plus a price spike or a demand surge) can wipe out the cycle's profit but
        # never takes funds the chain already holds.
        self.funds += max(0.0, revenue - cost + export_revenue)
        self.lifetime_export_revenue += export_revenue
        previous_after = self.ledger[-1]["funds_after"] if self.ledger else (STARTING_FUNDS if self.cycle_number == 1 else None)
        self.ledger.append({
            "cycle": self.cycle_number,
            "spent": None if previous_after is None else round(max(0.0, previous_after - funds_before), 1),
            "revenue": round(revenue, 1), "export": round(export_revenue, 1), "extraction_cost": round(cost, 1),
            "repair": round(ledger_units["repair"], 1), "reuse": round(ledger_units["reuse"], 1),
            "recycle": round(ledger_units["recycle"], 1), "trade": round(ledger_trade, 1),
            "extraction": round(extraction, 1), "damage": round(ledger_damage, 1),
            "multiplier": round(ledger_multiplier, 2), "partners": ledger_partners,
            "funds_after": round(self.funds, 1), "note": clean_note(note),
        })
        del self.ledger[:-LEDGER_MAX]
        # H19: closed-loop streak -- sticky best-ever value, same shape as
        # Grid's best_clean_streak. A cycle only counts toward the streak
        # if it needed zero new extraction (fully closed), matching
        # is_loop_closed()'s own definition.
        self.last_combo_gain = 0.0
        self.last_insurance_saved = False
        self.last_cycle_mix = None
        if extraction <= 0.0:
            # GH-12: the combo bonus uses the streak INCLUDING this cycle.
            self.last_cycle_mix = self.supply_mix()
            self.closed_loop_streak += 1
            self.best_closed_loop_streak = max(self.best_closed_loop_streak, self.closed_loop_streak)
            self.last_combo_gain = COMBO_BONUS_PER_LEVEL * max(0, min(self.closed_loop_streak, COMBO_CAP) - 1)
            self.perfect_bonus += self.last_combo_gain
        elif self.insurance_armed:
            # GH-24: the armed insurance freezes the streak through this one bad cycle.
            self.insurance_armed = False
            self.last_insurance_saved = True
        else:
            self.closed_loop_streak = 0
        self.buy_log.append(list(self.buys_now))  # H-26 / GH-28: this cycle's purchases, filed with the cycle
        del self.buy_log[:-LEDGER_MAX]
        self.buys_now = [0] * len(BUY_KINDS)
        self.passport.append({"cycle": self.cycle_number, "source": self.passport_source()})
        del self.passport[:-PASSPORT_MAX_ENTRIES]
        self.circular_fraction_log.append(self.circular_fraction_this_cycle())
        self.total_extracted += extraction
        self.total_produced += self.target
        self.landfill_dug += mined
        self.cycle_number += 1
        done = self.cycle_number - 1
        if self.rival_on and self.rival_crossover_cycle is None and self.funds > rival_funds_after(done, self.target):
            self.rival_crossover_cycle = done

    def score(self):
        """Profitability plus a direct reward for lifetime circular
        share — a fully closed, sustained loop earns the maximum bonus
        on top of whatever funds it generated."""
        return self.funds + self.lifetime_circular_fraction() * CIRCULARITY_BONUS_WEIGHT + self.perfect_bonus

    def circular_trend(self):
        """Compares the first half of cycles run to the second half —
        the hope-angle payoff: a visibly rising circular share is the
        direct reward for early circularity investment, not just a good
        final number."""
        n = len(self.circular_fraction_log)
        if n < 4:
            return None
        half = n // 2
        first_half_avg = sum(self.circular_fraction_log[:half]) / half
        second_half_avg = sum(self.circular_fraction_log[half:]) / (n - half)
        return first_half_avg, second_half_avg
