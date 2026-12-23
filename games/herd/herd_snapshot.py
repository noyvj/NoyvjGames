"""Farm snapshots (F-5): a mid-run farm as a challenge code with the sender's best score attached as the score to beat.
The code is the same get_state() the save widget already shares (so a save-widget code of a snapshot farm carries the
score to beat too: it rides in the `challenge_beat` key), plus a plain text form for people without an account. Loading
one asks first, because it replaces the farm you are playing; save yours first (or keep a slot) if you want it back.
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import export_progress

import herd_runstate as runstate
from herd_util import _is_finite_number
from herd_ledger import read_ledger

SNAPSHOT_PREFIX = "HERDSNAP1:"
BAD_CODE = "That does not look like a Herd snapshot code. It should start with " + SNAPSHOT_PREFIX + " and be copied whole."


def best_score():
    """The sender's best result: the better of the farm they are playing and any farm filed in their ledger."""
    scores = [runstate.farm.score()]
    if not runstate.sandbox_active:
        scores += [e["score"] for e in read_ledger() if not e["custom"]]
    return round(max(0.0, max(scores)), 1)  # a score to beat is never negative (saves hold no negative numbers)


def make_snapshot(state):
    """The shareable code for a get_state() dict. The score to beat is the sender's best result."""
    beat = best_score()
    payload = {"v": 1, "state": dict(state, challenge_beat=[beat, runstate.farm.round_number - 1]),
               "beat": beat, "round": runstate.farm.round_number - 1}
    return export_progress.encode_progress_code(payload, SNAPSHOT_PREFIX)


def read_snapshot(code):
    """(True, payload) for a sound code, else (False, plain reason). Nothing is loaded here."""
    ok, payload = export_progress.decode_progress_code(code, SNAPSHOT_PREFIX, BAD_CODE)
    if not ok:
        return False, payload
    if payload.get("v") != 1 or not isinstance(payload.get("state"), dict):
        return False, "This snapshot comes from a different version of Herd, so it was not used."
    if not _is_finite_number(payload.get("beat")):
        return False, BAD_CODE
    return True, payload


def clean_challenge_beat(raw):
    """[score to beat, rounds the sender had played] from a save, or None."""
    if isinstance(raw, (list, tuple)) and len(raw) == 2 and all(_is_finite_number(v) for v in raw) and raw[1] >= 0:
        return [round(max(0.0, float(raw[0])), 1), int(raw[1])]
    return None


def challenge_line(farm):
    """One plain sentence on how this farm stands against its score to beat, or ''."""
    if farm.challenge_beat is None:
        return ""
    target, rounds = farm.challenge_beat
    gap = farm.score() - target
    state = f"{abs(gap):.0f} ahead" if gap > 0 else (f"{abs(gap):.0f} behind" if gap < 0 else "level")
    return f"Score to beat: {target:g} (set after {rounds} rounds). Your score now: {farm.score():.0f}, {state}."
