"""The Run options panel: reads its controls into a new run and keeps them in step with the live run (GE-24 starting twists)."""

from js import document

import aftermath_runstate as runstate
from aftermath_boss import BOSS_NAME, boss_intro_text
from aftermath_citizens import CITIZEN_MAX, CITIZENS, offer_text
from aftermath_mutation import MUTATIONS, mutation_for_date, mutation_text, today_utc
from aftermath_custom import CUSTOM_SLIDERS, clean_tuning, cycled, knowledge_multiplier, standard_tuning, tuning_text
from aftermath_gauntletui import build_gauntlet_list, render_gauntlet_list
from aftermath_persist import _el, run_log_history
from aftermath_rules import DEFAULT_SCENARIO, SCENARIOS
from aftermath_variants import (
    CURSE_TIERS, CURSES, DEFAULT_TWIST, INSIGHT_BONUS_KNOWLEDGE, INSIGHT_PERCENT, OMENS, SURPRISE_TWIST, TWISTS,
    curse_multiplier, curse_tier, insights_in_run, omens_in_run, resolve_twist_choice, twist_for_run_number, twist_text,
)


TWIST_CHOICES = [(key, twist["label"]) for key, twist in TWISTS.items()] + [(SURPRISE_TWIST, "Surprise me (fixed by the run number)")]
CURSE_IDS = {key: f"curse-{key}-toggle" for key in CURSES}
SLIDER_IDS = {key: f"custom-{key}-slider" for key in CUSTOM_SLIDERS}
RUN_OPTION_IDS = (
    ("twist-select", "omens-toggle", "insight-toggle", "boss-toggle", "districts-toggle", "fog-toggle", "custom-toggle")
    + tuple(SLIDER_IDS.values()) + tuple(CURSE_IDS.values()) + tuple(f"citizen-{key}-toggle" for key in CITIZENS) + ("mutation-toggle",)
)  # the controls whose change event applies the options (game.py wires them)
INTRO = (
    "Optional ways to start a run. Pick them before your first event; a run under way keeps what it began with. "
    "Nothing here is required for anything in the game, and none of it is left to chance."
)


def _make(tag, element_id=None, class_name="", text=""):
    element = document.createElement(tag)
    if element_id:
        element.id = element_id
    if class_name:
        element.className = class_name
    if text:
        element.innerText = text
    return element


def _check_row(body, element_id, text):
    row = _make("label", None, "run-option-check")
    box = _make("input", element_id)
    box.setAttribute("type", "checkbox")
    row.appendChild(box)
    row.appendChild(_make("span", None, "", text))
    body.appendChild(row)
    return box


def _select_row(body, element_id, label, choices):
    row = _make("label", None, "run-option-label", label)
    row.setAttribute("for", element_id)
    select = _make("select", element_id, "preset-select")
    select.setAttribute("aria-label", label)
    for value, text in choices:
        option = _make("option", None, "", text)
        option.setAttribute("value", value)
        select.appendChild(option)
    row.appendChild(select)
    body.appendChild(row)
    return select


