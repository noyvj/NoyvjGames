"""The instant-replay share code and its read-only viewer (C-29).
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

A code is the site's shared run code (FY-7, shared/run_code.py): RUN-GRID-...-CCC, mode "replay", with the run's seed, the
score it ENDED with (a claim, shown beside what the replay really gets), stats = [scenario number in SCENARIO_ORDER, grade
number in ABCDF] and a data payload of one byte for the rounds played, then each round's actions (one byte each, kind x 7 +
plant number) with 255 between rounds. The older GRIDRP1:... codes are still read. The viewer plays the actions on its OWN
fresh grid with that seed, one round at a time, using the same round-by-round lines as "Look back at past rounds"; it never
touches the game you are playing. A code is data to read, never to run.
"""

import re

import run_code
import seed as seed_lib
from js import document

import grid_runstate as runstate
from grid_advance import scrub_lines
from grid_careerpanel import _copy_to_clipboard
from grid_replay import REPLAY_LOG_MAX
from grid_rules import PLANT_TYPES, SCENARIO_ORDER
from grid_state import GridState

REPLAY_MAX_CODE = run_code.MAX_DATA_INPUT_LEN
REPLAY_MODE = "replay"
_KINDS = "BRM"
_GRADES = "ABCDF"
_ROUND_BREAK = 255
REPLAY_MAX_ROUNDS = 100
_SEED = "[" + seed_lib.ALPHABET + "]{5}"  # a run seed is GRID- and 5 letters or digits (K7F2Q)
_CODE = re.compile(r"^GRIDRP1:(" + _SEED + r"):(\d):(\d{1,3}):([ABCDF])(\d{1,3}):([BRM0-9/]*):([A-Z]{2})$")
_ACTION = re.compile(r"([BRM])([0-6])")


