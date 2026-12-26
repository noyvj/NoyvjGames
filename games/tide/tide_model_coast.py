"""SettlementCoastMixin: the harbour works that change numbers (quota and fish stock ...). Every default changes nothing,
so the standard game and the pinned core-number tests are untouched."""

import math

from tide_coasts import tile_row_state
from tide_stories import HERITAGE_STORIES
from tide_rules import COASTLINE_ROWS, FLOODED, POP_PER_ROW, POP_PER_ROW_PER_TIER, RETREAT_COST, TIDE_AMPLITUDE, TIDE_PERIOD_FACTOR
from tide_keep import keep_add, c_amounts, c_bool, c_choice, c_ids, c_counts, c_float, c_int, field, hget, hset

# R4-TI-1: the quota dial. level -> (name, share of the normal catch, change to the fish stock each season).
QUOTA_LEVELS = {
    1: ("Rest the grounds", 0.6, 8),
    2: ("Light", 0.85, 4),
    3: ("Balanced", 1.0, 0),
    4: ("Heavy", 1.25, -6),
    5: ("Strip the grounds", 1.5, -12),
}
STOCK_FULL_CATCH = 60.0  # below this stock the nets start coming up short
STOCK_FLOOR_FACTOR = 0.2

field("quota", 3, c_int(1, 5, 3))
field("stock", 100.0, c_float(0.0, 100.0, 100.0))


# R4-TI-4: seaweed farms take up some acid locally and cost upkeep (kelp and seaweed beds can locally raise pH,
# NOAA Ocean Acidification Program research on kelp; the numbers here are the game's own).
SEAWEED_COST, SEAWEED_UPTAKE, SEAWEED_UPKEEP, SEAWEED_MAX = 40, 0.6, 2, 6
field("seaweed", 0, c_int(0, SEAWEED_MAX))


# R4-TI-5: a hatchery. Larvae die at far lower acidity than adult fish and feel it at once (no lag): an early warning.
HATCHERY_COST, HATCHERY_INCOME, HATCHERY_MAX, HATCHERY_SAFE, HATCHERY_DIE = 60, 12, 3, 8.0, 20.0
field("hatchery", 0, c_int(0, HATCHERY_MAX))


# R4-TI-6: king tides (the highest astronomical tides) come on a fixed, published calendar. A storm on one is worse.
KING_EVERY, KING_OFFSET, KING_SURGE_FACTOR = 4, 2, 1.5
field("king", False, c_bool)


# R4-TI-7: zoning bans new homes on the lowest row: less future damage, slower growth.
ZONE_DAMAGE_CUT, ZONE_GROWTH_SHARE = 0.1, 0.5
field("zoning", False, c_bool)


# R4-TI-8: beach nourishment trucks sand onto a flooded shore row. It washes away again after a few seasons.
SAND_COST, SAND_SEASONS = 70, 3
_ROW_KEYS = {str(r) for r in range(COASTLINE_ROWS)}
field("sand", {}, c_counts(_ROW_KEYS, 0, SAND_SEASONS))


# R4-TI-9: rain floods the town from behind the seawall. Drains and pumps are the defence; walls do not help.
RAIN_EVERY, RAIN_DAMAGE = 3, 40
DRAIN_COST, DRAIN_CUT, DRAIN_MAX = 50, 10, 2
PUMP_COST, PUMP_CUT, PUMP_UPKEEP, PUMP_MAX = 70, 15, 3, 2
field("rain", False, c_bool)
field("drains", 0, c_int(0, DRAIN_MAX))
field("pumps", 0, c_int(0, PUMP_MAX))


# R4-TI-10: tidal turbines earn with the strength of the tide, which follows a fixed cycle (no fuel, no acid).
TURBINE_COST, TURBINE_MAX, TURBINE_BASE, TURBINE_PER_TIDE = 80, 3, 3, 2
field("turbines", 0, c_int(0, TURBINE_MAX))


# R4-TI-12: where each season's money goes.
SPEND_NAMES = {"output": "Fishing and industry", "reduction": "Acidity reduction", "adaptation": "Walls and wetlands"}
field("spend", {}, c_amounts())
field("flow", {}, c_amounts())
field("opening", -1.0, c_float(-1.0, 10**7, -1.0))