def build_run_options():
    """Builds the panel's controls once (the page holds only the empty panel). Safe to call twice."""
    body = _el("run-options-body")
    if body is None:
        return
    body.innerHTML = ""
    body.appendChild(_make("p", None, "progress-code-label", INTRO))
    select = _select_row(body, "twist-select", "Starting twist", TWIST_CHOICES)
    select.value = DEFAULT_TWIST
    blurb = _make("p", "twist-blurb", "comparison-message")
    blurb.setAttribute("aria-live", "polite")
    body.appendChild(blurb)
    _check_row(body, "omens-toggle", "Lucky breaks and dark omens (about 1 event in 20 is eased or sharpened)")
    body.appendChild(_make("p", "omens-blurb", "comparison-message"))
    _check_row(body, "insight-toggle", f"Critical insights (a flawless defence at about {INSIGHT_PERCENT}% of events earns double knowledge)")
    body.appendChild(_make("p", "insight-blurb", "comparison-message"))
    _check_row(body, "boss-toggle", f"{BOSS_NAME} boss (an extra last event: a storm, then an infrastructure failure)")  # GE-4
    body.appendChild(_make("p", "boss-blurb", "comparison-message"))
    _check_row(body, "districts-toggle", "Settlement districts (place every unit in one of nine districts; each event hits three of them)")  # GE-8
    body.appendChild(_make("p", "districts-blurb", "comparison-message"))
    _check_row(body, "fog-toggle", "Fog of war, hard mode (events stay hidden until they arrive, or until your skills see them)")  # FY-34
    body.appendChild(_make("p", "fog-blurb", "comparison-message"))
    _build_custom_rules(body)  # E-6
    _build_mutation(body)  # GE-19
    _build_citizens(body)  # GE-9
    group = _make("fieldset", "curses-group", "run-option-group")
    group.appendChild(_make("legend", None, "", "Cursed seasons (optional, up to three)"))
    for key, curse in CURSES.items():
        _check_row(group, CURSE_IDS[key], f"{curse['label']}: {curse['blurb']}")
    group.appendChild(_make("p", "curses-blurb", "comparison-message"))
    body.appendChild(group)
    status = _make("p", "run-options-status", "comparison-message")
    status.setAttribute("role", "status")
    body.appendChild(status)
    build_gauntlet_list(body)  # GE-11


def _build_mutation(body):
    """GE-19: one tick-box; unticked is a normal run."""
    group = _make("fieldset", "mutation-group", "run-option-group")
    group.appendChild(_make("legend", None, "", "Mutation of the Day (optional daily scenario)"))
    row = _make("label", None, "run-option-check")
    box = _make("input", "mutation-toggle")
    box.setAttribute("type", "checkbox")
    row.appendChild(box)
    row.appendChild(_make("span", "mutation-label", "", "Play today's mutation"))
    group.appendChild(row)
    group.appendChild(_make("p", "mutation-blurb", "comparison-message"))
    body.appendChild(group)


def _render_mutation(editable):
    run = runstate.run
    box = _el("mutation-toggle")
    if box is None:
        return
    free = run.can_change_options() and not run.normalised
    classic = run.scenario == DEFAULT_SCENARIO and not run.custom_events
    if free and run.mutation:
        box.checked = True
    box.disabled = not editable or not classic
    shown = run.mutation if (run.mutation and not run.is_complete()) else mutation_for_date(today_utc())
    _el("mutation-label").innerText = f"Play today's mutation, {mutation_text(shown)}"
    if run.mutation:
        blurb = "On. This run is kept off records, ghosts, run codes and the leaderboard."
    elif not classic:
        blurb = "Played on the Classic mix only: choose it above to take today's mutation."
    else:
        blurb = "Off: a normal run. The mutation changes at midnight UTC and is the same for everyone that day."
    _el("mutation-blurb").innerText = blurb


def _build_citizens(body):
    """GE-9: the shown pool; nothing is drawn or hidden."""
    group = _make("fieldset", "citizens-group", "run-option-group")
    group.appendChild(_make("legend", None, "", f"Citizens (optional, choose up to {CITIZEN_MAX})"))
    records = runstate.meta.get("citizens", {})
    for key in CITIZENS:
        row = _make("label", None, "run-option-check")
        box = _make("input", f"citizen-{key}-toggle")
        box.setAttribute("type", "checkbox")
        row.appendChild(box)
        row.appendChild(_make("span", f"citizen-{key}-text", "", offer_text(key, records)))
        group.appendChild(row)
    group.appendChild(_make("p", "citizens-blurb", "comparison-message"))
    body.appendChild(group)


def chosen_citizens():
    return [key for key in CITIZENS if _checked(f"citizen-{key}-toggle")]


