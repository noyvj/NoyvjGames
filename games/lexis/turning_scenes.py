"""Lexis -- the Turning language's evidence, produced by the real world.

The order is the teaching: two things arrive with the same shape behind; more arrives on top (so that shape
adds); a different shape behind lowers it; the third thing; and last a shape behind that replaces the amount.
Five of the nine possible signs are shown, and the rest follow from where each shape sits.
"""

from dataclasses import dataclass

from tally import spell
from turning import Store, react

TURNING_SCRIPT = (("rr", 3), ("sr", 2), ("rr", 2), ("rs", 1), ("vr", 4), ("sv", 4))


@dataclass(frozen=True)
class TurningScene:
    id: str
    message: str
    before: Store
    after: Store

    def to_dict(self):
        return {"id": self.id, "message": self.message, "before": self.before.to_dict(), "after": self.after.to_dict()}


def turning_scenes():
    store = Store()
    scenes = []
    for index, (sign, amount) in enumerate(TURNING_SCRIPT, start=1):
        message = f"{sign} {spell(amount)}"
        reaction = react(message, store)
        assert reaction.understood, (message, reaction.reason)
        scenes.append(TurningScene(f"{sign}-{index}", message, store, reaction.store))
        store = reaction.store
    return tuple(scenes)
