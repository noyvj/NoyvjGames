"""Last Line -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

Everything is read from what the game already remembers (the best endless wave, campaign stars, a few counts), never stored on its own, so a
loaded save and a played one cannot disagree. None is hidden, none rewards time or how often you come back, none needs luck (the endless goals
are reached by a plan on a fixed code, the campaign ones by the plans in tests/plans.json), and every one shows a number."""

import campaign

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_tower", "First Stone", "Build your first tower.", "built", 1),
    ("first_wave", "Held the Line", "Get through your first wave.", "waves", 1),
    ("first_upgrade", "Sharper Thorns", "Upgrade a tower.", "upgraded", 1),
    ("full_grown", "Full Grown", "Raise a tower to level 3.", "top_level", 3),
    ("all_three", "A Garden Kit", "Build all three kinds of tower in one run.", "three_types", 1),
    ("perfect_wave", "Nothing Through", "Get through a wave without losing a life.", "perfect", 1),
    ("ten_perfect", "Ten Clean Waves", "Get through 10 waves without losing a life.", "perfect", 10),
    ("boar_down", "Root Boar", "Defeat a Root Boar.", "boars", 1),
    ("chilled", "Long Chill", "Slow 50 enemies with Frost Lanterns.", "slowed", 50),
    ("pest_control", "Pest Control", "Defeat 500 enemies.", "kills", 500),
    ("wave_ten", "Ten Waves", "Reach wave 10 in an endless run.", "best_wave", 10),
    ("wave_twenty", "Twenty Waves", "Reach wave 20 in an endless run.", "best_wave", 20),
    ("own_code", "Word of Mouth", "Start an endless run from a garden code.", "codes", 1),
    ("first_garden", "First Garden", "Clear a campaign garden.", "cleared", 1),
    ("six_gardens", "Half the Estate", "Clear 6 campaign gardens.", "cleared", 6),
    ("all_gardens", "The Whole Estate", "Clear all 12 campaign gardens.", "cleared", len(campaign.LEVELS)),
    ("three_stars", "Untouched", "Earn three stars on a garden.", "top_stars", 3),
    ("every_star", "Every Star", "Earn every star in the campaign.", "stars", campaign.MAX_STARS),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)


def facts(meta):
    out = dict(meta.counts)
    out["best_wave"] = meta.best_wave
    out["cleared"] = len(meta.stars)
    out["stars"] = sum(meta.stars.values())
    out["top_stars"] = max(meta.stars.values(), default=0)
    return out


def earned(meta):
    """The ids earned right now, in manifest order."""
    now = facts(meta)
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if now.get(fact, 0) >= need]


def view(meta):
    now = facts(meta)
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(now.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(meta):
    n = len(earned(meta))
    return {"earned": n, "total": len(ACHIEVEMENTS), "text": "%d of %d achievements earned" % (n, len(ACHIEVEMENTS))}