def _render_citizens(editable):
    run = runstate.run
    records = runstate.meta.get("citizens", {})
    boxes = {key: _el(f"citizen-{key}-toggle") for key in CITIZENS}
    if None in boxes.values():
        return
    if run.can_change_options() and not run.normalised:
        for key, box in boxes.items():
            box.checked = key in run.citizens
    picked = sum(1 for box in boxes.values() if box.checked)
    for key, box in boxes.items():
        box.disabled = not editable or (picked >= CITIZEN_MAX and not box.checked)
        _el(f"citizen-{key}-text").innerText = offer_text(key, records)
    wages = f" Wages paid this run: {run.citizen_wages} resources." if run.citizens and run.citizen_wages else ""
    _el("citizens-blurb").innerText = (
        f"{picked} of {CITIZEN_MAX} chosen. After each event of their kind they earn a deed or take a setback; "
        "nobody is ever lost, and the record stays with the settlement. A run with citizens is kept off records, ghosts, "
        "run codes and the leaderboard." + wages
    )


def _build_custom_rules(body):
    """E-6: the opt-in sliders, their readouts and the difficulty line."""
    group = _make("fieldset", "custom-group", "run-option-group")
    group.appendChild(_make("legend", None, "", "Custom rules (optional)"))
    _check_row(group, "custom-toggle", "Set my own event count, starting resources, damage and growth income")
    for key, (label, low, high, step, standard) in CUSTOM_SLIDERS.items():
        row = _make("label", None, "custom-rules-row")
        row.setAttribute("for", SLIDER_IDS[key])
        row.appendChild(_make("span", None, "custom-rules-name", label))
        slider = _make("input", SLIDER_IDS[key])
        for name, value in (("type", "range"), ("min", low), ("max", high), ("step", step), ("aria-label", label)):
            slider.setAttribute(name, str(value))
        slider.value = str(standard if standard is not None else len(SCENARIOS[DEFAULT_SCENARIO]["schedule"]))
        row.appendChild(slider)
        row.appendChild(_make("span", f"custom-{key}-value", "custom-rules-value", slider.value))
        group.appendChild(row)
    blurb = _make("p", "custom-blurb", "comparison-message")
    blurb.setAttribute("aria-live", "polite")
    group.appendChild(blurb)
    body.appendChild(group)


def _scenario_length():
    run = runstate.run
    return len(SCENARIOS[run.scenario]["schedule"]) * (2 if run.extended else 1)


def _slider_values():
    """What the sliders say, as whole numbers (the standard value for anything unreadable)."""
    standard = standard_tuning(_scenario_length())
    out = {}
    for key, element_id in SLIDER_IDS.items():
        try:
            out[key] = int(float(_value(element_id)))
        except ValueError:
            out[key] = standard[key]
    return out


def chosen_tuning():
    """The custom settings the controls ask for, or None (box off, or nothing changed)."""
    return clean_tuning(_slider_values(), _scenario_length()) if _checked("custom-toggle") else None


CUSTOM_OFF_TEXT = "Off. The run uses the standard numbers."
CUSTOM_SAME_TEXT = "Standard settings: nothing changes until a slider moves."


def custom_line(tuning, events):
    """E-6: the settings, the difficulty multiplier and what being custom costs, in words."""
    return (
        f"Custom run: {tuning_text(tuning)}. Difficulty \u00d7{knowledge_multiplier(events, tuning):g} on knowledge "
        "(a standard run is \u00d71; it compares what a plain growth-first line ends with). Tagged custom in Past Runs and "
        "kept off records, ghosts, run codes and the leaderboard."
        + (" Easier than standard, so it earns no achievement from its numbers." if knowledge_multiplier(events, tuning) < 1 else "")
    )


