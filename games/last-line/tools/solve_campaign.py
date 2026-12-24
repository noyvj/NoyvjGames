"""Find a three-star plan for every campaign level and save them to tests/plans.json (the tests replay them). The search is the greedy bot with
a short look-ahead; a few settings are tried per level until one loses no lives.

    python3 games/last-line/tools/solve_campaign.py [level-id ...]
"""
import json
import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(GAME_DIR), str(GAME_DIR.parents[1] / "shared"), str(GAME_DIR / "tools")]

import bot             # noqa: E402
import campaign        # noqa: E402
import run as run_mod  # noqa: E402

PLANS = GAME_DIR / "tests" / "plans.json"


def solve(level_id):
    best = None
    for save_for, ahead in ((130, 2), (130, 1), (80, 2), (200, 2), (300, 3), (50, 2), (400, 2), (130, 3)):
        bot.SAVE_FOR = save_for
        run = run_mod.level_run(level_id)
        plan = bot.play(run, waves=len(run.plan), ahead=ahead)
        stars = campaign.stars_for(run.lives, run.max_lives) if run.over == "won" else 0
        if best is None or (stars, run.lives) > (best[0], best[1]):
            best = (stars, run.lives, plan, run)
        if stars == 3:
            break
    return best


if __name__ == "__main__":
    plans = json.loads(PLANS.read_text()) if PLANS.exists() else {}
    for level_id in sys.argv[1:] or campaign.ORDER:
        stars, lives, plan, run = solve(level_id)
        print("%-18s stars %d lives %d/%d waves %d gold left %d" % (level_id, stars, lives, run.max_lives, run.wave - 1, run.gold), flush=True)
        plans[level_id] = plan
    PLANS.write_text(json.dumps(plans, separators=(",", ":")) + "\n")
