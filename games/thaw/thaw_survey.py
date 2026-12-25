"""GG-6: survey mode. Optional (off by default), chosen before round 1. Each managed region sits on hidden permafrost of a fixed
carbon density (thaw_rules.SURVEY_TIERS): a richer region tips harder (its methane feedback is multiplied) but pays more
(its Output income is multiplied). The tiers are fixed by a map number, never random; Region D mirrors Region A's ground so
the no-action comparison stays honest. Paying for a survey reveals one region's tier, and a free hint names a region that is
not the richest. A run that uses it is unranked. With the mode off every region's density and income factor are exactly 1.0,
so no number of the game changes (tests/test_golden_core_numbers.py and tests/test_survey_mode.py)."""

import thaw_runstate as runstate
from thaw_bridge import _escape
from thaw_model import region, region_b, region_c, region_d
from thaw_rules import SURVEY_COST, SURVEY_MAPS, SURVEY_TIERS
from thaw_sciencelog import _log_action

_REGIONS = {"A": region, "B": region_b, "C": region_c}


def new_survey(on=False, seed=0):
    return {"on": bool(on), "seed": int(seed), "revealed": []}


def tier_index(label, seed=None):
    """0 lean, 1 middling, 2 rich for one managed region on the chosen map."""
    s = runstate.survey["seed"] if seed is None else seed
    return SURVEY_MAPS[s % len(SURVEY_MAPS)]["ABC".index(label)]


def tier(label, seed=None):
    return SURVEY_TIERS[tier_index(label, seed)]


def apply_ground():
    """Writes each region's density and income factor from the survey state (1.0 and 1.0 when the mode is off)."""
    on = runstate.survey["on"]
    for label, r in _REGIONS.items():
        _key, _name, density, income = tier(label) if on else ("", "", 1.0, 1.0)
        r.carbon_density, r.income_factor = density, income
    region_d.carbon_density, region_d.income_factor = region.carbon_density, region.income_factor


def _can_toggle():
    return not runstate.run_over and all(r.round_number == 1 for r in (region, region_b, region_c, region_d))


def can_toggle_survey():
    return _can_toggle()


def set_survey(on):
    if not _can_toggle():
        return False
    runstate.survey = new_survey(on, runstate.survey["seed"] if on else 0)
    apply_ground()
    return True


def next_map():
    """Cycles the map (which region holds which ground) before round 1 while the mode is on."""
    if not runstate.survey["on"] or not _can_toggle():
        return False
    runstate.survey = new_survey(True, (runstate.survey["seed"] + 1) % len(SURVEY_MAPS))
    apply_ground()
    return True


def not_richest_hint():
    """A free, true hint: one region that is NOT the richest ground."""
    lean = next(label for label in "ABC" if tier_index(label) == 0)
    return f"Hint: Region {lean} is not the richest ground."


def can_survey(label):
    s = runstate.survey
    return s["on"] and not runstate.run_over and label in _REGIONS and label not in s["revealed"] and _REGIONS[label].funds >= SURVEY_COST


def survey_region(label):
    """Pays SURVEY_COST from that region's funds and reveals its ground. Returns True when it took."""
    if not can_survey(label):
        return False
    _REGIONS[label].funds -= SURVEY_COST
    runstate.survey["revealed"].append(label)
    _key, name, density, income = tier(label)
    _log_action(label, f"a survey found {name.lower()} ground: methane feedback x{density:g}, Output income x{income:g}.")
    return True


def reveal_text(label):
    _key, name, density, income = tier(label)
    return f"Region {label}: {name.lower()} ground, methane feedback x{density:g}, Output income x{income:g}."


def survey_desk_html():
    s = runstate.survey
    if not s["on"]:
        return ""
    rows = []
    for label in "ABC":
        if label in s["revealed"]:
            rows.append(f"<li>{_escape(reveal_text(label))}</li>")
        else:
            ok = can_survey(label)
            rows.append(
                f"<li>Region {label}: ground not surveyed. "
                f'<button type="button" id="desk-survey-{label.lower()}" class="secondary" data-action="survey:{label}"'
                f'{"" if ok else " disabled"}>Survey Region {label} ({SURVEY_COST:.0f} funds)</button></li>'
            )
    return (
        '<div class="desk-card desk-survey"><p class="meter-label">Survey office</p>'
        '<p class="comparison-message">Each region sits on lean, middling or rich permafrost: one of each. Richer ground '
        'tips harder but pays more. A survey costs funds from that region and shows its ground for good.</p>'
        f'<p class="comparison-message">{_escape(not_richest_hint())}</p><ul class="setup-list">{"".join(rows)}</ul></div>'
    )


def survey_setup_text():
    s = runstate.survey
    if not s["on"]:
        return (
            "Off. Switch it on before round 1 to give each region hidden ground: lean, middling or rich permafrost (one of each). "
            "Richer ground makes methane feedback hit harder but pays more Output income. A survey costs "
            f"{SURVEY_COST:.0f} funds from a region and shows its ground. Fixed by the map number, never random. It makes the run unranked."
        )
    seen = len(s["revealed"])
    return f"On: map {s['seed'] + 1} of {len(SURVEY_MAPS)}. Surveyed: {seen} of 3 regions. {not_richest_hint()}"


def survey_setup_html():
    on = runstate.survey["on"]
    locked = not _can_toggle()
    lock = " (Locked once the first round has been played.)" if locked else ""
    map_button = (
        f'<button type="button" id="setup-survey-map" class="secondary" data-action="survey-map"{" disabled" if locked else ""}>'
        f"Next map ({runstate.survey['seed'] + 1} of {len(SURVEY_MAPS)})</button>" if on else ""
    )
    return (
        '<p class="meter-label">Survey mode (optional)</p>'
        f'<div class="policy-stance-buttons"><button type="button" id="setup-survey-toggle" class="secondary" data-action="survey-toggle" '
        f'aria-pressed="{"true" if on else "false"}"{" disabled" if locked else ""}>Survey mode: {"on" if on else "off"}</button>{map_button}</div>'
        f'<p class="comparison-message">{_escape(survey_setup_text())}{lock}</p>'
    )


def handle_action(action):
    kind, _, value = str(action).partition(":")
    if kind == "survey-toggle":
        return set_survey(not runstate.survey["on"])
    if kind == "survey-map":
        return next_map()
    if kind == "survey":
        return survey_region(value)
    return False


def _int(value, low, high):
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def clean_survey(raw):
    if not isinstance(raw, dict) or raw.get("on") is not True or not _int(raw.get("seed", 0), 0, len(SURVEY_MAPS) - 1):
        return None
    revealed = raw.get("revealed", [])
    if not isinstance(revealed, list) or any(not isinstance(x, str) or x not in _REGIONS for x in revealed) or len(set(revealed)) != len(revealed):
        return None
    return {"on": True, "seed": raw.get("seed", 0), "revealed": [x for x in "ABC" if x in revealed]}


def export_survey_state(state):
    s = runstate.survey
    if s["on"]:
        state["survey"] = {"on": True, "seed": s["seed"], "revealed": list(s["revealed"])}


def import_survey_state(data, problems):
    clean = clean_survey(data.get("survey"))
    runstate.survey = clean or new_survey()
    if "survey" in data and clean is None:
        problems.append("survey mode")
    apply_ground()


def ground_note(label):
    """For the region readouts: what is known about a region's ground ('' outside survey mode)."""
    if not runstate.survey["on"]:
        return ""
    return reveal_text(label) if label in runstate.survey["revealed"] else f"Region {label}: ground not surveyed."
