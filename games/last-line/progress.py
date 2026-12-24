"""Last Line -- what is remembered across runs (the "meta" half of a save): the best endless wave, campaign stars and a few honest counts.
Every practice and every wave counts toward something the player can see."""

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
        return data

    def load(self, data, level_ids=()):
        data = data if isinstance(data, dict) else {}
        self.best_wave = whole(data.get("best_wave"), default=0)
        stars = data.get("stars") if isinstance(data.get("stars"), dict) else {}
        self.stars = {k: stars[k] for k in level_ids if whole(stars.get(k), 1, 3)}
        counts = data.get("counts") if isinstance(data.get("counts"), dict) else {}
        self.counts = {key: whole(counts.get(key), default=0) for key in COUNT_KEYS}
