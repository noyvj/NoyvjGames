"""R4-DR / R4-PD panels that sit around the region: the arrival shape picker (DR-6). Pure display plus the actions
their buttons (data-act) run; drift_extras.handle_action() dispatches to them."""

from js import document

from drift_assist import tag_opt_in_run
from drift_civics import (
    ARRIVAL_SHAPES, GOALS, PARTNERS, check_goals, end_partner, open_goals, set_shape, sign_partner,
)
from drift_model_region import region
from drift_rules import (
    CAPACITY_LABEL, CAPACITY_PER_INVESTMENT, CAPACITY_TYPES, INVEST_COST, POLICY_BASE_COST, STRAIN_LEVEL_THRESHOLDS,
    THRIVING_WELLBEING_SCORE,
)


def shape_picker_html():
    """Buttons before round 1; afterwards one line naming the pattern, only when it is not the usual one."""
    chosen = region.civics["shape"]
    if not region.can_set_start():
        if chosen == "steady":
            return ""
        return f'<p class="comparison-message">Arrival shape: {ARRIVAL_SHAPES[chosen]["label"]}. {ARRIVAL_SHAPES[chosen]["blurb"]}</p>'
    buttons = "".join(
        f'<button type="button" class="secondary chip{" active" if key == chosen else ""}" data-act="shape:{key}" '
        f'aria-pressed="{"true" if key == chosen else "false"}">{spec["label"]}</button>'
        for key, spec in ARRIVAL_SHAPES.items()
    )
    note = "" if chosen == "steady" else " This shape keeps no personal or tier bests; achievements still count."
    return (
        '<p class="meter-label">Arrival shape (choose before round 1)</p>'
        f'<div class="settings-control-group" role="group" aria-label="Arrival shape">{buttons}</div>'
        f'<p class="comparison-message">{ARRIVAL_SHAPES[chosen]["blurb"]}{note}</p>'
    )


def shape_action(shape):
    if not set_shape(region, shape):
        return ""
    return f'Arrival shape: {ARRIVAL_SHAPES[shape]["label"]}. {ARRIVAL_SHAPES[shape]["blurb"]}'


# ---- DR-2: four short voices about the round just played. Groups, never named people. ----
def last_round_focus():
    """The capacity type the last resolved round spent most on, or "" when nothing was bought."""
    if not region.ledger:
        return ""
    row = region.ledger[-1]
    spent = {key: row.get(key, 0.0) or 0.0 for key in ("housing", "services", "infrastructure")}
    best = max(spent, key=spent.get)
    return best if spent[best] > 0 else ""


def voices():
    """[(who, line)] for the last round, from the region's own numbers only (empty before round 2)."""
    if not region.strain_log:
        return []
    strain = region.strain_fraction()
    critical = strain >= STRAIN_LEVEL_THRESHOLDS[2][0]
    strained = strain >= STRAIN_LEVEL_THRESHOLDS[1][0]
    waiting = region.pending_population()
    focus = last_round_focus()
    shortfall = max(0.0, region.total_arrivals - region.total_capacity() - region.coverage_bonus())

    if focus == "services":
        newcomers = "The new classes and job help are opening doors. More of us can start working."
    elif waiting > 0.3 * max(region.total_arrivals, 1) and focus:
        newcomers = "The new building helps, but the waiting list for classes did not move."
    elif strained:
        newcomers = "Rooms and services are stretched, and some of us are doubling up."
    elif waiting > 0.3 * max(region.total_arrivals, 1):
        newcomers = "We are still waiting for language classes and work access."
    else:
        newcomers = "Classes and work access are reaching people. A life can be built here."

    if critical:
        residents = "Clinics and buses are full. Longtime households feel it every day."
    elif strained:
        residents = "Queues are longer than before. Is the council building enough?"
    elif focus in ("housing", "infrastructure"):
        residents = "The building work is visible, and things on our streets run as usual."
    else:
        residents = "Things run as usual, and the region still feels like home."

    if region.integrated_population >= 20:
        business = "We can hire again: integrated people are working here."
    elif region.funds < 60:
        business = "The region has little to spare, so new contracts are slow."
    else:
        business = "We would hire more people once they can finish their language and credential steps."

    if shortfall > 0:
        staff = f"We are about {shortfall:.0f} places short, and that work lands on our desks."
    elif focus:
        staff = "This round's plan gave us room to keep up with caseloads."
    else:
        staff = "Caseloads are manageable, but nothing new was funded this round."
    return [("Newcomers", newcomers), ("Long-time residents", residents),
            ("Local business owners", business), ("City staff", staff)]


def voices_html():
    return "".join(f'<p class="voice-line"><strong>{who}:</strong> {line}</p>' for who, line in voices())


# ---- DR-3: community partners ----
def partners_html():
    rows = ['<p class="comparison-message">Local groups offer help for a favour. Signing one up tags the run like '
            "Planner assist: it will not update personal or tier bests. Achievements still count.</p>"]
    for partner_id, partner in PARTNERS.items():
        signed = partner_id in region.civics["partners"]
        short = region.funds < partner.get("cost", 0.0)
        act = "end" if signed else "sign"
        label = "End partnership" if signed else "Sign up"
        rows.append(
            f'<div class="extras-row"><strong>{partner["label"]}{" (partner)" if signed else ""}</strong>'
            f'<p class="comparison-message">Offers: {partner["offer"]}. In return: {partner["price"]}.</p>'
            f'<button type="button" class="secondary" data-act="partner:{act}:{partner_id}"'
            f'{" disabled" if short and not signed else ""}>{label}</button></div>'
        )
    return "".join(rows)


