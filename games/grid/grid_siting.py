"""GC-7 the siting map: an opt-in mode where every power plant stands on a tile of a small regional map. GridState mixin
(no page code): the seeded layout, the sites and lines, their effect on output and the city's pushback. The page side is
grid_siting_ui.py; the numbers are MAP_* in grid_rules.py."""

import seed as seed_lib

from grid_rules import (
    GENERATION_TYPES, MAP_BESIDE_CITY_COST, MAP_BESIDE_TYPES, MAP_CITY_SPOTS, MAP_DESERT_TILES, MAP_FAR_FACTOR,
    MAP_LINE_COST, MAP_NEAR_STEPS, MAP_QUALITY, MAP_RIDGE_TILES, MAP_SIZE, MAP_TILE_ROOM, PLANT_CAPACITY,
)
from grid_state_features import (
    after_retire_hook, build_blocker, capacity_adjuster, clean_bool, feature_field, note_money, round_end_hook,
)

TILES = MAP_SIZE * MAP_SIZE
_layouts = {}


def map_layout(seed_text):
    """(terrain per tile, city tile) for a run's seed: a river from top to bottom, ridges, deserts and the city."""
    if seed_text in _layouts:
        return _layouts[seed_text]
    rng = seed_lib.Rng(f"{seed_text}#map")
    city = rng.choice(list(MAP_CITY_SPOTS))
    tiles = ["plain"] * TILES
    column = rng.randint(0, MAP_SIZE - 1)
    for row in range(MAP_SIZE):
        tiles[row * MAP_SIZE + column] = "river"
        column = max(0, min(MAP_SIZE - 1, column + rng.choice([-1, 0, 1])))
    free = [i for i in range(TILES) if i != city and tiles[i] == "plain"]
    picked = rng.sample(free, MAP_RIDGE_TILES + MAP_DESERT_TILES)
    for i in picked[:MAP_RIDGE_TILES]:
        tiles[i] = "ridge"
    for i in picked[MAP_RIDGE_TILES:]:
        tiles[i] = "desert"
    tiles[city] = "city"
    _layouts[seed_text] = (tiles, city)
    return _layouts[seed_text]


def _is_tile(value):
    return type(value) is int and 0 <= value < TILES


def _clean_sites(raw):
    if not isinstance(raw, list):
        return []
    return [[p[0], p[1]] for p in raw[:TILES * MAP_TILE_ROOM]
            if isinstance(p, list) and len(p) == 2 and isinstance(p[0], str) and p[0] in GENERATION_TYPES and _is_tile(p[1])]


def _clean_lines(raw):
    return sorted({t for t in raw[:TILES] if _is_tile(t)}) if isinstance(raw, list) else []


feature_field("map_on", lambda: False, clean_bool)
feature_field("map_sites", list, _clean_sites)  # [plant type, tile], oldest first
feature_field("map_lines", list, _clean_lines)  # tiles with a paid line


