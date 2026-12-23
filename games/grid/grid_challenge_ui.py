"""The challenge panel (GC-27): pick one of four opt-in challenges before the first build, read its goal and progress in
words, and see each challenge's badge and saved best. Winning one banks it into the career (record and badge).
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document

import grid_runstate as runstate
from grid_rules import CHALLENGE_FRUGAL_LIMIT, CHALLENGE_ORDER, CHALLENGE_ROUNDS, CHALLENGES
from grid_career_data import save_career_to_storage


def challenge_records():
    return runstate.career.get("challenges", {})


def bank_challenge():
    """A won challenge writes its badge and best into the career, once per run. Returns True when it banked."""
    state = runstate.state
    if runstate.sandbox_active or state.challenge_result != "won" or state.challenge_banked:
        return False
    cid = state.challenge
    info = CHALLENGES[cid]
    records = runstate.career.setdefault("challenges", {})
    record = records.get(cid, {"wins": 0, "best": None})
    if info["best"] == "rounds":
        value = state.challenge_rounds
        better = record["best"] is None or value < record["best"]
    else:
        value = round(state.score(), 1)
        better = record["best"] is None or value > record["best"]
    record["wins"] += 1
    if better:
        record["best"] = value
    records[cid] = record
    state.challenge_banked = True
    save_career_to_storage()
    return True


def best_text(cid):
    record = challenge_records().get(cid)
    if not record:
        return "Not earned yet"
    unit = f"{record['best']} round(s)" if CHALLENGES[cid]["best"] == "rounds" else f"clean score {record['best']:.0f}"
    return f"Badge earned: {CHALLENGES[cid]['badge']}. Best: {unit}. Won {record['wins']} time(s)."


def challenge_status_text():
    state = runstate.state
    if not state.challenge:
        return "No challenge chosen. Pick one before your first build to play for its badge; the run is otherwise normal."
    info = CHALLENGES[state.challenge]
    text = f"{info['name']}: {info['goal']}"
    if state.challenge_result:
        return f"{text} {state.challenge_message}"
    played = state.round_number - 1
    if state.challenge == "net_zero_sprint":
        progress = f"Renewable share now {state.challenge_renewable_share() * 100:.0f}%."
    elif state.challenge == "frugal":
        progress = f"Biggest round of spending so far: {state.challenge_max_spend:.0f} of {CHALLENGE_FRUGAL_LIMIT}."
    elif state.challenge == "nuclear_renaissance":
        progress = "No wind or solar built so far."
    else:
        progress = f"Coal plants standing: {state.plant_counts['coal']}."
    return f"{text} Round {min(played, CHALLENGE_ROUNDS)} of {CHALLENGE_ROUNDS} played. {progress}"


def render_challenges():
    state = runstate.state
    button = document.getElementById("challenge-cycle-button")
    chosen = CHALLENGES[state.challenge]["name"] if state.challenge else "None"
    button.innerText = f"Challenge: {chosen}"
    locked = not state.unstarted() and not runstate.sandbox_active
    button.disabled = locked
    button.title = (
        "Locked once you build anything or advance a round."
        if locked else "Click to cycle through the challenges (only before your first build or round)."
    )
    document.getElementById("challenge-text").innerText = challenge_status_text()
    summary = document.getElementById("challenge-summary")
    suffix = " (won)" if state.challenge_result == "won" else ""
    summary.innerText = f"Challenges{': ' + chosen + suffix if state.challenge else ''}"
    lines = [f"{CHALLENGES[cid]['name']}: {best_text(cid)}" for cid in CHALLENGE_ORDER]
    document.getElementById("challenge-bests").innerText = "\n".join(lines)
