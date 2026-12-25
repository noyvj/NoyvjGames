"""Reset this round, the Rewind Token, and Play 5 rounds (snapshots, automatic rounds)."""

import copy

from js import document

import drift_runstate as runstate
from drift_civics import FESTIVALS, PARTNERS, PROGRAMMES, end_partner, hold_festival, run_programme, sign_partner
from drift_collection import _collect_after_round
from drift_ledger import latest_recap
from drift_model_region import RegionState, region
from drift_regional import _sync_spillover, neighbor_spillover
from drift_rules import (
    CALENDAR_KINDS, CAPACITY_LABEL, CAPACITY_TYPES, COUNCIL_BY_ID, POLICIES, SCRUBBER_MIN_ROUND, STRAIN_LEVEL_THRESHOLDS,
)


# ---- I-15 / GI-18: undo family ---------------------------------------------


def _clone_region(saved_dict):
    other = RegionState()
    other.__dict__.clear()
    other.__dict__.update(copy.deepcopy(saved_dict))
    return other


def _take_round_start_snapshot():
    return {
        "funds": region.funds,
        "capacity": dict(region.capacity),
        "community_spaces": region.community_spaces,
        "policy_level": dict(region.policy_level),
        "cumulative_services_investment": region.cumulative_services_investment,
        "spend_by_type": dict(region.spend_by_type),
        "round_spend": dict(region.round_spend),
        "braced_rounds": list(region.braced_rounds),
        "neighbor": copy.deepcopy(runstate.neighbor.__dict__) if runstate.neighbor is not None else None,
        "support_sent": runstate.neighbor_support_sent,
        "scoped": region.round_scoped_snapshot(),
    }


def _take_full_snapshot():
    return {
        "region": copy.deepcopy(region.__dict__),
        "neighbor": copy.deepcopy(runstate.neighbor.__dict__) if runstate.neighbor is not None else None,
        "support_sent": runstate.neighbor_support_sent,
        "round_start": copy.deepcopy(runstate.round_start_snapshot),
    }


def reset_round():
    """I-15: refund everything decided since the round began (capacity, policies,
    reallocations and neighbour moves). Returns False if there is nothing to undo."""
    snap = runstate.round_start_snapshot
    if snap is None or region.round_buys <= 0:
        return False
    region.funds = snap["funds"]
    region.capacity = dict(snap["capacity"])
    region.community_spaces = snap.get("community_spaces", region.community_spaces)
    region.policy_level = dict(snap["policy_level"])
    region.cumulative_services_investment = snap["cumulative_services_investment"]
    region.spend_by_type = dict(snap["spend_by_type"])
    region.round_spend = dict(snap["round_spend"])
    region.braced_rounds = list(snap.get("braced_rounds", region.braced_rounds))
    region.round_buys = 0
    region.last_spend = None
    # GI-10. A council pick is not a purchase and stays adopted, so it stays in the record too.
    region.decision_log = [e for e in region.decision_log if e[0] != region.round_number or e[1] == "council"]
    if "scoped" in snap:  # GI-23: this round's votes and rebates go back too
        region.restore_round_scoped(snap["scoped"])
    runstate.neighbor = _clone_region(snap["neighbor"]) if snap["neighbor"] is not None else None
    runstate.neighbor_support_sent = snap["support_sent"]
    return True


def rewind_available():
    return region.rewind_used_round is None and runstate.rewind_snapshot is not None


def use_rewind_token():
    """GI-18: one take-back per region. Restores the whole state to just before the
    last Advance Round (anything decided since is refunded with it)."""
    if not rewind_available():
        return False
    snap = runstate.rewind_snapshot
    region.__dict__.clear()
    region.__dict__.update(copy.deepcopy(snap["region"]))
    region.rewind_used_round = region.round_number
    runstate.neighbor = _clone_region(snap["neighbor"]) if snap["neighbor"] is not None else None
    runstate.neighbor_support_sent = snap["support_sent"]
    runstate.round_start_snapshot = copy.deepcopy(snap["round_start"]) if snap["round_start"] is not None else _take_round_start_snapshot()
    runstate.rewind_snapshot = None
    return True


def _reset_undo_state():
    """After a load or a fresh start: nothing earlier than now can be undone."""
    region.round_buys = 0
    runstate.round_start_snapshot = _take_round_start_snapshot()
    runstate.rewind_snapshot = None
    runstate.rewind_armed = False


