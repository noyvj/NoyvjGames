"""SettlementState, extras mixin: the Reef Builder (GD-7) and the Lucky Catch (GD-13).

Both are things the player chooses to do, so a settlement that never touches them plays exactly as before: an empty
reef changes no fish yield and no surge, and the net is only cast when the player casts it."""

REEF_ROWS = 3
REEF_COLS = 4
REEF_TILES = REEF_ROWS * REEF_COLS
REEF_BLEACHED = -1  # a tile holds 0 (empty), 1 to REEF_MAX_STAGE (young, grown, mature) or REEF_BLEACHED
REEF_MAX_STAGE = 3
REEF_BLEACH_ACIDITY = 15.0  # a season that ends at or above this bleaches every living coral; they recover once it falls
REEF_FISH_PER_STAGE = 0.01  # each healthy tile adds this per growth stage to the fishing yield
REEF_FISH_PER_PAIR = 0.01  # and each pair of healthy tiles side by side adds this
REEF_FISH_CAP = 0.20
REEF_SURGE_PER_STAGE = 0.02  # each healthy tile softens a storm surge by this per growth stage
REEF_SURGE_CAP = 0.25

# GD-10 Harbor Trials: a trial run is scored when its last season resolves: population, plus a fixed number of points for
# every heritage site protected, up to TRIAL_FISH_POINTS for the fishing yield and half of the damage the walls avoided
# (the hope-angle number the game already shows). Nothing here is left to chance.
TRIAL_POINTS_PER_SITE = 15
TRIAL_FISH_POINTS = 40
TRIAL_SAVED_DIVISOR = 2

CATCH_EVERY = 3  # a shoal passes after every third resolved season, and waits until the net is cast
CATCH_BASE = 35  # the haul at full fishing yield; it shrinks with the yield, down to CATCH_MIN
CATCH_MIN = 5
# (id, name, one plain line). The fixed order is the order the catches arrive in, so the collection is never luck.
FISH_SPECIES = (
    ("sardine", "Sardine", "Small, silver and found in huge shoals."),
    ("herring", "Herring", "A shoaling fish that feeds near the surface."),
    ("mackerel", "Mackerel", "Fast, striped swimmers that chase small fish."),
    ("anchovy", "Anchovy", "Tiny fish that larger fish feed on."),
    ("cod", "Cod", "A cold-water fish that feeds near the bottom."),
    ("haddock", "Haddock", "Has a dark thumbprint-like patch behind the gill."),
    ("plaice", "Plaice", "A flatfish with orange spots."),
    ("sea_bass", "Sea bass", "A silver hunter of rocky coasts."),
    ("mullet", "Grey mullet", "Grazes on the bottom of shallow harbours."),
    ("squid", "Squid", "Soft-bodied and quick, with eight arms and two tentacles."),
    ("skate", "Skate", "A flat relative of sharks that glides over sand."),
    ("tuna", "Tuna", "A big, fast swimmer of open water."),
)
FISH_SPECIES_IDS = tuple(entry[0] for entry in FISH_SPECIES)


def reef_neighbours(index):
    """Tile indices directly left, right, above and below (the plot is REEF_ROWS rows of REEF_COLS)."""
    row, col = divmod(index, REEF_COLS)
    out = []
    if col > 0:
        out.append(index - 1)
    if col < REEF_COLS - 1:
        out.append(index + 1)
    if row > 0:
        out.append(index - REEF_COLS)
    if row < REEF_ROWS - 1:
        out.append(index + REEF_COLS)
    return out


