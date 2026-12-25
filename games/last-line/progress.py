"""Last Line -- what is remembered across runs (the "meta" half of a save): the best endless wave, campaign stars and a few honest counts.
Every practice and every wave counts toward something the player can see."""

import content

ORDER_SLOTS = ("1", "2", "3")
ORDER_STEPS = 40


def clean_orders(value):
    """Saved build orders, keeping only steps that still make sense."""
    value = value if isinstance(value, dict) else {}
    out = {}
    for slot in ORDER_SLOTS:
        steps = value.get(slot) if isinstance(value.get(slot), list) else []
        good = [[s[0], s[1], s[2]] for s in steps[:ORDER_STEPS]
                if isinstance(s, list) and len(s) == 3 and isinstance(s[0], str) and s[0] in content.TOWERS
                and whole(s[1], 1, len(content.TOWERS[s[0]]["levels"])) and whole(s[2], 0, 200) is not None]
        if good:
            out[slot] = good
    return out


COUNT_KEYS = ("built", "upgraded", "waves", "kills", "perfect", "boars", "slowed", "runs", "codes", "three_types", "top_level")
MAX_COUNT = 10 ** 9


def whole(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


class Meta:
    def __init__(self):
        self.best_wave = 0                # highest endless wave survived
        self.stars = {}                   # campaign level id -> 1..3
        self.counts = {key: 0 for key in COUNT_KEYS}
        self.orders = {}                  # slot "1".."3" -> build order (orders.py)

    def bump(self, key, by=1):
        self.counts[key] = min(MAX_COUNT, self.counts[key] + by)

    def raise_to(self, key, value):
        self.counts[key] = max(self.counts[key], value)

    def to_dict(self):
        data = {}
        if self.best_wave:
            data["best_wave"] = self.best_wave
        if self.stars:
            data["stars"] = dict(sorted(self.stars.items()))
        counts = {k: v for k, v in self.counts.items() if v}
        if counts:
            data["counts"] = counts
        if self.orders:
            data["orders"] = {k: [list(s) for s in v] for k, v in sorted(self.orders.items())}
        return data

    def load(self, data, level_ids=()):
        data = data if isinstance(data, dict) else {}
        self.best_wave = whole(data.get("best_wave"), default=0)
        stars = data.get("stars") if isinstance(data.get("stars"), dict) else {}
        self.stars = {k: stars[k] for k in level_ids if whole(stars.get(k), 1, 3)}
        counts = data.get("counts") if isinstance(data.get("counts"), dict) else {}
        self.counts = {key: whole(counts.get(key), default=0) for key in COUNT_KEYS}
        self.orders = clean_orders(data.get("orders"))
