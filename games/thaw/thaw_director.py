"""GG-8: the Director sandbox. The player directs the background while three AI stewards (the GG-21 plans, at a chosen skill)
run Regions A to C; bumps cost Director points and add warming, and the aim is to tip regions into the critical tier. It is
the shared practice sandbox (shared/sandbox-mode.js): entering sets the real game aside whole (`runstate.sandbox["stash"]`)
and leaving puts it back unchanged, get_state() keeps answering with the real game, and nothing here earns an achievement,
writes browser storage or changes a record. Pure game logic and markup; the enter and leave entry points the page calls
(sandbox_enter, sandbox_leave, sandbox_is_active) are in thaw_handlers.py."""

import copy

import thaw_runstate as runstate
from thaw_bridge import _escape
from thaw_events import new_crises, new_grants
from thaw_model import RegionState, region, region_b, region_c, region_d
from thaw_rules import (
    DIRECTOR_BUMPS, DIRECTOR_MAX_POINTS, DIRECTOR_POINTS_PER_ROUND, DIRECTOR_SKILLS, DIRECTOR_START_POINTS,
)
from thaw_runs import _steward_move
from thaw_sciencelog import _log_action, science_log
from thaw_stabilise import new_stabilise
from thaw_survey import new_survey

_ALL = (region, region_b, region_c, region_d)
_MANAGED = (("A", region), ("B", region_b), ("C", region_c))
SANDBOX_NOTE = "Director sandbox: the stewards run the regions, and the other run settings are paused. Nothing here is saved."


# Also set aside and put back, but not reset (they are display choices the sandbox may flip).
_RESTORED_ONLY = ("worst_case_region_revealed", "worst_case_intro_seen", "info_page_open", "framing")


def _fresh_values():
    """The game-state variables of a brand-new standard game (device settings such as the temperature unit are not here)."""
    return {
        "long_game": False, "hold_the_line": False, "boon_monitor_discount": 0, "loadout": None, "grants": new_grants(),
        "crises": new_crises(), "stabilise": new_stabilise(), "challenge": None, "survey": new_survey(), "boon_in_run": False,
        "difficulty": "standard", "hard_mode": False, "forecast_miss_total": 0.0, "carbon_bank": 0, "carbon_ledger": [], "crates_delivered": 0,
        "crates_opened": 0, "_crate_just_opened": None, "forecast_guess": None, "forecast_total": 0, "forecast_hits": 0,
        "forecast_last": None, "convoys_sent": 0, "convoy_tax_lost": 0.0, "balance_bonuses": 0, "just_balanced": False,
        "run_over": False, "run_result": None, "just_escalated": 0, "undo_used": False, "_undo_snapshot": None,
        "preset_used_ever": False, "custom_preset": None,
    }


runstate.leave_sandbox_hook = lambda: leave()


def is_active():
    return runstate.sandbox is not None


def _reset_regions():
    for r in _ALL:
        fresh = RegionState()
        r.__dict__.clear()
        r.__dict__.update(fresh.__dict__)


def new_sandbox(real_state, skill="steady"):
    return {
        "real_state": real_state, "stash": None, "skill": skill, "points": DIRECTOR_START_POINTS, "bumps": 0,
        "first_tip": None, "peak": 0, "stewarding": False,
    }


def enter(real_state):
    """Sets the real game aside whole and starts a fresh sandbox game. `real_state` is get_state() of the real game."""
    if is_active():
        return True
    stash = {
        "regions": [copy.deepcopy(vars(r)) for r in _ALL],
        "game": {name: copy.deepcopy(getattr(runstate, name)) for name in tuple(_fresh_values()) + _RESTORED_ONLY},
        "log": copy.deepcopy(list(science_log)),
    }
    runstate.sandbox = new_sandbox(copy.deepcopy(real_state))
    runstate.sandbox["stash"] = stash
    fresh_game()
    return True


def fresh_game():
    """A new standard game inside the sandbox (also what the Restart button does); the skill choice is kept."""
    _reset_regions()
    for name, value in _fresh_values().items():
        setattr(runstate, name, value)
    science_log.clear()
    sb = runstate.sandbox
    sb.update(points=DIRECTOR_START_POINTS, bumps=0, first_tip=None, peak=0, stewarding=False)


def leave():
    """Puts the real game back exactly as it was."""
    sb = runstate.sandbox
    if sb is None:
        return True
    stash = sb["stash"]
    runstate.sandbox = None
    for r, saved in zip(_ALL, stash["regions"]):
        r.__dict__.clear()
        r.__dict__.update(saved)
    for name, value in stash["game"].items():
        setattr(runstate, name, value)
    science_log[:] = stash["log"]
    return True


def skill_plan(skill=None):
    key = skill or runstate.sandbox["skill"]
    return next(plan for k, _label, plan, _blurb in DIRECTOR_SKILLS if k == key)


def set_skill(skill):
    if not is_active() or skill not in {k for k, *_ in DIRECTOR_SKILLS}:
        return False
    runstate.sandbox["skill"] = skill
    return True


def before_round():
    """The stewards spend their funds (the same fixed plans as the GG-21 scoreboard) before the round advances."""
    sb = runstate.sandbox
    sb["stewarding"] = True
    try:
        for _label, r in _MANAGED:
            _steward_move(skill_plan(), r)
    finally:
        sb["stewarding"] = False