def _check(body):
    total = sum((i + 1) * ord(ch) for i, ch in enumerate(body))
    return chr(65 + total % 26) + chr(65 + (total // 26) % 26)


def make_code(state=None):
    """The code for the run being played, or (None, why not)."""
    state = state or runstate.state
    if runstate.sandbox_active:
        return None, "The practice sandbox has no replay code: it never counts."
    if getattr(state, "help_eased", False):
        return None, "Runs where demand was eased have no replay code."
    if getattr(state, "robots", None):
        return None, "Runs with line-crew robots have no replay code."
    if getattr(state, "gift", None):
        return None, "Runs that took a gift of spare capacity have no replay code."
    if getattr(state, "convert_bonus", 0):
        return None, "Runs with unit-puzzle bonuses have no replay code."
    if state.parts_used:
        return None, "Runs played with plant parts fitted have no replay code."
    if state.fault_bonus:
        return None, "Runs with fault-tracing bonuses have no replay code."
    if state.seasons_on:
        return None, "Runs played with seasons have no replay code."
    if any(state.new_built.values()):
        return None, "Replay codes do not cover the new technology plants yet."
    if state.campaign_level or state.custom_scenario:
        return None, "Replay codes cover the ordinary scenarios, not campaign levels or custom starts."
    rounds = state.round_number - 1
    if rounds < 1:
        return None, "Play at least one round first."
    if rounds > REPLAY_MAX_ROUNDS or len(state.replay_log) >= REPLAY_LOG_MAX:
        return None, "This run is too long to fit in a code."
    seed = state.seed.split("-", 1)[-1]
    if not re.fullmatch(_SEED, seed) or state.scenario not in SCENARIO_ORDER:
        return None, "This run's seed cannot be put in a code."
    groups = [[] for _ in range(rounds)]
    for token in state.replay_log:
        r, kind, plant = int(token[:-2]), token[-2], token[-1]
        if 1 <= r <= rounds:
            groups[r - 1].append(_KINDS.index(kind) * 7 + int(plant))
    data = [rounds]
    for i, group in enumerate(groups):
        data += ([_ROUND_BREAK] if i else []) + group
    grade = state.benchmark_grade() or "F"
    try:
        return run_code.encode({
            "game": "grid", "seed": "GRID-" + seed, "mode": REPLAY_MODE, "score": max(0, int(round(state.score()))),
            "stats": [SCENARIO_ORDER.index(state.scenario), _GRADES.index(grade)], "data": data,
        }), ""
    except run_code.RunCodeError:
        return None, "This run is too long to fit in a code."


def _read_shared(text):
    """(parts, "") for a shared-format replay code, else (None, a plain reason)."""
    found = run_code.decode(text, "grid")
    if not found["ok"]:
        return None, found["message"]
    data = found.get("data")
    if found["mode"] != REPLAY_MODE or not data or not found["seed"] or found["score"] is None or len(found["stats"]) != 2:
        return None, "That run code is not a Grid replay."
    rounds, actions = data[0], data[1:]
    scenario, grade = found["stats"]
    groups = [[]]
    for byte in actions:
        if byte == _ROUND_BREAK:
            groups.append([])
        elif byte < len(_KINDS) * 7:
            groups[-1].append(_KINDS[byte // 7] + str(byte % 7))
        else:
            return None, "That code has an action I cannot read."
    if not (1 <= rounds <= REPLAY_MAX_ROUNDS and len(groups) == rounds and scenario < len(SCENARIO_ORDER)
            and grade < len(_GRADES) and found["score"] <= 100 and len(actions) - (rounds - 1) <= REPLAY_LOG_MAX):
        return None, "That code has a number outside the allowed range."
    return {"seed": found["seed"].split("-", 1)[1], "scenario": SCENARIO_ORDER[scenario], "rounds": rounds,
            "grade": _GRADES[grade], "score": found["score"], "groups": ["".join(g) for g in groups]}, ""


def read_code(text):
    """(parts, "") for a good code, else (None, a plain reason)."""
    if not isinstance(text, str) or not text.strip():
        return None, "Paste a replay code first."
    if len(text) > REPLAY_MAX_CODE:
        return None, "That is too long to be a replay code."
    if text.strip().upper().startswith(run_code.HEADER):
        return _read_shared(text)
    text = text.strip().upper()
    match = _CODE.match(text)
    if not match:
        return None, "That does not look like a Grid replay code."
    body, check = text.rsplit(":", 1)
    if _check(body) != check:
        return None, "That code has a typing mistake: its check letters do not match."
    seed, scenario, rounds, grade, score, actions, _ = match.groups()
    rounds, scenario, score = int(rounds), int(scenario), int(score)
    groups = actions.split("/")
    if not 1 <= rounds <= REPLAY_MAX_ROUNDS or scenario >= len(SCENARIO_ORDER) or score > 100 or len(groups) > rounds:
        return None, "That code has a number outside the allowed range."
    if any(_ACTION.sub("", group) for group in groups):
        return None, "That code has an action I cannot read."
    return {"seed": seed, "scenario": SCENARIO_ORDER[scenario], "rounds": rounds, "grade": grade, "score": score, "groups": groups}, ""


def play_replay(parts):
    """Play the code on a fresh grid of its own. Returns {"lines": [one sentence per round], "grade", "score", "match"}."""
    grid = GridState()
    grid.seed = "GRID-" + parts["seed"]
    grid.apply_scenario(parts["scenario"])
    lines = []
    for r in range(parts["rounds"]):
        group = parts["groups"][r] if r < len(parts["groups"]) else ""
        for kind, index in _ACTION.findall(group):
            plant = PLANT_TYPES[int(index)]
            {"B": grid.build_plant, "R": grid.retire_plant, "M": grid.maintain_plant}[kind](plant)
        grid.advance_round()
        lines.append(scrub_lines(grid.round_snapshots[-1]))
    grade = grid.benchmark_grade() or "F"
    score = int(round(grid.score()))
    return {"lines": lines, "grade": grade, "score": score, "match": grade == parts["grade"] and abs(score - parts["score"]) <= 1}


def result_text(parts, result):
    text = f"Replay ends with grade {result['grade']} and a clean score of {result['score']} after {parts['rounds']} round(s)."
    if result["match"]:
        return text + " That matches what the code claims."
    return (
        text + f" The code claims grade {parts['grade']}, score {parts['score']}: this run probably used something the replay "
        "does not cover (policies, demand response, grants, career perks, a daily grid or the siting map), so the two differ."
    )


def render_replay():
    state = runstate.state
    frames = runstate.replay_frames
    slider = document.getElementById("replay-slider")
    readout = document.getElementById("replay-readout")
    result = document.getElementById("replay-result")
    count = len(frames["lines"]) if frames else 0
    slider.hidden = readout.hidden = result.hidden = not frames
    if frames:
        slider.min, slider.max = "1", str(max(1, count))
        if frames.get("fresh"):  # a newly loaded replay starts at its last round (the markup's own value is 1)
            frames["fresh"] = False
            slider.value = str(count)
        index = max(1, min(count, int(float(slider.value or count))))
        slider.value = str(index)
        readout.innerText = frames["lines"][index - 1]
        result.innerText = result_text(frames["parts"], frames["result"])
    document.getElementById("replay-note").innerText = runstate.replay_message or (
        "Make a code from this run to share it, or paste one and watch it play back here. The replay never touches your game."
    )
    document.getElementById("replay-summary").innerText = "Replay code" + (f": {len(state.replay_log)} action(s) noted" if state.replay_log else "")
    document.getElementById("replay-copy-button").disabled = not document.getElementById("replay-code").value


def show_replay(text):
    """Read a code and load the viewer. Returns the message shown."""
    parts, reason = read_code(text)
    if parts is None:
        runstate.replay_frames = None
        runstate.replay_message = reason
        return reason
    result = play_replay(parts)
    runstate.replay_frames = {"parts": parts, "result": result, "lines": result["lines"], "fresh": True}
    runstate.replay_message = "Replay ready: slide through the rounds."
    return runstate.replay_message


def copy_code(text):
    return "Code copied." if text and _copy_to_clipboard(text) else "Your browser would not copy it: select the code and copy it by hand."