# R4-TI-3: a town meeting every five seasons. Each plan: (who, what they say, funds, acidity, free wall units).
MEETING_EVERY = 5
MEETING_PLANS = {
    "fishers": ("The fishers", "Let the boats work harder this season. The money pays for everything else.", 45, 1.5, 0),
    "residents": ("The residents", "Put it into the sea defences. One wall section now, paid from the funds.", -20, 0.0, 1),
    "stewards": ("The water stewards", "Rest the water. Pay the crews to clear runoff before it reaches the sea.", -30, -2.0, 0),
    "compromise": ("A compromise", "A little of each: a short extra season for the boats and a runoff clean-up.", 10, -0.5, 0),
}
field("met", 0, c_int(0, 10**5))


# R4-PI-4: a survey robot scans one stretch of sea a season and leaves a buoy there. Each stretch has its own water.
BUOY_SITES = (
    ("Harbour mouth", 1.0), ("Ferry lane", 1.1), ("Oyster flats", 1.2), ("Kelp edge", 0.8), ("Old jetty", 1.3), ("North bank", 0.9),
    ("Deep channel", 1.15), ("Sand spit", 0.95), ("River mouth", 1.35), ("Seal rocks", 0.75), ("Lighthouse reef", 0.85), ("Far buoy", 0.7),
)
_BUOY_IDS = set(range(len(BUOY_SITES)))
field("buoys", [], c_ids(_BUOY_IDS))
field("scanned", 0, c_int(0, 10**5))


# R4-PI-5: three standing goals, reached in any order; each unlocks a named upgrade for this run.
GOAL_LEVEL = 5
STANDING_GOALS = {
    "seawall": ("Seawall level 5", "Stone Toe", "storm surges are 10% weaker"),
    "reef": ("Reef level 5", "Living Breakwater", "the reef takes up 0.3 acidity a season"),
    "fleet": ("Fleet level 5", "Cold Store", "output earns 10% more"),
}
STONE_TOE_SURGE, BREAKWATER_UPTAKE, COLD_STORE_INCOME = 0.9, 0.3, 1.1
field("goals", [], c_ids(set(STANDING_GOALS)))  # upgrades the player has fitted
field("reached", [], c_ids(set(STANDING_GOALS)))  # goals met, even if the level later drops


# R4-PI-9: the Warden Engine. What you do with it changes a number only for the two working choices.
WARDEN_REPAIR_COST, WARDEN_SURGE, WARDEN_SCRAP_FUNDS = 60, 0.85, 40
field("warden", "", c_choice(("repair", "scrap", "honour")))
field("warden_read", 0, c_int(0, 3))


# R4-PI-11: shells wash up after storms, ten of each kind, in a fixed order. No luck.
SHELL_NAMES = {
    "Shrugged Off": ("Pale cockle", "Banded periwinkle", "Butter clam", "Little tower shell", "Painted top shell",
                     "Pink tellin", "Cream whelk egg case", "Striped venus", "Tortoise limpet", "Glass-green nerite"),
    "Battered": ("Chipped scallop", "Barnacled mussel", "Worn whelk", "Split razor shell", "Holed slipper limpet",
                 "Scarred oyster", "Rolled cowrie", "Cracked sand dollar", "Frosted sea urchin test", "Knotted conch"),
    "Breached": ("Deep-grey ark shell", "Black horse mussel", "Heavy quahog", "Ridged murex", "Great spiral shell",
                 "Moon snail", "Pearl-lined ormer", "Dark cuttlebone", "Coral-crusted clam", "Lantern shell"),
}
SHELL_IDS = tuple(name for names in SHELL_NAMES.values() for name in names)


def _clean_pending(value):
    return [v for v in value if isinstance(v, str) and v in SHELL_NAMES][:20] if isinstance(value, list) else []


field("storm_wrack", [], _clean_pending)  # storms whose shell is not on the shelf yet


# R4-PI-13: the one-off water boost for solving the acid balance board.
ACID_BOOST = 2.0
field("acid_boost", False, c_bool)


