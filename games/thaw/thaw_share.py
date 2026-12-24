"""G-8: challenge codes. A mid-run position of Regions A to C from an earlier round goes into the shared run code
(shared/run_code.py, mode "takeover": score = the sender's degrees saved x100, stats = hand-over round and target round, data =
the position). A friend pastes it and takes over from that round, to save more degrees by the target round.

The friend's run is played inside the Director sandbox's set-aside (thaw_director.enter/leave, `runstate.sandbox["friend"]`), so
their own game is put aside whole, get_state() keeps answering with it, and nothing is earned, banked or written to storage.
A code is untrusted: every number is range checked and one bad value refuses the whole code before anything is touched.
It holds numbers only, never a name or typed text, and it is not verified (anyone can write one).

Positions are remembered in memory only (`checkpoints`): the start of each round played since the page was opened."""

import json
import zlib

import run_code
from js import document

import thaw_runstate as runstate
from thaw_station import dampening_on
from thaw_bridge import _num
from thaw_director import enter as director_enter, leave as director_leave
from thaw_model import average_saved, deg, region, region_b, region_c, region_d
from thaw_rules import (
    DIFFICULTIES, DIFFICULTY_KEYS, LOADOUTS, POLICY_STANCES, RESCUE_DURATION_ROUNDS, STARTING_FUNDS,
)
from thaw_sciencelog import _auto_play_worst_case_region, _log_action, science_log

SHARE_MODE = "takeover"
CHECKPOINT_MAX = 60      # hand-over rounds remembered in this visit
ROUND_MAX = 500          # the latest round a position can be handed over from
EXTRA_ROUNDS_MAX = 500   # how far past it the target round may be
SUGGESTED_GAP = 10       # the hand-over round offered first: this many rounds before now
SAMPLE_STEPS = (24, 12, 4)   # how many points of each temperature history a code carries (fewer only if it would not fit)
JSON_MAX = 20000         # the unpacked size limit
_STANCES = tuple(POLICY_STANCES)
_LOADOUT_KEYS = tuple(entry[0] for entry in LOADOUTS)
_MANAGED = (region, region_b, region_c)

checkpoints = []         # [{"round", "game": [...], "regions": [{...}]}], oldest first; changed in place only


# ---------------------------------------------------------------------------------------------------------------------
# Remembering positions
# ---------------------------------------------------------------------------------------------------------------------
def handover_problem():
    """"" when this run can be handed to a friend, else one sentence saying why not."""
    if dampening_on():
        return "A run with the starter dampening upgrade can't be handed over: refund it under Station upgrades, then start a new game."
    if runstate.sandbox is not None:
        return "This is not your own game (a sandbox or a friend's run), so there is nothing of yours to hand over."
    if (runstate.hold_the_line or runstate.challenge is not None or runstate.crises["on"] or runstate.grants["on"]
            or runstate.stabilise["on"] or runstate.survey["on"] or runstate.boon_in_run or runstate.boon_monitor_discount):
        return ("Challenge codes cover ordinary runs (any difficulty, the long game, hard mode). Hold the Line, ladder "
                "challenges, crises, grants, sensor routing, survey mode and the daily boon cannot be handed over.")
    if region.round_number > ROUND_MAX + EXTRA_ROUNDS_MAX:
        return "This run is too long to hand over."
    return ""


def _capture_region(r):
    return {
        "funds": r.funds, "capacity": dict(r.capacity), "temperature": r.temperature,
        "counterfactual": r.counterfactual_temperature, "melt": r.melt_started_round, "melt_damp": r.dampening_at_melt_start,
        "stance": r.policy_stance, "rescue_used": r.rescue_used, "rescue_left": r.rescue_rounds_left,
        "steady": r.stabilized_rounds, "restored": r.restored_total, "milestone": r.milestone_delay_announced,
        "since": r.rounds_since_tipping_event, "tips": r.tipping_events, "streak": r.best_stable_streak,
        "accel": r.average_acceleration_factor, "samples": r.acceleration_samples,
        "history": list(r.temperature_history),
    }


def note_checkpoint():
    """Called after an Advance Round in your own game: remembers the start of the new round."""
    if handover_problem() or region.round_number > ROUND_MAX:
        return
    forget_from(region.round_number)
    checkpoints.append({
        "round": region.round_number,
        "game": [
            DIFFICULTY_KEYS.index(runstate.difficulty), int(runstate.long_game), int(runstate.hard_mode),
            _LOADOUT_KEYS.index(runstate.loadout) + 1 if runstate.loadout in _LOADOUT_KEYS else 0,
            runstate.carbon_bank, runstate.crates_delivered, runstate.crates_opened,
        ],
        "regions": [_capture_region(r) for r in _MANAGED],
    })
    del checkpoints[:-CHECKPOINT_MAX]