# ---- GI-30: Play 5 rounds ----------------------------------------------------
PLAY_ROUNDS_COUNT = 5


def _strain_rank(fraction):
    rank = 0
    for index, (threshold, _label) in enumerate(STRAIN_LEVEL_THRESHOLDS):
        if fraction >= threshold:
            rank = index
    return rank


def _auto_block_reason():
    """Why an automatic run must not start the current round, or None. A braceable
    calendar event due this round has to be braced by hand, or advanced by hand."""
    event = region.calendar_event()
    if (
        event is not None
        and CALENDAR_KINDS[event["kind"]]["braceable"]
        and region.round_number not in region.braced_rounds
    ):
        return f"{event['name']} is due this round: brace for it, or press Advance Round yourself"
    if region.emergency_available():  # GI-26: a surge response is chosen by hand, like a brace
        return f"{region.calendar_event()['name']} is due this round: pick a response, or press Advance Round yourself"
    return None


def _run_auto_rounds(count, before_round=None):
    """Advance up to `count` rounds as automatic rounds. `before_round` (optional) makes
    purchases first (the Budget Autopilot). Stops early, after the round that caused it, if
    strain moves up a level, a second-wave event arrives, the neighbouring district starts
    sending people, or the Crisis Calendar shows a braceable event for next round; and
    refuses to start a round whose braceable event is unbraced. Returns (advanced, reason)."""
    advanced = 0
    reason = None
    for _ in range(count):
        blocked = _auto_block_reason()
        if blocked:
            reason = blocked
            break
        level_before = _strain_rank(region.strain_fraction())
        wave_before = region.second_wave_status
        spill_before = neighbor_spillover()
        _sync_spillover()
        if before_round is not None:
            before_round()
        runstate.rewind_snapshot = _take_full_snapshot()
        completed = region.round_number
        region.advance_round(auto=True)
        if runstate.neighbor is not None:
            runstate.neighbor.advance_round()
        _sync_spillover()
        _collect_after_round(completed)
        advanced += 1
        upcoming = region.calendar_event(region.round_number + 1)
        if _strain_rank(region.strain_fraction()) > level_before:
            reason = f"strain rose to {region.strain_level()}"
        elif region.second_wave_status != wave_before:
            reason = {
                "warned": "a second wave was announced",
                "active": "the second wave arrived",
                "done": "the second wave ended",
            }.get(region.second_wave_status, "a forecast event arrived")
        elif spill_before == 0.0 and neighbor_spillover() > 0.0:
            reason = "the neighbouring district went critical and is sending people your way"
        elif (
            upcoming is not None
            and CALENDAR_KINDS[upcoming["kind"]]["braceable"]
            and upcoming["round"] not in region.braced_rounds
        ):
            reason = f"the Crisis Calendar shows {upcoming['name']} next round"
        if reason:
            break
    runstate.round_start_snapshot = _take_round_start_snapshot()
    return advanced, reason


def play_rounds(count=PLAY_ROUNDS_COUNT):
    """Advance up to `count` rounds with the current allocation (no purchases).
    Returns (rounds advanced, reason or None)."""
    return _run_auto_rounds(count)


def render_round_tools():
    buys = region.round_buys
    reset_button = document.getElementById("reset-round-button")
    reset_button.disabled = not (buys > 0 and runstate.round_start_snapshot is not None)
    reset_button.innerText = (
        f"↩️ Reset this round ({buys} decision{'s' if buys != 1 else ''})" if buys > 0 else "↩️ Reset this round"
    )
    rewind_button = document.getElementById("rewind-button")
    if region.rewind_used_round is not None:
        rewind_button.innerText = f"⏪ Rewind Token used in round {region.rewind_used_round}"
        rewind_button.disabled = True
    elif runstate.rewind_snapshot is None:
        rewind_button.innerText = "⏪ Rewind Token (1 left)"
        rewind_button.disabled = True
    elif runstate.rewind_armed:
        rewind_button.innerText = "Confirm: undo the last Advance Round"
        rewind_button.disabled = False
    else:
        rewind_button.innerText = "⏪ Rewind Token (1 left)"
        rewind_button.disabled = False
    document.getElementById("play-rounds-button").innerText = f"⏩ Play {PLAY_ROUNDS_COUNT} rounds"
    note = document.getElementById("round-tools-note")
    note.innerText = runstate.round_tools_message
    note.hidden = runstate.round_tools_message == ""
    recap = latest_recap()
    details = document.getElementById("round-recap-details")
    details.hidden = recap is None
    document.getElementById("round-recap-display").innerText = recap or ""


