"""Overclock -- read-only questions the page asks while you point at something: what would happen if ... Nothing here changes the game;
every answer is worked out on a copy of the fight with the same rules the game plays by."""

import json

from engine import Fight
from words import turn_lines


def preview_fight(game):
    """The fight in progress, or the one a refit is about to start. None on the sector chart."""
    run = game.run
    if not run or run.phase not in ("refit", "fight"):
        return None
    if run.fight is not None:
        return run.fight
    from content import CONTENT
    ship = CONTENT.ships[run.ship]
    return Fight(run.ring, run.current["enemy"], run.difficulty, ship["swaps"], run.hull, run.current["hp"])


def intent(game, k, overclock):
    """What the enemy's k-th coming action (0 is the next one) does if you fire this ring as it stands, without swapping again.
    Overclock applies to this turn only."""
    fight = preview_fight(game)
    if fight is None or isinstance(k, bool) or not isinstance(k, int) or not 0 <= k <= 4:
        return None
    trial = fight.clone()
    log = []
    for turn in range(k + 1):
        before_hull, before_shield = trial.hull, trial.shield
        log = []
        trial.fire(overclock and turn == 0 and not trial.ring[0][2], log)
        if trial.outcome == "won" and turn < k:
            return {"title": "Never happens", "lines": ["Your ring wins the fight before this."]}
        if trial.outcome == "lost" and turn < k:
            return {"title": "Never reached", "lines": ["Your hull would give out before this."]}
    title = "This turn" if k == 0 else "In %d turns" % (k + 1)
    lines = turn_lines(log)
    enemy_part = [t for t in lines if t.startswith(("You take", "Flare", "Enemy repairs", "Enemy shield", "Enemy is", "The decoy",
                                                    "Meltdown")) or t.endswith("is jammed.")]
    if trial.outcome == "won":
        enemy_part = ["Your ring wins the fight first: no hit lands."]
    if not enemy_part:
        enemy_part = ["Nothing happens to you."]
    out = enemy_part + ["Hull %d to %d." % (before_hull, trial.hull), "Shield going in %d, heat after %d." % (before_shield, trial.heat),
                        "Enemy hull after: %d." % trial.enemy_hp]
    if trial.outcome == "lost":
        out.append("Your hull gives out here.")
    return {"title": title, "lines": out, "note": "If you keep this ring and make no more swaps."}


def answer(game, request_json):
    try:
        request = json.loads(request_json)
        about = request.get("about")
    except (TypeError, ValueError, AttributeError):
        return json.dumps(None)
    if about == "intent":
        return json.dumps(intent(game, request.get("k"), request.get("overclock") is True))
    return json.dumps(None)
