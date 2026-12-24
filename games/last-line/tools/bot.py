"""A greedy player that reads the forecast (it is deterministic, so looking ahead is just playing). It proves how deep endless runs go and
finds reference plans for the campaign, so nothing needs luck. Each purchase is the one that lets the next waves get least far per gold.

    python3 games/last-line/tools/bot.py [code] [waves]
"""
import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(GAME_DIR), str(GAME_DIR.parents[1] / "shared")]

import content          # noqa: E402
import game             # noqa: E402
import view as view_mod  # noqa: E402
import hedge            # noqa: E402


SAVE_FOR = 130          # it will wait for a purchase up to this price (every upgrade, however dear, is considered)


def candidates(run):
    routes = hedge.routes(run.maze, hedge.state(run.maze, run.wave))
    out = []
    for kind, info in content.TOWERS.items():
        cost = info["levels"][0]["cost"]
        if cost <= max(run.gold, SAVE_FOR):
            free = [(view_mod.cover(run.maze, p, routes, info["levels"][0]["range"]), p) for p in run.maze.pads if p not in run.towers]
            out.extend((cost, ("build", p, kind)) for cover, p in sorted(free, reverse=True)[:4] if cover)
    for pad in run.towers:
        cost = run.upgrade_cost(pad)
        if cost is not None:
            out.append((cost, ("upgrade", pad, None)))
    return out


def score(run, towers, ahead):
    """Lower is better: lives lost matter most, then how far enemies got."""
    total = 0
    for k in range(ahead):
        log = run.resolve(wave=run.wave + k if run.plan is None or run.wave + k <= len(run.plan) else run.wave, towers=towers, record=False, lives=10 ** 6)
        total += (log["totals"]["lost"] * 2000 + log["totals"]["depth"]) // (k + 1)
    return total


def strength(run, towers, routes):
    """A tie-break when the next waves are already beaten: damage a second times route covered, so spare gold still improves the line."""
    total = 0
    for pad, (kind, level) in towers.items():
        row = content.TOWERS[kind]["levels"][level - 1]
        dps = row["damage"] * 10 / row["cooldown"] * (2 if row.get("splash") else 1) + row.get("slow", 0) / 2
        total += dps * view_mod.cover(run.maze, pad, routes, row["range"])
    return total


def shop(run, ahead=2):
    """Spend the purse. Returns the list of actions taken."""
    taken = []
    while True:
        options = candidates(run)
        if not any(cost <= run.gold for cost, _ in options):
            return taken
        base = score(run, run.towers, ahead)
        routes = hedge.routes(run.maze, hedge.state(run.maze, run.wave))
        best, best_value = None, -1.0
        for cost, action in options:
            towers = {p: list(t) for p, t in run.towers.items()}
            if action[0] == "build":
                towers[action[1]] = [action[2], 1]
            else:
                towers[action[1]][1] += 1
            value = (base - score(run, towers, ahead)) / cost + strength(run, towers, routes) / cost / 10 ** 6
            if value > best_value:
                best, best_value, best_cost = action, value, cost
        if best is None or best_cost > run.gold:          # nothing worth it yet: keep the gold
            return taken
        ok, message = run.build(best[1], best[2]) if best[0] == "build" else run.upgrade(best[1])
        assert ok, message
        taken.append(list(best))


def play(run, waves=60, ahead=2, say=None):
    """Play until the run ends or `waves` waves are survived. Returns the plan (actions per wave)."""
    plan = []
    while not run.over and run.wave <= waves:
        acts = shop(run, ahead)
        plan.append(acts)
        log = run.send()
        if say:
            s = log["summary"]
            say("wave %d: kills %d leaked %d lives %d gold %d towers %d" % (s["wave"], s["kills"], s["leaked"], s["lives"], run.gold, len(run.towers)))
    return plan


if __name__ == "__main__":
    g = game.Game()
    if len(sys.argv) > 1:
        g.new_endless(sys.argv[1])
    play(g.run, int(sys.argv[2]) if len(sys.argv) > 2 else 60, say=print)
    print("over:", g.run.over, "wave", g.run.wave)