def partner_action(arg):
    action, _, partner_id = arg.partition(":")
    if action == "sign" and sign_partner(region, partner_id):
        tag_opt_in_run()
        return f'{PARTNERS[partner_id]["label"]} is now a partner: {PARTNERS[partner_id]["offer"]}.'
    if action == "end" and end_partner(region, partner_id):
        return f'The partnership with the {PARTNERS[partner_id]["label"].lower()} has ended.'
    return ""


# ---- DR-4: who is left behind: the wellbeing scores split by group ----
def group_scores():
    """[(group, 0-100 score, what it is made of)]. Each is a plain mix of the game's own numbers, not a survey."""
    service, economy, cohesion = region.service_quality(), region.economic_health(), region.social_cohesion()
    return [
        ("Newcomers", (service + cohesion) / 2, "service quality and social cohesion"),
        ("Long-time residents", (service + economy) / 2, "service quality and economic health"),
        ("Local business owners", (economy + cohesion) / 2, "economic health and social cohesion"),
        ("City staff", (1 - region.strain_fraction()) * 100, "how much of everyone's need is covered today"),
    ]


def worst_group_line(rows):
    lowest = min(score for _name, score, _made in rows)
    names = [name for name, score, _made in rows if score - lowest < 0.5]
    if len(names) == len(rows):
        return "Every group came out about the same."
    who = " and ".join(names)
    if lowest >= THRIVING_WELLBEING_SCORE:
        return f"No group was left far behind. The lowest was {who}, at {lowest:.0f}."
    return f"Left furthest behind: {who}, at {lowest:.0f} of 100."


def groups_html():
    if not region.strain_log:
        return ""
    rows = group_scores()
    body = "".join(
        f'<tr><th scope="row">{name}</th><td>{score:.0f}</td><td>{made}</td></tr>' for name, score, made in rows
    )
    return (
        '<p class="meter-label">Who is left behind</p>'
        f'<p class="comparison-message">{worst_group_line(rows)}</p>'
        '<table class="group-table" aria-label="Wellbeing by group"><thead><tr><th scope="col">Group</th>'
        f'<th scope="col">Of 100</th><th scope="col">Made of</th></tr></thead><tbody>{body}</tbody></table>'
    )


# ---- DR-8: what the same money could have bought instead ----
SPEND_NAMES = {
    "housing": "Housing", "services": "Integration Services", "infrastructure": "Infrastructure",
    "policy": "a policy level", "realloc": "moving capacity", "community": "Community Spaces",
}


def opportunity_text():
    """One plain sentence about the latest purchase of this round, or ""."""
    if region.last_spend is None:
        return ""
    key, amount = region.last_spend
    options = []
    for capacity_type in CAPACITY_TYPES:
        count = int(amount // INVEST_COST[capacity_type])
        if capacity_type != key and count:
            built = count * CAPACITY_PER_INVESTMENT[capacity_type]
            options.append(f"{count} {CAPACITY_LABEL[capacity_type]} (+{built:.0f} capacity)")
    if key != "policy" and amount >= POLICY_BASE_COST:
        options.append("a level of one policy")
    spent = f"The {amount:.0f} funds just spent on {SPEND_NAMES[key]}"
    if not options:
        return f"{spent} could not have paid for any capacity on its own."
    listed = options[0] if len(options) == 1 else f"{', '.join(options[:-1])} or {options[-1]}"
    return f"{spent} could instead have bought {listed}."


# ---- PD-2: three goals ----
def goals_html():
    check_goals(region)
    rows = "".join(
        f'<li>{label} <span class="goal-progress">{so_far:.0f} of {target:.0f}</span></li>' if target > 1
        else f'<li>{label} <span class="goal-progress">not yet</span></li>'
        for label, so_far, target in open_goals(region)
    )
    done = len(region.civics["goals_done"])
    count = f'<p class="gauge-reference-note">{done} of {len(GOALS)} goals met. Any order.</p>'
    if not rows:
        return f'<p class="comparison-message">Every goal is met.</p>{count}'
    return f'<ul class="goal-list">{rows}</ul>{count}'


def _fill(element_id, html):
    element = document.getElementById(element_id)
    element.innerHTML = html
    element.hidden = not html


def render_community():
    _fill("shape-picker", shape_picker_html())
    document.getElementById("partners-body").innerHTML = partners_html()
    groups = groups_html()
    _fill("coda-groups", groups)
    _fill("report-groups", groups)
    document.getElementById("goals-body").innerHTML = goals_html()
    line = document.getElementById("opportunity-line")
    line.innerText = opportunity_text()
    line.hidden = line.innerText == ""
    spoken = voices_html()
    document.getElementById("voices-body").innerHTML = spoken
    document.getElementById("voices-box").hidden = not spoken