# R4-PI-14: clearing a drain puzzle lets the next storm or heavy rain cost a third less, once.
DRAIN_BOOST_SHARE = 0.7
field("drain_boost", False, c_bool)


# R4-PI-23: harbour residents. Gifts cost a little; a favourite counts double, a hated thing sets you back.
GIFT_COST, FRIEND_PERK_AT, FRIEND_MAX = 10, 5, 8
GIFTS = ("Fresh bread", "Sea glass", "Coil of rope", "Jar of honey", "Old almanac", "Smoked fish", "Wildflowers", "Lamp oil")
RESIDENTS = {
    "ada": {"name": "Ada, the net mender", "love": "Coil of rope", "like": ("Lamp oil", "Fresh bread"), "hate": "Smoked fish",
            "hints": ("'My hands are never idle. Something to tie with is never wasted.'", "'I smell fish all day. Spare me it at night.'"),
            "perk": "output earns 5% more"},
    "bram": {"name": "Bram, the mason", "love": "Jar of honey", "like": ("Fresh bread", "Wildflowers"), "hate": "Sea glass",
             "hints": ("'A sweet thing on a cold wall. That is living.'", "'Do not bring me glass. I spend my days picking it out of mortar.'"),
             "perk": "adaptation costs 10% less"},
    "cleo": {"name": "Cleo, the teacher", "love": "Old almanac", "like": ("Sea glass", "Wildflowers"), "hate": "Lamp oil",
             "hints": ("'Old tables of tides and moons. The children love to check them.'", "'The smell of lamp oil gives me a headache.'"),
             "perk": "the school's runoff patrol takes up 0.3 acidity a season"},
    "dov": {"name": "Dov, the fisher", "love": "Smoked fish", "like": ("Lamp oil", "Coil of rope"), "hate": "Old almanac",
            "hints": ("'Someone else's smoking recipe? I will take that every time.'", "'Do not hand me a book full of tides. I live them.'"),
            "perk": "storm surges are 5% weaker"},
}
field("friends", {}, c_counts(set(RESIDENTS), 0, FRIEND_MAX))
field("gifted", {}, c_counts(set(RESIDENTS), 0, 10**5))


