"""Lexis -- the Tally language's evidence, produced by the real world.

The order is the teaching: single signs first (each is plainly a number), then pairs that only make sense
when a place is worth five and the smallest place is written first.
"""

from dataclasses import dataclass

from tally import react


@dataclass(frozen=True)
class TallyScene:
    id: str
    token: str
    before: int
    after: int

    def to_dict(self):
        return {"id": self.id, "token": self.token, "before": self.before, "after": self.after}


TALLY_SCRIPT = ("d", "a", "bd", "ed", "cb", "ac")

# The order each sign is first seen in; the page and the museum name signs by position in this, never by code letter.
DIGIT_ORDER = tuple(dict.fromkeys("".join(TALLY_SCRIPT)))


def tally_scenes():
    wall = 0
    scenes = []
    for token in TALLY_SCRIPT:
        reaction = react(token, wall)
        assert reaction.understood, (token, reaction.reason)
        scenes.append(TallyScene(token, token, wall, reaction.wall))
        wall = reaction.wall
    return tuple(scenes)