def _render_custom_rules(editable):
    run = runstate.run
    box = _el("custom-toggle")
    if box is None:
        return
    free = run.can_change_options() and not run.normalised
    if free and run.tuning:
        box.checked = True
    elif free and box.checked and chosen_tuning() is not None:  # e.g. a standard save was loaded over the sliders
        box.checked = False
    box.disabled = not editable or bool(run.custom_events)
    shown = run.tuning if (run.tuning and (free or not editable)) else None
    standard = standard_tuning(_scenario_length())
    for key, element_id in SLIDER_IDS.items():
        slider = _el(element_id)
        if shown:
            slider.value = str(shown[key])
        elif not box.checked:
            slider.value = str(standard[key])
        slider.disabled = not (editable and box.checked) or bool(run.custom_events)
        _el(f"custom-{key}-value").innerText = str(slider.value)
    tuning = run.tuning if not editable else chosen_tuning()
    blurb = _el("custom-blurb")
    if run.custom_events:
        blurb.innerText = "A built schedule keeps the standard numbers."
    elif tuning:
        schedule = SCENARIOS[run.scenario]["schedule"] * (2 if run.extended else 1)
        blurb.innerText = custom_line(tuning, cycled(schedule, tuning["events"]))
    else:
        blurb.innerText = CUSTOM_SAME_TEXT if editable and box.checked else CUSTOM_OFF_TEXT


def _value(element_id, default=""):
    element = _el(element_id)
    value = getattr(element, "value", "") if element is not None else ""
    return value if isinstance(value, str) and value else default


def _checked(element_id):
    element = _el(element_id)
    return bool(getattr(element, "checked", False)) if element is not None else False


def next_run_number():
    """The number the next run will have: the live run's own while it is still untouched, else the one after."""
    run = runstate.run
    if run.can_change_options():
        return run.run_number
    return max(run.run_number, runstate.highest_awarded_run) + 1


def apply_run_options(run):
    """Reads the page's option controls into `run`, a run that was just created or is still untouched. A friend's
    challenge run ignores them all (it has the same numbers for everyone)."""
    if run.normalised:
        return
    run.set_twist(resolve_twist_choice(_value("twist-select", DEFAULT_TWIST), run.run_number))
    run.set_omens(_checked("omens-toggle"))  # GE-27
    run.set_insight(_checked("insight-toggle"))  # GE-28
    run.set_tuning(chosen_tuning())  # E-6: before the boss, whose phases go after the schedule this builds
    run.set_mutation(mutation_for_date(today_utc()) if _checked("mutation-toggle") else "")  # GE-19
    run.set_citizens(chosen_citizens())  # GE-9: after the sliders, which set the purse the wages come from
    run.set_boss(_checked("boss-toggle"))  # GE-4
    run.set_fog(_checked("fog-toggle"))  # FY-34
    run.set_districts(_checked("districts-toggle"))  # GE-8: last, so the starting units a twist adds are laid out too
    run.set_curses([key for key, element_id in CURSE_IDS.items() if _checked(element_id)])  # GE-7


def options_editable():
    """True while the controls mean something: before a run's first action, or between runs (for the next one)."""
    run = runstate.run
    return (run.can_change_options() or run.is_complete()) and not (run.normalised and not run.is_complete())


def _twist_line():
    run = runstate.run
    if options_editable():
        choice = _value("twist-select", DEFAULT_TWIST)
        if choice == SURPRISE_TWIST:
            key = twist_for_run_number(next_run_number())
            return f"Surprise me: run {next_run_number()} gets {twist_text(key)}"
        return twist_text(resolve_twist_choice(choice, next_run_number()))
    return f"This run began with {twist_text(run.twist)}" if run.twist != DEFAULT_TWIST else "This run began with no twist."


FOG_ON_TEXT = (
    "On: events still to come are hidden until they arrive. A hidden event has no forecast, damage estimate, insurance "
    "or bet (they are priced from the forecast). Early Warning Systems shows the next event and Mutual Aid Network two "
    "more. Damage and payout are unchanged."
)
FOG_OFF_TEXT = "Off. When on, you invest without knowing what comes next, unless your skills see it. Emergency actions still work."
FOG_HIDDEN_LINE = "On. Which events carry one is hidden by the fog."