def forget_from(round_number):
    """Drops remembered positions at or after a round (a rewind, or the round being recorded again)."""
    checkpoints[:] = [c for c in checkpoints if c["round"] < round_number]


def forget_all():
    del checkpoints[:]


def handover_rounds():
    """The rounds a friend can take over from: remembered ones earlier than the current round."""
    if handover_problem():
        return []
    return [c["round"] for c in checkpoints if c["round"] < region.round_number]


def suggested_round():
    rounds = handover_rounds()
    if not rounds:
        return None
    wanted = region.round_number - SUGGESTED_GAP
    return min(rounds, key=lambda n: (abs(n - wanted), n))


# ---------------------------------------------------------------------------------------------------------------------
# Packing and unpacking
# ---------------------------------------------------------------------------------------------------------------------
def sample_indexes(length, steps):
    """Which entries of a history of `length` rounds a code carries: all when short, else `steps` evenly spread ones
    plus the last three (the trend reads them)."""
    if length <= steps + 3:
        return list(range(length))
    spread = length - 3
    return [(i * (spread - 1)) // (steps - 1) for i in range(steps)] + [length - 3, length - 2, length - 1]


def _expand(values, length, steps):
    """The full history a code's sampled points stand for (straight lines between them)."""
    indexes = sample_indexes(length, steps)
    out = []
    for (i0, v0), (i1, v1) in zip(zip(indexes, values), zip(indexes[1:], values[1:])):
        out.extend(v0 + (v1 - v0) * (k - i0) / (i1 - i0) for k in range(i0, i1))
    out.extend(values[-1:])
    return out


def _round4(value):
    return int(round(value * 10000))


def _pack_region(state, steps):
    stance = _STANCES.index(state["stance"]) + 1 if state["stance"] in _STANCES else 0
    melt_damp = -1 if state["melt_damp"] is None else _round4(state["melt_damp"])
    history, previous, deltas = state["history"], 0, []
    for i in sample_indexes(len(history), steps):
        value = int(round(history[i] * 100))
        deltas.append(value - previous)
        previous = value
    return [
        int(round(state["funds"] * 100)), state["capacity"]["output"], state["capacity"]["preserve"],
        state["capacity"]["monitor"], _round4(state["temperature"]), _round4(state["counterfactual"]),
        state["melt"] or 0, melt_damp, stance, int(state["rescue_used"]), state["rescue_left"], state["steady"],
        _round4(state["restored"]), int(state["milestone"]), state["since"], state["tips"], state["streak"],
        _round4(state["accel"]), state["samples"], deltas,
    ]


# (lowest, highest) for each whole number of a packed region, in _pack_region's order.
_REGION_BOUNDS = (
    (0, 10**15), (0, 10**9), (0, 10**9), (0, 10**9), (-10**9, 10**14), (-10**9, 10**14), (0, ROUND_MAX),
    (-1, 10000), (0, len(_STANCES)), (0, 1), (0, RESCUE_DURATION_ROUNDS), (0, ROUND_MAX), (0, 10**10), (0, 1),
    (0, ROUND_MAX), (0, ROUND_MAX), (0, ROUND_MAX), (0, 10**12), (0, ROUND_MAX),
)
_GAME_BOUNDS = ((0, len(DIFFICULTY_KEYS) - 1), (0, 1), (0, 1), (0, len(_LOADOUT_KEYS)), (0, 1000), (0, 1000), (0, 1000))


def _ints(row, bounds):
    return (isinstance(row, list) and len(row) == len(bounds)
            and all(type(v) is int and lo <= v <= hi for v, (lo, hi) in zip(row, bounds)))


def make_code(from_round):
    """(code, "") for handing over from `from_round`, else ("", a plain reason)."""
    problem = handover_problem()
    if problem:
        return "", problem
    entry = next((c for c in checkpoints if c["round"] == from_round and from_round < region.round_number), None)
    if entry is None:
        return "", "Play at least two rounds, then pick an earlier round to hand over from."
    target = int(round(max(0.0, average_saved()) * 100))
    for steps in SAMPLE_STEPS:
        body = [1, steps, entry["game"], [_pack_region(state, steps) for state in entry["regions"]]]
        data = zlib.compress(json.dumps(body, separators=(",", ":")).encode("ascii"), 9)
        if len(data) <= run_code.MAX_DATA:
            try:
                return run_code.encode({"game": "thaw", "mode": SHARE_MODE, "score": target,
                                        "stats": [from_round, region.round_number], "data": data}), ""
            except run_code.RunCodeError:
                break
    return "", "This run's numbers are too large to fit in a code."


def read_code(text):
    """(challenge, "") for a good code, else (None, a plain reason). Changes nothing."""
    if not isinstance(text, str) or not text.strip():
        return None, "Paste a challenge code first."
    found = run_code.decode(text, "thaw")
    if not found["ok"]:
        return None, found["message"]
    broken = "That code is not a complete Thaw challenge, so nothing was changed."
    if found["mode"] != SHARE_MODE or "data" not in found or found["score"] is None or len(found["stats"]) != 2:
        return None, broken
    first, last = found["stats"]
    if not (2 <= first <= ROUND_MAX and first < last <= first + EXTRA_ROUNDS_MAX and found["score"] <= 10**12):
        return None, broken
    try:
        unpacker = zlib.decompressobj()
        raw = unpacker.decompress(bytes(found["data"]), JSON_MAX)
        if unpacker.unconsumed_tail or not unpacker.eof:
            return None, broken
        body = json.loads(raw.decode("ascii"))
    except (ValueError, zlib.error, RecursionError):
        return None, broken
    if not (isinstance(body, list) and len(body) == 4 and body[0] == 1 and body[1] in SAMPLE_STEPS):
        return None, broken
    steps, game, regions = body[1], body[2], body[3]
    if not (_ints(game, _GAME_BOUNDS) and game[6] <= game[5] and isinstance(regions, list) and len(regions) == 3):
        return None, broken
    length = first - 1
    count = len(sample_indexes(length, steps))
    out = []
    for row in regions:
        if not (isinstance(row, list) and len(row) == len(_REGION_BOUNDS) + 1 and _ints(row[:-1], _REGION_BOUNDS)):
            return None, broken
        deltas = row[-1]
        if not (isinstance(deltas, list) and len(deltas) == count and all(_num(v, -10**12, 10**12) for v in deltas)):
            return None, broken
        total, values = 0, []
        for delta in deltas:
            total += delta
            values.append(total / 100)
        if not all(-10**7 <= v <= 10**10 for v in values):
            return None, broken
        out.append((row[:-1], _expand(values, length, steps)))
    return {"from": first, "to": last, "target": found["score"] / 100, "game": game, "regions": out,
            "code": found["code"]}, ""


# ---------------------------------------------------------------------------------------------------------------------
# Taking over
# ---------------------------------------------------------------------------------------------------------------------
def friend():
    """The friend's-run record while one is being played, else None."""
    return runstate.sandbox.get("friend") if runstate.sandbox is not None else None


def _apply_region(r, row, history, round_number):
    (funds, output, preserve, monitor, temperature, counterfactual, melt, melt_damp, stance, rescue_used, rescue_left,
     steady, restored, milestone, since, tips, streak, accel, samples) = row
    r.round_number = round_number
    r.funds = funds / 100
    r.capacity.update(output=output, preserve=preserve, monitor=monitor)
    r.temperature = temperature / 10000
    r.counterfactual_temperature = counterfactual / 10000
    r.melt_started_round = melt or None
    r.dampening_at_melt_start = None if melt_damp < 0 else melt_damp / 10000
    r.policy_stance = _STANCES[stance - 1] if stance else None
    r.policy_dampening = POLICY_STANCES[r.policy_stance]["dampening"] if stance else 0.0
    r.rescue_used = bool(rescue_used or rescue_left)
    r.rescue_rounds_left = rescue_left
    r.stabilized_rounds = steady
    r.restored_total = restored / 10000
    r.milestone_delay_announced = bool(milestone)
    r.rounds_since_tipping_event = since
    r.tipping_events = tips
    r.best_stable_streak = max(streak, since)
    r.average_acceleration_factor = accel / 10000
    r.acceleration_samples = samples
    r.temperature_history = list(history)


def take_over(real_state, challenge):
    """Sets the player's own game aside and puts the friend's position on the board. `challenge` is read_code()'s."""
    if friend() is not None:
        director_leave()
    if runstate.sandbox is not None:
        return False
    director_enter(real_state)
    difficulty, long_game, hard_mode, loadout, carbon, delivered, opened = challenge["game"]
    runstate.difficulty = DIFFICULTY_KEYS[difficulty]
    runstate.long_game = bool(long_game)
    runstate.hard_mode = bool(hard_mode)
    runstate.loadout = _LOADOUT_KEYS[loadout - 1] if loadout else None
    runstate.carbon_bank = carbon
    runstate.carbon_ledger = []  # a challenge code carries the balance only
    runstate.crates_delivered, runstate.crates_opened = delivered, opened
    for r, (row, history) in zip(_MANAGED, challenge["regions"]):
        _apply_region(r, row, history, challenge["from"])
    if runstate.loadout:
        region.loadout_dampening = next(e[4] for e in LOADOUTS if e[0] == runstate.loadout)
    # Region D takes no decisions, so it is simply played again from a fresh start up to the hand-over round.
    region_d.funds = max(0.0, STARTING_FUNDS + DIFFICULTIES[runstate.difficulty]["funds"])
    for _ in range(challenge["from"] - 1):
        _auto_play_worst_case_region()
    science_log.clear()
    _log_action("A", f"you took over a friend's run at round {challenge['from']}.")
    runstate.sandbox["friend"] = {
        "from": challenge["from"], "to": challenge["to"], "target": challenge["target"], "result": None,
        "code": challenge["code"],
    }
    return True


def after_friend_round():
    """Freezes the friend's-run result the first time the target round is reached."""
    run = friend()
    if run is not None and run["result"] is None and region.round_number >= run["to"]:
        run["result"] = max(0.0, average_saved())


def friend_text():
    """The one paragraph about the friend's run being played. Shows both figures, with no ranking of the player."""
    run = friend()
    if run is None:
        return ""
    target = run["target"]
    if run["result"] is None:
        return (
            f"Friend's run: you took over at round {run['from']}. By round {run['to']} they had {deg(target, 2)} saved "
            f"on average across Regions A to C; you have {deg(max(0.0, average_saved()), 2)} at round {region.round_number}. "
            "Nothing here is saved. Codes are not verified."
        )
    mine = run["result"]
    gap = round(mine - target, 2)
    if gap > 0:
        verdict = f"you saved {deg(gap, 2)} more"
    elif gap < 0:
        verdict = f"their line saved {deg(-gap, 2)} more, and you can take it over again any time"
    else:
        verdict = "exactly the same"
    return (
        f"Round {run['to']} reached: yours {deg(mine, 2)} saved, theirs {deg(target, 2)}: {verdict}. "
        "You can keep playing; nothing here is saved."
    )


# ---------------------------------------------------------------------------------------------------------------------
# The "Hand this run to a friend" section (static markup in index.html)
# ---------------------------------------------------------------------------------------------------------------------
_drawn_rounds = []  # the rounds the list was last built from, so a redraw keeps the player's pick
message = [""]      # what the last button press said


def share_status_text():
    if friend() is not None:
        return friend_text()
    problem = handover_problem()
    if problem:
        return problem
    if not handover_rounds():
        return ("Send a friend this run from an earlier round. Play at least two rounds (since opening this page), "
                "then make a code.")
    return (
        f"Your friend takes over at the round you pick and tries to save more than your "
        f"{deg(max(0.0, average_saved()), 2)} by round {region.round_number}."
    )


def selected_round():
    raw = str(document.getElementById("share-round").value)
    rounds = handover_rounds()
    return int(raw) if raw.isdigit() and int(raw) in rounds else suggested_round()


def share_run_code():
    """(code, "") or ("", why) for the "Share with friends" button (shared/run-code.js mountShare)."""
    return make_code(selected_round())


def render_share():
    document.getElementById("share-status").innerText = share_status_text()
    rounds = handover_rounds()
    select = document.getElementById("share-round")
    if _drawn_rounds != [region.round_number] + rounds:
        keep = str(select.value)
        _drawn_rounds[:] = [region.round_number] + rounds
        options = "".join(f'<option value="{n}">Round {n}</option>' for n in reversed(rounds))
        select.innerHTML = options or '<option value="">no earlier round yet</option>'
        select.value = keep if keep.isdigit() and int(keep) in rounds else str(suggested_round() or "")
    select.disabled = not rounds
    document.getElementById("share-make-button").disabled = not rounds
    playing = friend() is not None
    document.getElementById("share-take-button").innerText = "Start this run again" if playing else "Take over this run"
    document.getElementById("share-leave-button").hidden = not playing
    document.getElementById("share-message").innerText = message[0]
