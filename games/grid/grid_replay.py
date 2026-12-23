"""Replay log (C-29): the engine side of the instant-replay share code. Every successful build, retire and maintenance is noted
as a short token (round, kind, plant); the code and its read-only viewer are in grid_replay_ui.py.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

A run is replayed from its seed, its scenario and these tokens, so it covers builds, retires and maintenance (scheduled
maintenance included). Policies, demand response, arbitrage, grants and career perks are not in the log; a run that used
them can replay differently, and the viewer says so by comparing the replayed grade with the one the code claims.
The log is saved only when not empty (`replay_log`) and holds at most REPLAY_LOG_MAX tokens.
"""

import re

from grid_rules import PLANT_TYPES
from grid_state_features import feature_field

REPLAY_LOG_MAX = 300
_TOKEN = re.compile(r"^\d{1,3}[BRM][0-6]$")


def _clean_log(raw):
    if not isinstance(raw, list):
        return []
    return [t for t in raw if isinstance(t, str) and _TOKEN.match(t) and int(t[:-2]) >= 1][:REPLAY_LOG_MAX]


feature_field("replay_log", list, _clean_log)


class GridStateReplay:
    """Replay-log methods for GridState (mixed in by grid_state.py)."""

    def replay_note(self, kind, plant_type):
        """Note one successful action ("B" build, "R" retire, "M" maintain) at the current round."""
        if len(self.replay_log) < REPLAY_LOG_MAX:
            self.replay_log.append(f"{self.round_number}{kind}{PLANT_TYPES.index(plant_type)}")

    def replay_forget_build(self, plant_type):
        """A free undo takes the build back out of the log (it is always the last thing noted)."""
        token = f"{self.round_number}B{PLANT_TYPES.index(plant_type)}"
        if self.replay_log and self.replay_log[-1] == token:
            self.replay_log.pop()
