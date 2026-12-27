"""Bed Turns: the crops, what each does to the soil, and the planner that finds the richest plan. No DOM, no luck."""

CAP = 5
# id: (name, family, change to the soil)
CROPS = {
    "bean": ("Beans", "legume", 1), "pea": ("Peas", "legume", 1), "carrot": ("Carrot", "root", -1), "onion": ("Onion", "allium", -1),
    "cabbage": ("Cabbage", "brassica", -2), "potato": ("Potato", "nightshade", -2), "squash": ("Squash", "gourd", -2), "clover": ("Clover", "rest", 2),
}
COVER = "clover"          # rests the soil and is never ordered


def step(soil, crop):
    return min(CAP, soil + CROPS[crop][2])


def banned(level, bed, season, crop):
    return any(b == bed and s in (-1, season) and c == crop for b, s, c in level["bans"])


def sequences(level, bed, fixed):
    """Every legal run of crops for one bed: (crops, soil at the end). `fixed` is {(season, bed): crop} that must be kept."""
    out = []

    def walk(season, soil, family, done):
        if season == level["seasons"]:
            if soil >= level["target"][bed]:
                out.append((done, soil))
            return
        held = fixed.get((season, bed))
        for crop in (held,) if held else level["crops"]:
            if CROPS[crop][1] == family or banned(level, bed, season, crop) or soil + CROPS[crop][2] < 0:
                continue
            walk(season + 1, step(soil, crop), CROPS[crop][1], done + (crop,))

    last = level["last"][bed]
    walk(0, level["start"][bed], CROPS[last][1] if last else "", ())
    return out


def best(level, fixed=None):
    """(total soil left, [crops of bed 0, crops of bed 1, ...]) for the richest plan that fills the order, or None."""
    fixed = fixed or {}
    ordered = [c for c in level["crops"] if level["need"].get(c)]
    need = tuple(level["need"][c] for c in ordered)
    states = {tuple(0 for _ in need): (0, [])}
    for bed in range(level["beds"]):
        options = {}
        for crops, soil in sequences(level, bed, fixed):
            counts = tuple(min(n, crops.count(c)) for c, n in zip(ordered, need))
            if counts not in options or soil > options[counts][0]:
                options[counts] = (soil, crops)
        after = {}
        for have, (total, plan) in states.items():
            for counts, (soil, crops) in options.items():
                key = tuple(min(n, a + b) for a, b, n in zip(have, counts, need))
                if key not in after or total + soil > after[key][0]:
                    after[key] = (total + soil, plan + [crops])
        states = after
    return states.get(need)
