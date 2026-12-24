"""Housing Board -- the homes of Linden Reach that come free from time to time. All invented.

`beds` bedrooms, `step` step-free, `near` the places it is close to (the street decides), `rent` band (1 low, 2 middle, 3 higher)."""

STREETS = {"Rowan Row": ("school",), "Orchard Close": ("school", "market"), "Station Walk": ("station",),
           "Foundry Court": ("station", "clinic"), "Clinic Lane": ("clinic",), "Market Yard": ("market",), "Brook Side": ("school", "clinic")}

# (id, name, street, beds, step, rent)
_ROWS = (
    ("ground_rowan", "Ground-floor flat", "Rowan Row", 1, True, 1),
    ("upstairs_rowan", "Upstairs flat", "Rowan Row", 1, False, 1),
    ("house_orchard", "Three-bed house", "Orchard Close", 3, False, 2),
    ("maisonette_orchard", "Two-bed maisonette", "Orchard Close", 2, False, 2),
    ("studio_station", "Studio by the station", "Station Walk", 1, False, 1),
    ("low_station", "Ground-floor two-bed", "Station Walk", 2, True, 2),
    ("terrace_station", "Terraced house", "Station Walk", 3, False, 3),
    ("court_flat", "Courtyard flat", "Foundry Court", 1, True, 2),
    ("top_foundry", "Top-floor two-bed", "Foundry Court", 2, False, 1),
    ("family_foundry", "Level family house", "Foundry Court", 3, True, 3),
    ("bungalow", "Bungalow", "Clinic Lane", 2, True, 2),
    ("flat_clinic", "One-bed flat", "Clinic Lane", 1, False, 2),
    ("flat_market", "Two-bed flat", "Market Yard", 2, False, 1),
    ("shop_studio", "Studio beside the shop", "Market Yard", 1, True, 1),
    ("tall_market", "Tall house", "Market Yard", 3, False, 2),
    ("brook_ground", "Ground-floor two-bed", "Brook Side", 2, True, 1),
    ("brook_attic", "Attic room", "Brook Side", 1, False, 1),
    ("brook_flat", "Three-bed flat", "Brook Side", 3, False, 1),
)

HOMES = {r[0]: {"id": r[0], "name": "%s, %s" % (r[1], r[2]), "kind": r[1], "street": r[2], "beds": r[3], "step": r[4], "rent": r[5],
                "near": STREETS[r[2]]} for r in _ROWS}
IDS = tuple(r[0] for r in _ROWS)
RENT_WORDS = {1: "low rent", 2: "middle rent", 3: "higher rent"}