def tipped_labels():
    return [label for label, r in _MANAGED if r.is_critical()]


def after_round():
    """Pays out the round's Director points and notes the first tip."""
    sb = runstate.sandbox
    sb["points"] = min(DIRECTOR_MAX_POINTS, sb["points"] + DIRECTOR_POINTS_PER_ROUND)
    tipped = tipped_labels()
    sb["peak"] = max(sb["peak"], len(tipped))
    if tipped and sb["first_tip"] is None:
        sb["first_tip"] = region.round_number - 1


def _bump(key):
    return next((b for b in DIRECTOR_BUMPS if b[0] == key), None)


def _warm(r, amount):
    """Adds warming to a region and to its no-action line, like a tipping cascade, so 'saved' is not disturbed."""
    r.temperature += amount
    r.counterfactual_temperature += amount
    if r.temperature_history:
        r.temperature_history[-1] += amount


def directing():
    """The Director sandbox itself (not a friend's run, G-8, which borrows the same set-aside)."""
    return runstate.sandbox is not None and not runstate.sandbox.get("friend")


def bump(key, label=None):
    """Spends Director points on a bump. `label` names the region of a one-region bump. Returns True when it landed."""
    sb = runstate.sandbox
    entry = _bump(key)
    if not directing() or entry is None or sb["points"] < entry[4]:
        return False
    _key, name, reach, amount, cost = entry
    if reach == "one":
        if label not in ("A", "B", "C"):
            return False
        targets = [r for lab, r in _MANAGED if lab == label] + ([region_d] if label == "A" else [])
        where = f"Region {label}"
    else:
        targets, where = list(_ALL), "every region"
    for r in targets:
        _warm(r, amount)
    sb["points"] -= cost
    sb["bumps"] += 1
    _log_action(label or "ALL", f"the Director sent {name.lower()} to {where}: +{amount:g} warming.")
    return True


def handle_action(value):
    """`skill:expert`, `bump:volcano`, `bump:heat_dome:B`, `restart`. True when the sandbox game changed."""
    if not directing():
        return False
    parts = str(value).split(":")
    if parts[0] == "skill" and len(parts) == 2:
        return set_skill(parts[1])
    if parts[0] == "bump" and len(parts) in (2, 3):
        return bump(parts[1], parts[2] if len(parts) == 3 else None)
    if parts[0] == "restart":
        fresh_game()
        return True
    return False


def status_text():
    sb = runstate.sandbox
    tipped = tipped_labels()
    first = f" First tip: round {sb['first_tip']}." if sb["first_tip"] is not None else " Nothing has tipped yet."
    return (
        f"Round {region.round_number}. Director points: {sb['points']} (plus {DIRECTOR_POINTS_PER_ROUND} each round, "
        f"up to {DIRECTOR_MAX_POINTS}). Regions tipped now: {len(tipped)} of 3"
        f"{' (' + ', '.join(tipped) + ')' if tipped else ''}; most at once: {sb['peak']}. Bumps used: {sb['bumps']}.{first}"
    )


def desk_html():
    sb = runstate.sandbox
    if not directing():
        return ""
    skills = "".join(
        f'<button type="button" id="director-skill-{k}" class="secondary" data-action="director:skill:{k}" '
        f'aria-pressed="{"true" if sb["skill"] == k else "false"}" title="{_escape(blurb)}">{label}</button>'
        for k, label, _plan, blurb in DIRECTOR_SKILLS
    )
    blurb = next(b for k, _l, _p, b in DIRECTOR_SKILLS if k == sb["skill"])
    bumps = []
    for key, name, reach, amount, cost in DIRECTOR_BUMPS:
        targets = (("", "all regions"),) if reach == "all" else tuple((lab, f"Region {lab}") for lab in "ABC")
        for lab, where in targets:
            act = f"director:bump:{key}" + (f":{lab}" if lab else "")
            ident = f"director-bump-{key}" + (f"-{lab.lower()}" if lab else "")
            bumps.append(
                f'<button type="button" id="{ident}" class="secondary" data-action="{act}"'
                f'{"" if sb["points"] >= cost else " disabled"}>{_escape(name)}: {where} (+{amount:g}, {cost} point'
                f'{"" if cost == 1 else "s"})</button>'
            )
    return (
        '<div class="desk-card desk-director"><p class="meter-label">Director sandbox</p>'
        '<p class="comparison-message">You direct the background; three AI stewards run Regions A to C. Spend Director points on '
        'bumps and try to tip the regions into the critical tier, then press Advance Round. Nothing here is saved or scored, '
        'and your real game is untouched.</p>'
        f'<p class="meter-label">Steward skill</p><div class="policy-stance-buttons" role="group" aria-label="Steward skill">{skills}</div>'
        f'<p class="comparison-message">{_escape(blurb)}</p>'
        f'<p class="comparison-message" role="status">{_escape(status_text())}</p>'
        f'<div class="policy-stance-buttons" role="group" aria-label="Bumps">{"".join(bumps)}</div>'
        '<div class="policy-stance-buttons"><button type="button" id="director-restart" class="secondary" '
        'data-action="director:restart">Restart the sandbox game</button></div></div>'
    )


def setup_note_html():
    note = SANDBOX_NOTE if directing() else "A friend's run is on the board, so the run settings are paused. Nothing here is saved."
    return f'<div class="setup-block"><p class="comparison-message">{_escape(note)}</p></div>'
