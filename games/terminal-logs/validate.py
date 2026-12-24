"""Proofs about the ship, used by the tests (the page never runs these): every file can be reached, every code is found before its door, no run can get
stuck, every ending can be reached by commands the player can have learned about, and each par path has no spare step."""

import allfiles
import endings
import plan
import scripts
import shell
from fs import DOORS

FILES = allfiles.FILES


def check_references():
    """Every term names a real thing."""
    bad = []
    for name, spec in scripts.SCRIPTS.items():
        for term in scripts.needs(name):
            if not _real(term):
                bad.append((name, term))
    for end, spec in endings.ENDINGS.items():
        for term in spec["needs"] + (("read", spec["know"]),):
            if not _real(term):
                bad.append((end, term))
    for door, (_, key) in DOORS.items():
        if key not in FILES:
            bad.append((door, key))
    for path, record in FILES.items():
        name, _, choice = record["made"].partition(":")
        if record["made"] and (name not in scripts.SCRIPTS or (choice and choice not in scripts.SCRIPTS[name]["choices"])):
            bad.append((path, record["made"]))
    return bad


def _real(term):
    if term[0] == "read":
        return term[1] in FILES
    if term[0] == "door":
        return term[1] in DOORS
    if term[0] == "ran":
        return term[1] in scripts.SCRIPTS
    return term[1] in scripts.SCRIPTS and term[2] in (scripts.SCRIPTS[term[1]]["choices"] or {})


def unreachable_files():
    out = []
    for path in FILES:
        steps = plan.plan(shell.World(), [("read", path)])
        if path not in shell.replay(steps)[0].read:
            out.append(path)
    return out


def ending_path(end):
    return plan.ending_plan(shell.World(), end)


def reaches(history, end):
    return shell.replay(history)[0].ending == end


def spare_steps(end):
    """Steps of the par path that could be left out and still reach the ending (should be none)."""
    path = ending_path(end)
    return [path[i] for i in range(len(path)) if reaches(path[:i] + path[i + 1:], end)]


def all_done(world):
    """Nothing left to open: every existing file read and every script run."""
    return all(p in world.read for p in FILES if world.exists(p)) and len(world.runs) == len(scripts.SCRIPTS)


def walk(rng, steps=400):
    """A random run of moves. Returns (history, world, stuck): stuck if no move exists while the run has not ended and there is still more to do."""
    world, history = shell.World(), []
    for _ in range(steps):
        moves = world.moves()
        if not moves:
            return history, world, not world.ending and not all_done(world)
        command = rng.choice(moves)
        ok, changed, _ = world.execute(command)
        assert ok and changed, command
        history.append(command)
        if world.ending:
            break
    return history, world, False