class GridStateSiting:
    map_selected = -1  # the picked tile (not saved)

    def map_city(self):
        return map_layout(self.seed)[1]

    def map_terrain(self, tile):
        return map_layout(self.seed)[0][tile]

    def map_steps(self, tile):
        """Steps from the city, up, down, left and right."""
        city = self.map_city()
        return abs(tile // MAP_SIZE - city // MAP_SIZE) + abs(tile % MAP_SIZE - city % MAP_SIZE)

    def map_beside_city(self, tile):
        city = self.map_city()
        return tile != city and abs(tile // MAP_SIZE - city // MAP_SIZE) <= 1 and abs(tile % MAP_SIZE - city % MAP_SIZE) <= 1

    def map_far(self, tile):
        return self.map_steps(tile) > MAP_NEAR_STEPS

    def map_factor(self, plant_type, tile):
        """How much of its capacity a plant of this type delivers from this tile."""
        factor = MAP_QUALITY.get(plant_type, {}).get(self.map_terrain(tile), 1.0)
        if self.map_far(tile) and tile not in self.map_lines:
            factor *= MAP_FAR_FACTOR
        return factor

    def map_on_tile(self, tile):
        return [plant for plant, where in self.map_sites if where == tile]

    def map_sync(self):
        """Keep the sites in step with the plant counts: a lost unit takes the newest site of its type with it."""
        if not self.map_sites:
            return
        city = self.map_city()
        kept, seen, used = [], {}, {}
        for plant_type, tile in self.map_sites:
            if tile == city or seen.get(plant_type, 0) >= self.plant_counts[plant_type] or used.get(tile, 0) >= MAP_TILE_ROOM:
                continue
            seen[plant_type] = seen.get(plant_type, 0) + 1
            used[tile] = used.get(tile, 0) + 1
            kept.append([plant_type, tile])
        self.map_sites = kept

    def set_map(self, on):
        """Only before the first build or round, and not in a campaign level. Turning it off refunds paid lines."""
        if not self.unstarted() or self.campaign_level:
            return False
        if not on:
            self.funds += MAP_LINE_COST * len(self.map_lines)
            self.lifetime_build_spend -= MAP_LINE_COST * len(self.map_lines)
            self.map_lines = []
        self.map_on = bool(on)
        self.map_sites = []
        self.map_selected = -1
        return True

    def map_select(self, tile):
        if not self.map_on or not _is_tile(tile) or tile == self.map_city():
            return False
        self.map_selected = tile
        return True

    def map_place(self, plant_type):
        """Called by build_plant before the count goes up."""
        if not self.map_on or plant_type not in GENERATION_TYPES:
            return
        self.map_sync()
        self.map_sites = self.map_sites + [[plant_type, self.map_selected]]

    def buy_line(self, tile):
        if (not self.map_on or not _is_tile(tile) or tile == self.map_city() or not self.map_far(tile)
                or tile in self.map_lines or self.funds < MAP_LINE_COST):
            return False
        self.funds -= MAP_LINE_COST
        self.lifetime_build_spend += MAP_LINE_COST
        self.map_lines = sorted(self.map_lines + [tile])
        self.undo_record = None
        return True

    def map_delivery_change(self):
        """What the map adds to (or takes from) the fleet's output, in capacity units."""
        if not self.map_on:
            return 0.0
        self.map_sync()
        return sum(PLANT_CAPACITY[plant] * (self.map_factor(plant, tile) - 1.0) for plant, tile in self.map_sites)

    def map_pushback_cost(self):
        if not self.map_on:
            return 0
        return MAP_BESIDE_CITY_COST * sum(
            1 for plant, tile in self.map_sites if plant in MAP_BESIDE_TYPES and self.map_beside_city(tile))


@build_blocker
def _map_blocker(state, plant_type):
    if not state.map_on or plant_type not in GENERATION_TYPES:
        return ""
    tile = state.map_selected
    if tile < 0 or tile == state.map_city():
        return "Pick a tile on the siting map first."
    state.map_sync()
    if len(state.map_on_tile(tile)) >= MAP_TILE_ROOM:
        return "That tile is full. Pick another tile on the siting map."
    return ""


@capacity_adjuster
def _map_capacity(state, capacity):
    return capacity + state.map_delivery_change()


@after_retire_hook
def _map_retire(state, plant_type):
    if not state.map_on:
        return
    site = [plant_type, state.map_selected]  # retire from the picked tile when it holds one
    if site in state.map_sites:
        index = len(state.map_sites) - 1 - state.map_sites[::-1].index(site)
        state.map_sites = state.map_sites[:index] + state.map_sites[index + 1:]
    state.map_sync()


@round_end_hook
def _map_pushback(state, info):
    if not state.map_on:
        return
    state.map_sync()
    cost = min(state.funds, state.map_pushback_cost())
    if cost > 0:
        state.funds -= cost
        note_money(state, "map_pushback", cost, -1)