# ---- GI-10: the What-if replay ----
def _apply_decision(sim, verb, arg):
    if verb == "invest":
        return arg in CAPACITY_TYPES and sim.invest(arg)
    if verb == "policy":
        return sim.invest_policy(arg)
    if verb == "realloc":
        from_type, _, to_type = (arg or "").partition(">")
        return sim.reallocate(from_type, to_type)
    if verb == "brace":
        return sim.brace()
    if verb == "community":
        return sim.invest_community()
    if verb == "modular":
        return sim.build_modular()
    if verb == "permanent":
        return sim.build_permanent()
    if verb == "partner":
        action, _, partner_id = (arg or "").partition(":")
        return {"sign": sign_partner, "end": end_partner}.get(action, lambda *_: False)(sim, partner_id)
    if verb == "volunteer":
        return run_programme(sim, arg)
    if verb == "festival":
        return hold_festival(sim, arg)
    if verb == "council":
        if arg not in COUNCIL_BY_ID:  # a damaged or edited save
            return False
        sim.council_picks.append(arg)
        sim._log_decision("council", arg)
        return True
    return False


def replay_region(source, log=None):
    """A fresh region with source's start that makes the logged decisions round by round up to source's current
    round (including the decisions already made this round). Returns (region, skipped): skipped counts decisions the
    replay could not afford."""
    sim = RegionState()
    sim.learning_active = source.learning_active
    sim.accelerated_severity_enabled = source.accelerated_severity_enabled
    sim.calendar_enabled = source.calendar_enabled
    sim.seasons_enabled = source.seasons_enabled
    sim.lucky_enabled = source.lucky_enabled  # GI-16
    sim.civics["shape"] = source.civics["shape"]  # DR-6
    sim.civics["festivals"] = source.civics["festivals"]  # DR-7
    sim.civics["volunteers"] = source.civics["volunteers"]  # DR-9
    sim.civics["sister"] = copy.deepcopy(source.civics["sister"])  # PD-6
    sim.civics["mix_on"] = source.civics["mix_on"]  # DR-1
    sim.apply_legacy(source.legacy_perks, source.hard_mode)
    if source.crisis_start_enabled:
        sim.set_crisis_start(True)
    if source.atlas_region:
        sim.apply_atlas(source.atlas_region)
    entries = source.decision_log if log is None else log
    skipped = pos = 0
    while True:
        while pos < len(entries) and entries[pos][0] <= sim.round_number:
            _round, verb, arg, count = entries[pos]
            for _ in range(count):
                if not _apply_decision(sim, verb, arg):
                    skipped += 1
            pos += 1
        if sim.round_number >= source.round_number:
            return sim, skipped
        sim.advance_round()


def replay_matches(source):
    """True when replaying the unchanged log gives exactly the real run (so a what-if is honest)."""
    if runstate.neighbor is not None or (not source.decision_log and source.round_number > 1):
        return False
    sim, skipped = replay_region(source)
    same = len(sim.wellbeing_log) == len(source.wellbeing_log) and all(
        abs(a - b) < 1e-6 for a, b in zip(sim.wellbeing_log, source.wellbeing_log)
    )
    return skipped == 0 and same and abs(sim.funds - source.funds) < 1e-6


def whatif_log(log, index, swap):
    """A copy of the log with ONE decision changed: entry `index` loses one of its count; `swap` (a capacity type, for
    an invest entry) adds one of that instead, or None for "one fewer"."""
    out = [list(e) for e in log]
    entry = out[index]
    entry[3] -= 1
    new = [[entry[0], "invest", swap, 1]] if swap else []
    out[index:index + 1] = ([entry] if entry[3] > 0 else []) + new
    return out


def scrubber_note():
    """Why the What-if replay is not offered, or "" when it is."""
    if region.round_number < SCRUBBER_MIN_ROUND:
        return f"Play to round {SCRUBBER_MIN_ROUND} to try a what-if."
    if not replay_matches(region):
        return ("This run cannot be replayed exactly: it began before decisions were recorded, used the neighbouring "
                "district or a system with its own choices (advisors, votes, emergency response, grants), or switched "
                "Accelerated Severity, the Crisis Calendar, Seasons or Arrival mix after round 1.")
    return ""


