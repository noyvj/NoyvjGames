"""GD-10 Harbor Trials: the ten hand-made starts (data only; `tide_trials.py` runs them).

Each trial is a fixed start on one coastline and sea scenario with a number of seasons to play, some funds, an optional
starting acidity and rules. The score is read when the last season resolves: population + 15 per protected heritage site +
the fishing yield (up to 40) + half of the damage avoided (`SettlementState.trial_score`). Stars: one for finishing (always), two for reaching `par`, three
for reaching `gold`. Both numbers were found by searching real plays on the real engine and each is proved reachable by a
replayed route in `tests/test_harbor_trials.py` (routes in `tests/trial_routes.json`); nothing is random.

Every fifth trial is a mode or a mechanic, as the shared level select expects (5: Storm Season, 10: the Acid Tide)."""

TRIAL_STAR_LABELS = ("finish the trial", "reach par", "reach gold")

# id, title, kind, blurb, then the start. `cap` = investments allowed per season (None = no cap); `storms` turns storm
# seasons on, `hard_lag` the longer fish lag, `boss` the optional Acid Tide.
TRIALS = (
    {"id": "first_tide", "title": "First Tide", "kind": "level", "seasons": 12, "funds": 300, "acidity": 0.0,
     "coast": "open", "scenario": "moderate", "cap": None, "storms": False, "hard_lag": False, "boss": False,
     "blurb": "The standard open coast for twelve seasons. Learn what a season of buying feels like.",
     "par": 119, "gold": 130},
    {"id": "sour_water", "title": "Sour Water", "kind": "level", "seasons": 12, "funds": 250, "acidity": 20.0,
     "coast": "open", "scenario": "moderate", "cap": None, "storms": False, "hard_lag": False, "boss": False,
     "blurb": "The water already runs sour and there are fewer funds. Clean it before the fish notice.",
     "par": 102, "gold": 114},
    {"id": "low_delta", "title": "Low Delta", "kind": "level", "seasons": 12, "funds": 300, "acidity": 0.0,
     "coast": "delta", "scenario": "conservative", "cap": None, "storms": False, "hard_lag": False, "boss": False,
     "blurb": "A flat delta town where the first rows go under early. Walls come first.",
     "par": 116, "gold": 126},
    {"id": "three_hands", "title": "Three Hands", "kind": "level", "seasons": 15, "funds": 200, "acidity": 0.0,
     "coast": "headland", "scenario": "moderate", "cap": 3, "storms": False, "hard_lag": False, "boss": False,
     "blurb": "Two heritage sites, few funds and only three investments a season, so each one has to count.",
     "par": 133, "gold": 141},
    {"id": "storm_season", "title": "Storm Season", "kind": "mode", "seasons": 15, "funds": 300, "acidity": 0.0,
     "coast": "port", "scenario": "moderate", "cap": None, "storms": True, "hard_lag": False, "boss": False,
     "blurb": "Mode: storms on a dredged port. Every storm is forecast a season ahead; walls take the bite out of it.",
     "par": 94, "gold": 104},
    {"id": "atoll_squeeze", "title": "Atoll Squeeze", "kind": "level", "seasons": 14, "funds": 250, "acidity": 8.0,
     "coast": "atoll", "scenario": "moderate", "cap": None, "storms": False, "hard_lag": False, "boss": False,
     "blurb": "A narrow ring of land and a little acidity to start. Dry for a long while, then all at once.",
     "par": 108, "gold": 118},
    {"id": "thin_fishery", "title": "Thin Fishery", "kind": "level", "seasons": 15, "funds": 300, "acidity": 10.0,
     "coast": "headland", "scenario": "severe", "cap": 3, "storms": False, "hard_lag": False, "boss": False,
     "blurb": "Steep ground, a thin fishery and three investments a season. Tourism has to carry the town.",
     "par": 121, "gold": 136},
    {"id": "long_memory", "title": "Long Memory", "kind": "level", "seasons": 15, "funds": 300, "acidity": 12.0,
     "coast": "open", "scenario": "conservative", "cap": None, "storms": False, "hard_lag": True, "boss": False,
     "blurb": "Hard lag: the fish remember the water for six seasons. Choices today show up very late.",
     "par": 111, "gold": 123},
    {"id": "narrow_hands", "title": "Narrow Hands", "kind": "level", "seasons": 15, "funds": 250, "acidity": 15.0,
     "coast": "delta", "scenario": "conservative", "cap": 4, "storms": False, "hard_lag": False, "boss": False,
     "blurb": "A low delta, sour water and four investments a season. The hardest start so far.",
     "par": 78, "gold": 87},
    {"id": "acid_tide", "title": "The Acid Tide", "kind": "mechanic", "seasons": 16, "funds": 350, "acidity": 0.0,
     "coast": "open", "scenario": "moderate", "cap": None, "storms": False, "hard_lag": False, "boss": True,
     "blurb": "Mechanic: a mega acid surge lands in season 15 unless you braced for it with funds and cleaner water.",
     "par": 95, "gold": 106},
)
TRIAL_IDS = tuple(t["id"] for t in TRIALS)
