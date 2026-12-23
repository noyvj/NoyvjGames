"""The hard caps on what one wake may do. Nothing here costs money (the model is local or fake): the caps are counts.

- 40 moves per game: every pick the player submits counts, legal or not (a rejected pick still costs a call).
- 80 model calls per wake: every call to the player or to the diary writer, real or fake.
- 2 wakes per day: counted from the usage log (see usage.py).
"""

MAX_MOVES_PER_GAME = 40
MAX_CALLS_PER_WAKE = 80
MAX_WAKES_PER_DAY = 2


class Caps:
    """The three caps as one object so tests can lower them; the defaults are the real limits."""

    def __init__(self, max_moves=MAX_MOVES_PER_GAME, max_calls=MAX_CALLS_PER_WAKE, max_wakes_per_day=MAX_WAKES_PER_DAY):
        self.max_moves = int(max_moves)
        self.max_calls = int(max_calls)
        self.max_wakes_per_day = int(max_wakes_per_day)

    def as_dict(self):
        return {"max_moves": self.max_moves, "max_calls": self.max_calls, "max_wakes_per_day": self.max_wakes_per_day}


class CallBudget:
    """Counts model calls for one wake. ``spend()`` is the only way to make a call: it refuses once the budget is gone."""

    def __init__(self, max_calls=MAX_CALLS_PER_WAKE):
        self.max_calls = int(max_calls)
        self.used = 0

    @property
    def remaining(self):
        return max(0, self.max_calls - self.used)

    def spend(self, n=1):
        """True and counted if ``n`` calls fit in what is left, else False and nothing is counted."""
        if self.used + n > self.max_calls:
            return False
        self.used += n
        return True