def omens_line(run_number, event_count, on):
    """GE-27: what the omens option means for a run: the exact events that carry one, readable beforehand."""
    if not on:
        return ("Off. When on, a fixed 1 event in 20 or so is eased (lucky break, \u00d70.7 severity) or sharpened "
                "(dark omen, \u00d71.3), decided by the run number alone and shown before it comes.")
    found = omens_in_run(run_number, event_count)
    if run_number <= 1:
        return "On, but run 1 is the fixed baseline and never has an omen."
    if not found:
        return f"On. Run {run_number} has no lucky break or dark omen."
    return f"On. Run {run_number}: " + "; ".join(f"event {n} is a {OMENS[o]['label'].lower()} (\u00d7{OMENS[o]['factor']:g})" for n, o in found) + "."


def insight_line(run_number, event_count, on):
    """GE-28: which events are insight events, readable before the run (a flawless defence there earns double)."""
    if not on:
        return "Off. When on, a flawless defence at some events earns double knowledge (+2 instead of +1); which events is fixed by the run number and shown before each one."
    found = insights_in_run(run_number, event_count)
    if not found:
        return f"On. Run {run_number} has no insight events, so every flawless defence earns the usual +1."
    where = ", ".join(str(n) for n in found)
    return f"On. Run {run_number}: events {where} are insight events (a flawless defence there earns +{1 + INSIGHT_BONUS_KNOWLEDGE})."


def best_curse_tier():
    """GE-7: the highest tier of cursed season finished so far, from the saved run log ('' when none)."""
    best = 0
    for entry in run_log_history:
        curses = entry.get("curses") if isinstance(entry, dict) else None
        if isinstance(curses, list):
            best = max(best, len([c for c in curses if c in CURSES]))
    return CURSE_TIERS.get(best, "")


def curses_line(chosen):
    """GE-7: what the chosen curses are worth, and the tier, in words (the checkboxes carry the details)."""
    best = best_curse_tier()
    record = f" Your best so far: {best}." if best else ""
    if not chosen:
        return "None taken: knowledge is paid out as usual. Each curse taken raises it (one \u00d71.25, two \u00d71.5, three \u00d72)." + record
    return f"{curse_tier(chosen)}: {len(chosen)} curse{'s' if len(chosen) != 1 else ''}, knowledge \u00d7{curse_multiplier(chosen):g}." + record


