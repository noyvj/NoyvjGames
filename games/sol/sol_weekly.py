"""Z-6: SOL's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

SOL's modifiers are two snapshot goals read from Earth's own numbers: a lean, clean Earth (few Auto-Miners, some Recyclers,
healthy ecology, half terraformed) and a green economy (five Auto-Miners running with ecology at 90% and terraforming at 30%).
Each is "all of these hold at the same moment", checked about once a second while the player has taken the challenge on; the
card lists every condition with its current number. SOL has no rule to bend, so taking the challenge on changes nothing in
the game. A Scarcity Run (its daily) is a different world and is never judged. Nothing here changes a number, a save or a rule."""

import weekly as weekly_lib

import sol_runstate as runstate
from sol_rules import planet_state

LEAN_TERRAFORM, LEAN_MAX_MINERS, LEAN_MIN_RECYCLERS, LEAN_ECOLOGY = 50.0, 6, 3, 80.0
GREEN_MINERS, GREEN_ECOLOGY, GREEN_TERRAFORM = 5, 90.0, 30.0
WEEKLY_MODIFIERS = ("sol_lean_earth", "sol_green_economy")


def _line(pairs):
    """'terraformed 32% (need 50%), ...' with a tick or a circle in front of each condition."""
    return "; ".join(f"{'✓' if ok else '○'} {text}" for ok, text in pairs)


def _earth_conditions(ctx=None):
    earth = planet_state["Earth"]
    return earth, runstate._scarcity is not None


def check_lean_earth(ctx=None):
    earth, scarcity = _earth_conditions()
    if scarcity:
        return False, "A Scarcity Run is a different world and is not judged. Leave it to check Earth.", ""
    pairs = [
        (earth["terraform_progress"] >= LEAN_TERRAFORM, f"Earth terraformed {earth['terraform_progress']:.0f}% (need {LEAN_TERRAFORM:.0f}%)"),
        (earth["generator_count"] <= LEAN_MAX_MINERS, f"{earth['generator_count']} Auto-Miners (at most {LEAN_MAX_MINERS})"),
        (earth["recycler_count"] >= LEAN_MIN_RECYCLERS, f"{earth['recycler_count']} Recyclers (at least {LEAN_MIN_RECYCLERS})"),
        (earth["ecology_health"] >= LEAN_ECOLOGY, f"ecology {earth['ecology_health']:.0f}% (at least {LEAN_ECOLOGY:.0f}%)"),
    ]
    return all(ok for ok, _ in pairs), _line(pairs) + ".", ""


def check_green_economy(ctx=None):
    earth, scarcity = _earth_conditions()
    if scarcity:
        return False, "A Scarcity Run is a different world and is not judged. Leave it to check Earth.", ""
    pairs = [
        (earth["generator_count"] >= GREEN_MINERS, f"{earth['generator_count']} Auto-Miners (at least {GREEN_MINERS})"),
        (earth["ecology_health"] >= GREEN_ECOLOGY, f"ecology {earth['ecology_health']:.0f}% (at least {GREEN_ECOLOGY:.0f}%)"),
        (earth["terraform_progress"] >= GREEN_TERRAFORM, f"Earth terraformed {earth['terraform_progress']:.0f}% (need {GREEN_TERRAFORM:.0f}%)"),
    ]
    return all(ok for ok, _ in pairs), _line(pairs) + ".", ""


weekly_adapter = weekly_lib.Adapter(
    "sol", {"sol_lean_earth": check_lean_earth, "sol_green_economy": check_green_economy},
)
_listening = []


def sync_weekly():
    """Called from tick() about once a second: shows the card and checks the challenge."""
    if runstate.watch_active:  # QI-56: the watched copy completes no challenge
        return
    if not _listening:
        _listening.append(weekly_lib.listen(weekly_adapter.sync))
    weekly_adapter.sync()
