"""GF-6 Herd "Ranch of the Week": its opt-in board, in the general system (boards.py). Importing this module registers it.

Weekly window only (UTC ISO weeks, Monday start), so everyone on a board played the same handicap. The score is funds
plus the herd at 20 a cow minus a methane penalty after 20 rounds, so it can be negative; bounds only stop absurd values. POST /scores,
GET /leaderboard/herd/ranch_week and the opt-out routes are the existing ones: no new route or table.
"""

from boards import register_board

register_board("herd", "ranch_week", label="Ranch of the Week: score", order="desc",
               low=-100_000, high=1_000_000, windows=("weekly",), integer=True, unit="points")