class SettlementExtrasMixin:
    """SettlementState, extras: the reef plot and the Lucky Catch. `_extras_init()` is called at the end of `__init__`."""

    def _extras_init(self):
        self.reef = [0] * REEF_TILES  # GD-7
        self.catch_species = []  # GD-13: the species id of each net cast this run, in order
        # GD-10: the Harbor Trial this run belongs to ({"id", "seasons", "par", "gold", "cap", "done", "score"}) or None.
        self.trial = None
        # GD-2: the Harbor Charter perks this run was started with ({"perks": [effect ids], "bonus": the season of the
        # report the extra monitoring charge was last used after}) or None for an ordinary run.
        self.charter = None
        # The harbour map: [[stretch 0-7, "wall" or "wetland"], ...], one entry per placed Adaptation unit.
        self.coast_units = []

    # ---- GD-10 Harbor Trials -----------------------------------------------
    def invest_allowed(self):
        """False only inside a trial that caps investments per season, once the cap is used up (funds are not touched)."""
        cap = self.trial.get("cap") if self.trial else None
        return not cap or sum(self.buys_now) < cap

    def trial_score(self):
        """Population + 15 per protected heritage site + fishing yield (0 to 40) + half the damage avoided, as it stands."""
        return (int(self.population) + TRIAL_POINTS_PER_SITE * self.protected_heritage_count()
                + round(self.fish_yield_multiplier() * TRIAL_FISH_POINTS) + round(self.damage_saved() / TRIAL_SAVED_DIVISOR))

    def trial_seasons_left(self):
        return max(0, self.trial["seasons"] - (self.season - 1)) if self.trial else 0

    def _trial_check(self):
        """Called at the end of advance_season(): books the score once, at exactly the trial's last season (so Advance x5 can
        run past it without changing the result), and tells the ticker."""
        trial = self.trial
        if not trial or trial.get("done") or self.season - 1 < trial["seasons"]:
            return False
        trial["done"], trial["score"] = True, self.trial_score()
        self._log_ticker(f"Harbor Trial complete: {trial['score']} points. You can keep playing; the result is kept.")
        return True

    # ---- GD-7 Reef Builder ---------------------------------------------------------------------------------------
    def reef_planted(self):
        return sum(1 for tile in self.reef if tile != 0)

    def reef_points_free(self):
        """One point per Reduction investment, spent for good on planting a tile (planting never costs funds)."""
        return max(0, self.capacity["reduction"] - self.reef_planted())

    def plant_coral(self, index):
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < REEF_TILES:
            return False
        if self.reef[index] != 0 or self.reef_points_free() < 1:
            return False
        self.reef[index] = 1
        self._log_ticker(f"A coral was planted on reef tile {index + 1}.")
        return True

    def reef_stage(self, index):
        """The growth stage of a healthy tile (0 for empty and for bleached)."""
        return max(0, self.reef[index])

    def reef_stage_total(self):
        return sum(max(0, tile) for tile in self.reef)

    def reef_pairs(self):
        """Pairs of healthy tiles side by side (each pair counted once)."""
        pairs = 0
        for index in range(REEF_TILES):
            if self.reef[index] > 0:
                pairs += sum(1 for other in reef_neighbours(index) if other > index and self.reef[other] > 0)
        return pairs

    def reef_fish_bonus(self):
        return min(REEF_FISH_CAP, self.reef_stage_total() * REEF_FISH_PER_STAGE + self.reef_pairs() * REEF_FISH_PER_PAIR)

    def reef_surge_cut(self):
        return min(REEF_SURGE_CAP, self.reef_stage_total() * REEF_SURGE_PER_STAGE)

    def reef_boost(self, fish_yield):
        """The fishing yield with the reef's help. It lifts a low yield toward 100% and never above it, and an empty
        or fully bleached reef returns the number untouched."""
        bonus = self.reef_fish_bonus()
        return fish_yield if bonus <= 0 else min(1.0, fish_yield * (1 + bonus))

    def reef_bleaching(self):
        return self.acidity >= REEF_BLEACH_ACIDITY and any(tile != 0 for tile in self.reef)

    def _advance_reef(self):
        """Called by advance_season once this season's acidity is known: corals grow one stage a season, bleach while
        acidity is at or above REEF_BLEACH_ACIDITY and, once it falls, come back as young corals. Nothing is removed."""
        if not any(self.reef):
            return
        bleach = self.acidity >= REEF_BLEACH_ACIDITY
        before = list(self.reef)
        for index, tile in enumerate(self.reef):
            if tile > 0:
                self.reef[index] = REEF_BLEACHED if bleach else min(REEF_MAX_STAGE, tile + 1)
            elif tile == REEF_BLEACHED and not bleach:
                self.reef[index] = 1
        if bleach and any(old > 0 for old in before):
            self._log_ticker("The reef bleached: the water was too acid for the corals. They will come back when it clears.")
            self._chronicle_event("The reef bleached white in acid water.")
        elif not bleach and any(old == REEF_BLEACHED for old in before):
            self._log_ticker("The bleached corals are coming back as the water clears.")

    def reef_text(self):
        planted = self.reef_planted()
        if not planted:
            return (f"No coral yet. Each Reduction investment gives one reef point ({self.reef_points_free()} free); "
                    "plant one on any tile.")
        bleached = sum(1 for tile in self.reef if tile == REEF_BLEACHED)
        text = (f"{planted} of {REEF_TILES} tiles planted, {self.reef_points_free()} point(s) free. "
                f"Fishing yield +{self.reef_fish_bonus() * 100:.0f}% and storm surge -{self.reef_surge_cut() * 100:.0f}%.")
        if bleached:
            text += f" {bleached} tile(s) bleached: they recover once acidity falls below {REEF_BLEACH_ACIDITY:.0f}."
        return text

    # ---- GD-13 Lucky Catch -----------------------------------------------------------------------------------------
    def catch_casts(self):
        return len(self.catch_species)

    def catch_due(self):
        """Shoals waiting for the net: one per CATCH_EVERY resolved seasons, minus the casts so far. They wait."""
        return max(0, (self.season - 1) // CATCH_EVERY - self.catch_casts())

    def catch_seasons_until(self):
        """Seasons until the next shoal arrives (0 when one is already waiting)."""
        if self.catch_due() > 0:
            return 0
        return (self.catch_casts() + 1) * CATCH_EVERY + 1 - self.season

    def catch_haul(self):
        return max(CATCH_MIN, round(CATCH_BASE * self.fish_yield_multiplier()))

    def cast_net(self, species_id):
        """Casts the net for a waiting shoal: adds the haul to the funds, remembers the species. Returns the haul, or
        None when no shoal is waiting."""
        if self.catch_due() < 1 or species_id not in FISH_SPECIES_IDS:
            return None
        haul = self.catch_haul()
        self.funds += haul
        self.max_funds_ever = max(self.max_funds_ever, self.funds)
        self.catch_species.append(species_id)
        return haul