class SettlementCoastMixin:
    """A fourth part of SettlementState; `_coast_init()` is called at the end of the town `__init__`."""

    def _coast_init(self):
        self.harbour = {}

    def extras_ok(self):
        """Harbour works are off in Harbor Trials and the Daily Tide, whose par scores assume the standard rules."""
        return not (self.trial or self.daily)

    # ---- hooks read by advance_season() and the storm rules --------------
    def set_quota(self, level):
        if level not in QUOTA_LEVELS or not self.extras_ok():
            return False
        hset(self, "quota", level)
        return True

    def stock_factor(self):
        return max(STOCK_FLOOR_FACTOR, min(1.0, hget(self, "stock") / STOCK_FULL_CATCH))

    def coast_fishing_factor(self):
        return QUOTA_LEVELS[hget(self, "quota")][1] * self.stock_factor()

    def coast_income_factor(self):
        factor = COLD_STORE_INCOME if self.has_upgrade("fleet") else 1.0
        return factor * 1.05 if self.has_perk("ada") else factor

    def coast_acidity_uptake(self):
        uptake = hget(self, "seaweed") * SEAWEED_UPTAKE
        uptake += BREAKWATER_UPTAKE if self.has_upgrade("reef") else 0.0
        return uptake + 0.3 if self.has_perk("cleo") else uptake

    def coast_damage_factor(self):
        return 1.0 - ZONE_DAMAGE_CUT if hget(self, "zoning") else 1.0

    def coast_surge_factor(self):
        factor = STONE_TOE_SURGE if self.has_upgrade("seawall") else 1.0
        if hget(self, "drain_boost"):
            factor *= DRAIN_BOOST_SHARE
        if self.has_perk("dov"):
            factor *= 0.95
        if hget(self, "warden") == "repair":
            factor *= WARDEN_SURGE
        wait = self.seasons_until_storm()
        if hget(self, "king") and self.extras_ok() and wait is not None and self.is_king_season(self.season + wait):
            factor *= KING_SURGE_FACTOR
        return factor

    # ---- R4-TI-4 seaweed farms ------------------------------------------
    def build_seaweed(self):
        farms = hget(self, "seaweed")
        if not self.extras_ok() or farms >= SEAWEED_MAX or not self.pay(SEAWEED_COST, "Seaweed"):
            return False
        hset(self, "seaweed", farms + 1)
        self._log_ticker(f"Seaweed farm {farms + 1} of {SEAWEED_MAX} planted: it takes up {SEAWEED_UPTAKE} acidity a season and costs {SEAWEED_UPKEEP} funds a season.")
        self._chronicle_event("Seaweed farms were planted along the shore.")
        return True

    def pay(self, cost, label):
        """Spends funds on a harbour work; False when there is not enough."""
        if self.funds < cost:
            return False
        self.funds -= cost
        self.note_spend(label, cost)
        return True

    def upkeep(self, cost, label, parts):
        paid = min(self.funds, cost)
        if paid > 0:
            self.funds -= paid
            parts["funds"].append((label, -paid))

    # ---- R4-TI-5 hatchery ------------------------------------------------
    def build_hatchery(self):
        level = hget(self, "hatchery")
        if not self.extras_ok() or level >= HATCHERY_MAX or not self.pay(HATCHERY_COST, "Hatchery"):
            return False
        hset(self, "hatchery", level + 1)
        self._log_ticker(f"The hatchery is now level {level + 1}.")
        return True

    def hatchery_health(self):
        return max(0.0, min(1.0, (HATCHERY_DIE - self.acidity) / (HATCHERY_DIE - HATCHERY_SAFE)))

    # ---- R4-TI-6 king tides ----------------------------------------------
    def set_king_tides(self, on):
        if not self.extras_ok():
            return False
        hset(self, "king", bool(on))
        return True

    def is_king_season(self, season):
        return season % KING_EVERY == KING_OFFSET

    def next_king_seasons(self, count=3):
        first = self.season + (KING_OFFSET - self.season) % KING_EVERY
        return [first + KING_EVERY * i for i in range(count)]

    # ---- R4-TI-7 zoning ----------------------------------------------------
    def set_zoning(self, on):
        if not self.extras_ok():
            return False
        hset(self, "zoning", bool(on))
        self._log_ticker("Zoning: no new homes on the lowest row." if on else "Zoning lifted: homes may be built on the lowest row again.")
        return True

    def growth_room(self):
        """(housing that new residents may fill, growth rate factor). Nobody already living there is moved."""
        capacity = self.housing_capacity()
        if not hget(self, "zoning"):
            return capacity, 1.0
        if not self.row_lost(COASTLINE_ROWS - 1):
            capacity -= POP_PER_ROW + POP_PER_ROW_PER_TIER * self.current_tier_index()
        return capacity, ZONE_GROWTH_SHARE

    # ---- R4-TI-8 beach nourishment ---------------------------------------
    def sanded(self, row):
        return str(row) in hget(self, "sand")

    def sandable_rows(self):
        """Rows the sea has taken (not ones given up by retreat) that have no sand on them now."""
        return [r for r in range(COASTLINE_ROWS)
                if r not in self.retreat_rows and not self.sanded(r) and tile_row_state(r, self.sea_level, self.coastline) == FLOODED]

    def nourish(self, row):
        if not self.extras_ok() or row not in self.sandable_rows() or not self.pay(SAND_COST, "Beach sand"):
            return False
        sand = hget(self, "sand")
        sand[str(row)] = SAND_SEASONS
        hset(self, "sand", sand)
        self._log_ticker(f"Sand was trucked onto row {row + 1}. It will hold for {SAND_SEASONS} seasons, then the sea takes it back.")
        return True

    # ---- R4-TI-9 rain flooding ---------------------------------------------
    def set_rain_seasons(self, on):
        if not self.extras_ok():
            return False
        hset(self, "rain", bool(on))
        return True

    def build_drainage(self, kind):
        cost, most = (DRAIN_COST, DRAIN_MAX) if kind == "drains" else (PUMP_COST, PUMP_MAX)
        have = hget(self, kind) if kind in ("drains", "pumps") else most
        if not self.extras_ok() or have >= most or not self.pay(cost, "Drainage"):
            return False
        hset(self, kind, have + 1)
        self._log_ticker(f"Built a {'storm drain' if kind == 'drains' else 'pumping station'} ({have + 1} of {most}).")
        return True

    def seasons_until_rain(self):
        return (-self.season) % RAIN_EVERY

    def rain_damage(self):
        return max(0, RAIN_DAMAGE - hget(self, "drains") * DRAIN_CUT - hget(self, "pumps") * PUMP_CUT)

    # ---- R4-TI-10 tidal power ----------------------------------------------
    def build_turbine(self):
        have = hget(self, "turbines")
        if not self.extras_ok() or have >= TURBINE_MAX or not self.pay(TURBINE_COST, "Tidal turbine"):
            return False
        hset(self, "turbines", have + 1)
        self._log_ticker(f"A tidal turbine went into the channel ({have + 1} of {TURBINE_MAX}). Its income rises and falls with the tide.")
        return True

    def turbine_income(self, season=None):
        """What one turbine earns in `season` (this one by default): a strong tide, high or low, moves more water."""
        season = self.season if season is None else season
        return round(TURBINE_BASE + abs(TIDE_AMPLITUDE * math.sin(season * TIDE_PERIOD_FACTOR)) * TURBINE_PER_TIDE)

    # ---- R4-TI-12 money flow -----------------------------------------------
    def note_spend(self, label, amount):
        spend = hget(self, "spend")
        spend[label] = spend.get(label, 0) + amount
        hset(self, "spend", spend)

    def opening_funds(self):
        """Funds at the start of this season (None when a save from before this view cannot say)."""
        opening = hget(self, "opening")
        if opening >= 0:
            return opening
        return float(self.workshop["funds"]) if self.season == 1 else None

    def _close_money_flow(self):
        """Called once a season has resolved: turns the season's spending and results into the last-season record."""
        funds = self.last_breakdown["funds"]
        flow = {}
        for label, amount in hget(self, "spend").items():
            flow[label] = flow.get(label, 0) - amount
        opening = self.opening_funds()
        if opening is not None:
            other = funds["from"] - opening - sum(flow.values())
            if abs(other) >= 0.5:
                flow["Crew, heritage, bracing and deals"] = other
        for label, amount in funds["parts"]:
            if amount:
                flow[label] = flow.get(label, 0) + amount
        hset(self, "flow", {k: round(v, 1) for k, v in flow.items() if round(v, 1)})
        hset(self, "spend", {})
        hset(self, "opening", round(self.funds, 1))

    def reveal_story(self, site_id):
        """R4-TI-14: protecting a site tells its story and keeps it on the shelf."""
        story = HERITAGE_STORIES.get(site_id)
        if story:
            keep_add("stories", site_id)
            self._log_ticker("Saved, and with it a story: " + " ".join(story))

    # ---- R4-TI-2 managed retreat: three points of view ----------------------
    def retreat_voices(self, row):
        per_row = POP_PER_ROW + POP_PER_ROW_PER_TIER * self.current_tier_index()
        return [
            f"Residents: row {row + 1} houses {per_row} people who would move inland. 'We are leaving homes we built; make the new ones worth it.'",
            f"Farmers: inland fields would be used for the new homes. 'With fishing yield at {self.fish_yield_multiplier() * 100:.0f}% we cannot spare the land.'",
            f"Council: the retreat costs {RETREAT_COST} funds; you have {self.funds:.0f}. 'Cheaper than rebuilding after every storm, but we will be asked why.'",
        ]

    # ---- R4-TI-3 town meeting ----------------------------------------------
    def meeting_number(self):
        """1 from season 6, 2 from season 11 and so on; 0 before the first."""
        return (self.season - 1) // MEETING_EVERY

    def meeting_open(self):
        return self.extras_ok() and self.meeting_number() > hget(self, "met")

    def meeting_choose(self, plan_id):
        plan = MEETING_PLANS.get(plan_id)
        if plan is None or not self.meeting_open():
            return False
        who, _words, funds, acidity, walls = plan
        if funds < 0 and not self.pay(-funds, "Town meeting"):
            return False
        if funds > 0:
            self.funds += funds
            self.note_spend("Town meeting", -funds)
        self.acidity = max(0.0, self.acidity + acidity)
        self.max_acidity_ever = max(self.max_acidity_ever, self.acidity)
        self.max_funds_ever = max(self.max_funds_ever, self.funds)
        old_tier_index = self.current_tier_index()
        self.capacity["adaptation"] += walls
        self.note_new_tier(old_tier_index)
        hset(self, "met", self.meeting_number())
        self._log_ticker(f"Town meeting: the town went with {who.lower()}.")
        self._chronicle_event(f"At the town meeting the town chose the plan of {who.lower()}.")
        return True

    # ---- R4-PI-4 survey robot ------------------------------------------------
    def can_scan(self):
        return hget(self, "scanned") != self.season

    def scan_site(self, index):
        if index not in _BUOY_IDS or index in hget(self, "buoys") or not self.can_scan():
            return False
        hset(self, "buoys", hget(self, "buoys") + [index])
        hset(self, "scanned", self.season)
        keep_add("buoys", str(index))
        name, _share = BUOY_SITES[index]
        self._log_ticker(f"The survey robot reads {self.site_acidity(index):.1f} acidity at the {name.lower()} and leaves a buoy.")
        return True

    def site_acidity(self, index):
        return self.acidity * BUOY_SITES[index][1]

    # ---- R4-PI-5 standing goals ------------------------------------------------
    def goal_level(self, goal_id):
        if goal_id == "seawall":
            return self.capacity["adaptation"]
        if goal_id == "fleet":
            return self.capacity["output"]
        return sum(max(0, tile) for tile in self.reef)

    def has_upgrade(self, goal_id):
        return goal_id in hget(self, "goals")

    def check_goals(self):
        """Latches any goal that has been reached. Standard play only; nothing in Trials or the Daily Tide."""
        if not self.extras_ok():
            return
        for goal_id, (label, upgrade, _effect) in STANDING_GOALS.items():
            if goal_id not in hget(self, "reached") and self.goal_level(goal_id) >= GOAL_LEVEL:
                hset(self, "reached", hget(self, "reached") + [goal_id])
                self._log_ticker(f"{label} reached: the {upgrade} can be fitted (Three standing goals).")

    def fit_upgrade(self, goal_id):
        """A reached goal's upgrade changes numbers only once the player fits it."""
        if not self.extras_ok() or self.has_upgrade(goal_id) or goal_id not in hget(self, "reached"):
            return False
        hset(self, "goals", hget(self, "goals") + [goal_id])
        return True

    # ---- R4-PI-9 the Warden Engine -------------------------------------------
    def warden_choose(self, choice):
        if choice not in ("repair", "scrap", "honour") or hget(self, "warden") or not self.extras_ok():
            return False
        if choice == "repair" and not self.pay(WARDEN_REPAIR_COST, "Warden repairs"):
            return False
        if choice == "scrap":
            self.funds += WARDEN_SCRAP_FUNDS
            self.note_spend("Warden sold for parts", -WARDEN_SCRAP_FUNDS)
        hset(self, "warden", choice)
        self._chronicle_event({"repair": "The Warden Engine was repaired and set back on the wall.",
                               "scrap": "The Warden Engine was taken apart and sold.",
                               "honour": "The town put a plaque on the Warden Engine and let it rest."}[choice])
        return True

    # ---- R4-PI-11 shell shelf ------------------------------------------------
    def note_storm_wrack(self):
        """After a storm: remember its kind. The shell goes on the shelf when the page next draws the live town, so
        planner and rival simulations never earn one."""
        if self.storm_log and self.storm_log[-1]["season"] == self.season:
            hset(self, "storm_wrack", (hget(self, "storm_wrack") + [self.last_storm_result])[-20:])

    def take_acid_boost(self):
        if hget(self, "acid_boost") or not self.extras_ok():
            return False
        hset(self, "acid_boost", True)
        self.acidity = max(0.0, self.acidity - ACID_BOOST)
        self._log_ticker(f"The carbonate balance was restored: acidity fell by {ACID_BOOST:g}, once this run.")
        return True

    def take_drain_boost(self):
        if hget(self, "drain_boost") or not self.extras_ok():
            return False
        hset(self, "drain_boost", True)
        return True

    def spend_drain_boost(self):
        """True when a drain puzzle had a boost waiting; it is used up."""
        if not hget(self, "drain_boost"):
            return False
        hset(self, "drain_boost", False)
        return True

    # ---- R4-PI-23 residents --------------------------------------------------
    def friendship(self, who):
        return hget(self, "friends").get(who, 0)

    def has_perk(self, who):
        return self.friendship(who) >= FRIEND_PERK_AT

    def give_gift(self, who, gift):
        """+2 for the favourite, +1 for a liked thing, -1 for the hated one, 0 otherwise. One gift a season each."""
        person = RESIDENTS.get(who)
        if person is None or gift not in GIFTS or not self.extras_ok() or hget(self, "gifted").get(who) == self.season:
            return None
        if not self.pay(GIFT_COST, "Gifts"):
            return None
        change = 2 if gift == person["love"] else 1 if gift in person["like"] else -1 if gift == person["hate"] else 0
        had_perk = self.has_perk(who)
        friends = hget(self, "friends")
        friends[who] = max(0, min(FRIEND_MAX, self.friendship(who) + change))
        hset(self, "friends", {k: v for k, v in friends.items() if v})
        gifted = hget(self, "gifted")
        gifted[who] = self.season
        hset(self, "gifted", gifted)
        if self.has_perk(who) and not had_perk:
            self._log_ticker(f"{person['name']} is a real friend now: {person['perk']}.")
        return change

    def _advance_coast(self, newly_flooded):
        """Runs once per resolved season after storms; returns breakdown parts to add."""
        parts = {"funds": [], "acidity": []}
        self._advance_stock()
        farms = hget(self, "seaweed")
        if farms:
            parts["acidity"].append(("Seaweed farms pulling it down", -farms * SEAWEED_UPTAKE))
            self.upkeep(farms * SEAWEED_UPKEEP, "Seaweed upkeep", parts)
        level = hget(self, "hatchery")
        if level:
            health = self.hatchery_health()
            earned = level * HATCHERY_INCOME * health
            if earned:
                self.funds += earned
                parts["funds"].append(("Hatchery", earned))
            if health < 1.0:
                self._log_ticker(f"Hatchery warning: the young are struggling at acidity {self.acidity:.1f} "
                                 f"({health * 100:.0f}% survive). Adult fish will feel this water in {self._effective_fish_lag()} seasons.")
        sand = hget(self, "sand")
        if sand:
            left = {row: n - 1 for row, n in sand.items() if n > 1}
            for row in sand:
                if row not in left:
                    self._log_ticker(f"The sand on row {int(row) + 1} has washed away. Nourishment buys time, not ground.")
            hset(self, "sand", left)
        if hget(self, "pumps"):
            self.upkeep(hget(self, "pumps") * PUMP_UPKEEP, "Pump upkeep", parts)
        if hget(self, "rain") and self.season % RAIN_EVERY == 0:
            boosted = self.spend_drain_boost()
            cost = min(self.funds, self.rain_damage() * (DRAIN_BOOST_SHARE if boosted else 1.0))
            self.funds -= cost
            if cost:
                parts["funds"].append(("Rain flooding", -cost))
            self._log_ticker(f"Heavy rain: water came from behind the walls and cost {cost:.0f} funds." if cost
                             else "Heavy rain fell, and the drains and pumps carried it all away.")
        turbines = hget(self, "turbines")
        if turbines:
            earned = turbines * self.turbine_income()
            self.funds += earned
            parts["funds"].append(("Tidal power", earned))
        self.check_goals()
        self.note_storm_wrack()
        if self.storm_log and self.storm_log[-1]["season"] == self.season:
            self.spend_drain_boost()  # this storm was the "next one"
        return parts

    def _advance_stock(self):
        before = hget(self, "stock")
        after = max(0.0, min(100.0, before + QUOTA_LEVELS[hget(self, "quota")][2]))
        hset(self, "stock", after)
        if before >= STOCK_FULL_CATCH > after:
            self._log_ticker("Overfishing: the fish stock is thin and the nets are coming up short. A lighter quota lets it recover.")
            self._chronicle_event("The quota stayed high and the fish stock thinned.")