def render_run_options():
    """Keeps the Run options controls in step with the live run: locked once the run is under way."""
    run = runstate.run
    select = _el("twist-select")
    if select is None:
        return
    render_gauntlet_list()  # GE-11
    if run.can_change_options() and not run.normalised:
        if not (select.value == SURPRISE_TWIST and run.twist == twist_for_run_number(run.run_number)):
            select.value = run.twist
    omens_box = _el("omens-toggle")
    if omens_box is not None and run.can_change_options() and not run.normalised:
        omens_box.checked = run.omens
    editable = options_editable()
    select.disabled = not editable
    if omens_box is not None:
        omens_box.disabled = not editable
    insight_box = _el("insight-toggle")
    if insight_box is not None:
        if run.can_change_options() and not run.normalised:
            insight_box.checked = run.insight
        insight_box.disabled = not editable
    insight_blurb = _el("insight-blurb")
    if insight_blurb is not None:
        insight_number = run.run_number if not editable else next_run_number()
        insight_blurb.innerText = insight_line(insight_number, len(run.schedule), run.insight if not editable else _checked("insight-toggle"))
    _render_custom_rules(editable)  # E-6
    _render_mutation(editable)  # GE-19
    _render_citizens(editable)  # GE-9
    boss_box = _el("boss-toggle")  # GE-4
    if boss_box is not None:
        if run.can_change_options() and not run.normalised:
            boss_box.checked = run.boss
        boss_box.disabled = not editable or bool(run.custom_events)
    districts_box = _el("districts-toggle")  # GE-8
    if districts_box is not None:
        if run.can_change_options() and not run.normalised:
            districts_box.checked = run.layout is not None
        districts_box.disabled = not editable
    districts_blurb = _el("districts-blurb")
    if districts_blurb is not None:
        districts_blurb.innerText = (
            "On: your units are placed in a 3x3 grid of districts. Each event hits three named districts (shown before it comes) "
            "and shares its damage between them; resilience in a hit district shields it twice as well as the classic 5% a unit, "
            "and growth in a hit district pays half. The run is kept off records, ghosts and run codes."
            if (run.layout is not None if not editable else _checked("districts-toggle")) else
            "Off. When on, you decide WHERE each unit goes. Fixed by event type, never a roll."
        )
    boss_blurb = _el("boss-blurb")
    if boss_blurb is not None:
        boss_blurb.innerText = boss_intro_text() if (run.boss if not editable else _checked("boss-toggle")) else (
            f"Off. When on, the run ends with a two-phase {BOSS_NAME} (a storm, then an infrastructure failure). "
            "The hint says what it needs; it never takes anything away."
        )
    fog_box = _el("fog-toggle")  # FY-34
    if fog_box is not None:
        if run.can_change_options() and not run.normalised:
            fog_box.checked = run.fog
        fog_box.disabled = not editable
    fog_on = run.fog if not editable else _checked("fog-toggle")
    fog_blurb = _el("fog-blurb")
    if fog_blurb is not None:
        fog_blurb.innerText = FOG_ON_TEXT if fog_on else FOG_OFF_TEXT
    for key, element_id in CURSE_IDS.items():  # GE-7
        box = _el(element_id)
        if box is not None:
            if run.can_change_options() and not run.normalised:
                box.checked = key in run.curses
            box.disabled = not editable
    curses_blurb = _el("curses-blurb")
    if curses_blurb is not None:
        chosen = [key for key, element_id in CURSE_IDS.items() if _checked(element_id)] if editable else list(run.curses)
        curses_blurb.innerText = curses_line(chosen)
    omens_blurb = _el("omens-blurb")
    if omens_blurb is not None:
        number = next_run_number()
        on = run.omens if not editable else _checked("omens-toggle")
        if not editable:
            number = run.run_number
        omens_blurb.innerText = FOG_HIDDEN_LINE if on and fog_on else omens_line(number, len(run.schedule), on)
    if fog_on and insight_blurb is not None and (run.insight if not editable else _checked("insight-toggle")):
        insight_blurb.innerText = FOG_HIDDEN_LINE
    blurb = _el("twist-blurb")
    if blurb is not None:
        blurb.innerText = _twist_line()
    status = _el("run-options-status")
    if status is not None:
        parts = ([SCENARIOS[run.scenario]["label"] + " scenario"] if run.scenario != DEFAULT_SCENARIO and not run.custom_events else []) + (["Extended run"] if run.extended else []) + ([TWISTS[run.twist]["label"]] if run.twist != DEFAULT_TWIST else []) + (["Lucky breaks and dark omens"] if run.omens else []) + (["Critical insights"] if run.insight else []) + ([BOSS_NAME + " boss"] if run.boss else []) + (["Fog of war"] if run.fog else []) + (["Settlement districts"] if run.layout is not None else []) + (["Custom rules"] if run.tuning else []) + ([MUTATIONS[run.mutation]["name"]] if run.mutation else []) + [CITIZENS[key]["name"] for key in run.citizens] + [CURSES[key]["label"] + " curse" for key in run.curses]
        status.innerText = (
            "Active in this run: " + ", ".join(parts) + "." if parts else "No modifiers are active in this run."
        )