def _decision_label(verb, arg):
    """The words for one logged decision. `arg` is whatever the save held, so an unknown one is never echoed."""
    if verb == "invest":
        return CAPACITY_LABEL.get(arg, "purchase")
    if verb == "policy":
        return f"policy: {POLICIES[arg]['label']}" if arg in POLICIES else "policy"
    if verb == "realloc":
        from_type, _, to_type = (arg or "").partition(">")
        return f"move capacity {CAPACITY_LABEL.get(from_type, '?')} to {CAPACITY_LABEL.get(to_type, '?')}"
    if verb == "council":
        return f"council: {COUNCIL_BY_ID[arg]['name']}" if arg in COUNCIL_BY_ID else "council pick"
    if verb == "partner":
        action, _, partner_id = (arg or "").partition(":")
        name = PARTNERS[partner_id]["label"] if partner_id in PARTNERS else "?"
        return f"partnership: {'end' if action == 'end' else 'sign'} {name}"
    if verb == "festival":
        return f"{FESTIVALS[arg]['label']} festival" if arg in FESTIVALS else "festival"
    if verb == "volunteer":
        return PROGRAMMES[arg]["label"] if arg in PROGRAMMES else "volunteer hours"
    named = {"community": "Community Spaces", "modular": "Modular units", "permanent": "Permanent homes"}
    return named.get(verb, "brace")


def scrubber_choices(round_number):
    """[(log index, text)] for the decisions made in one round."""
    return [(i, f"{_decision_label(e[1], e[2])} x{e[3]}") for i, e in enumerate(region.decision_log) if e[0] == round_number]


def scrubber_swaps(index):
    """[(value, text)] for the ways one decision may be changed ("" = one fewer)."""
    entry = region.decision_log[index]
    swaps = [("", "One fewer")]
    if entry[1] == "invest":
        swaps += [(t, f"One {CAPACITY_LABEL[t]} instead") for t in CAPACITY_TYPES if t != entry[2]]
    return swaps


def run_whatif(index, swap):
    """Replays the run with one change. Returns the sentence; keeps the curve in runstate.whatif for the graph."""
    note = scrubber_note()
    if note or not 0 <= index < len(region.decision_log):
        runstate.whatif = None
        return note or "Pick a decision first."
    sim, skipped = replay_region(region, whatif_log(region.decision_log, index, swap or None))

    def thriving(value):
        return f"round {value}" if value is not None else "not yet"

    text = (f"What-if: wellbeing now {sim.wellbeing_score():.0f} instead of {region.wellbeing_score():.0f}; "
            f"Thriving from {thriving(sim.thriving_round)} instead of {thriving(region.thriving_round)}")
    if skipped:
        text += (f"; {skipped} later decision{'s' if skipped != 1 else ''} could not be afforded and "
                 f"{'were' if skipped != 1 else 'was'} skipped")
    runstate.whatif = {"wellbeing": list(sim.wellbeing_log), "text": text + "."}
    return runstate.whatif["text"]


def _options(pairs, chosen):
    return "".join(
        f'<option value="{value}"{" selected" if str(value) == chosen else ""}>{text}</option>' for value, text in pairs
    )


def _pick(element_id, pairs):
    """Fill a select, keeping its current choice when it is still offered. Returns the value chosen."""
    select = document.getElementById(element_id)
    values = [str(value) for value, _text in pairs]
    current = str(getattr(select, "value", ""))
    chosen = current if current in values else (values[0] if values else "")
    select.innerHTML = _options(pairs, chosen)
    select.value = chosen
    return chosen


def render_scrubber():
    open_now = runstate.scrubber_open
    document.getElementById("scrubber-toggle-button").innerText = "Hide What-if" if open_now else "\u23ea What-if"
    document.getElementById("scrubber-panel").hidden = not open_now
    if not open_now:
        return
    note = scrubber_note()
    document.getElementById("scrubber-note").innerText = note or "Pick a round, change one decision, replay to now."
    rounds = [] if note else sorted({e[0] for e in region.decision_log})
    chosen_round = _pick("scrubber-round-select", [(r, f"Round {r}") for r in rounds])
    choices = scrubber_choices(int(chosen_round)) if chosen_round else []
    chosen = _pick("scrubber-decision-select", choices)
    _pick("scrubber-swap-select", scrubber_swaps(int(chosen)) if chosen else [])
    document.getElementById("scrubber-run-button").disabled = not chosen
    document.getElementById("scrubber-result").innerText = runstate.whatif["text"] if runstate.whatif else ""
