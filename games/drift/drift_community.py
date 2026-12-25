"""R4-DR / R4-PD panels that sit around the region: the arrival shape picker (DR-6). Pure display plus the actions
their buttons (data-act) run; drift_extras.handle_action() dispatches to them."""

from html import escape

from js import document

import drift_runstate as runstate
from drift_assist import tag_opt_in_run
from drift_civics import (
    arrival_mix, mix_met_percent, mix_settlers,
    PERMANENT_COST, PERMANENT_ROUNDS, PERMANENT_UNITS, module_upkeep, modules_running,
    ARRIVAL_SHAPES, CHARTER, CHARTER_BY_ID, GOALS, PARTNERS, SISTER_INCOME, SISTER_ROUND, charter_next, charter_rows,
    charter_stretch, check_goals, end_partner, link_sister, open_goals, own_sister_code, set_shape, sign_partner,
    sister_region,
)
from drift_model_region import region
from drift_rules import (
    CAPACITY_LABEL, CAPACITY_PER_INVESTMENT, CAPACITY_TYPES, POLICY_BASE_COST, STRAIN_LEVEL_THRESHOLDS,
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


# ---- DR-1: who is arriving this round ----
def mix_html():
    """The composition bar for the arrivals of this round, what each group needs and, with the optional rule on, how
    much of that has been bought."""
    on = region.civics["mix_on"]
    number, spend = region.round_number, region.round_spend
    mix = arrival_mix(number)
    spoken = ", ".join(f"{label} {share} percent" for _key, label, _need, _words, share in mix)
    bar = "".join(
        f'<span class="mix-seg mix-seg--{key}" style="width:{share}%"></span>' for key, _label, _need, _words, share in mix
    )
    rows = "".join(
        f'<li><span class="mix-key mix-seg--{key}" aria-hidden="true"></span><strong>{label} {share}%</strong>: {words} '
        f'({CAPACITY_LABEL[need]}){" ✓ bought" if on and spend.get(need, 0.0) > 0 else ""}</li>'
        for key, label, need, words, share in mix
    )
    if on:
        settlers = mix_settlers(number, spend, region.arrivals_this_round(), float("inf"))
        status = (
            f"Needs bought for {mix_met_percent(number, spend)}% of this round's arrivals: about {settlers:.0f} will settle "
            f"in when the round ends. Well-matched rounds so far: {region.civics['mix_met']}."
        )
    else:
        status = "Switch on Arrival mix in Optional systems and buying what a group needs helps them settle in at once."
    return (
        f'<div class="mix-bar" role="img" aria-label="Arriving this round: {spoken}">{bar}</div>'
        f'<ul class="mix-list">{rows}</ul><p class="gauge-reference-note">{status}</p>'
    )


# ---- DR-5: modular or permanent homes ----
def homes_html():
    """The permanent-homes button under Housing and what modular units cost to run. Empty while the choice is off and
    nothing from it is standing."""
    mode, waiting = region.civics["homes_mode"], region.civics["building"]
    lines = []
    if mode:
        short = region.funds < PERMANENT_COST
        lines.append(
            f'<button type="button" class="secondary" data-act="home:permanent"{" disabled" if short else ""}>'
            f'Permanent homes ({PERMANENT_COST:.0f})</button>'
            f'<p class="invest-effect">+{PERMANENT_UNITS:.0f} capacity after {PERMANENT_ROUNDS} rounds, then nothing to keep. '
            "After about 6 rounds a permanent home has cost less than a modular one of the same size.</p>"
        )
    if waiting:
        soonest = min(ready for ready, _units in waiting) - region.round_number
        lines.append(
            f'<p class="invest-effect homes-status">🏗️ Permanent homes being built: {sum(u for _r, u in waiting):.0f} capacity, '
            f"the next in {soonest} round{'s' if soonest != 1 else ''}.</p>"
        )
    units = modules_running(region)
    if units:
        lines.append(
            f'<p class="invest-effect homes-status">Modular units standing: {units}, costing {module_upkeep(region):.0f} a round. '
            "Moving their capacity elsewhere ends the cost.</p>"
        )
    return "".join(lines)


def home_action(arg):
    if arg != "permanent" or not region.civics["homes_mode"] or not region.build_permanent():
        return ""
    return (f"Permanent homes started: +{PERMANENT_UNITS:.0f} Housing capacity in {PERMANENT_ROUNDS} rounds. "
            f"Funds {region.funds:.0f}.")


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
        count = int(amount // region.cost_of(capacity_type))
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


# ---- PD-5: the region charter ----
def charter_line():
    """The council's goal for this five-round stretch, how it stands, and the news of a clause just written."""
    written = region.civics["charter"]
    fresh = "New clause written into the charter. " if written and written[-1]["round"] == region.round_number - 1 else ""
    goal = charter_next(region)
    if goal is None:
        return f"{fresh}The council has no more goals: the charter is complete."
    first, last = charter_stretch(region.round_number)
    met, words = goal[3](region, charter_rows(region, region.round_number))
    state = "on track" if met else "not yet"
    return f"{fresh}Council goal, rounds {first} to {last}: {goal[1]}. So far: {words} ({state})."


def charter_html():
    written = region.civics["charter"]
    name = escape(region.region_name) if region.region_name else "this region"
    if not written:
        return (f'<p class="comparison-message">No clauses yet. Each council goal you clear writes one clause of the charter '
                f"of {name}. A missed goal comes round again.</p>")
    clauses = "".join(
        f'<li>{CHARTER_BY_ID[entry["id"]][2]} <span class="goal-progress">(adopted after round {entry["round"]})</span></li>'
        for entry in written
    )
    return f'<h3 class="charter-title">Charter of {name}</h3><ol class="charter-list">{clauses}</ol>'


def render_charter():
    document.getElementById("charter-line").innerText = charter_line()
    document.getElementById("charter-summary").innerText = (
        f"📜 Region charter ({len(region.civics['charter'])} of {len(CHARTER)} clauses)"
    )
    document.getElementById("charter-body").innerHTML = charter_html()


# ---- PD-3: Night watch, a dim screen for the Autopilot. Nothing moves on its own: each press runs the rules once. ----
NIGHT_BUILDINGS = 8
NIGHT_WINDOWS = 6  # windows in each building
NIGHT_PER_WINDOW = 5.0  # capacity behind one lit window


def windows_lit():
    return min(NIGHT_BUILDINGS * NIGHT_WINDOWS, int(region.total_capacity() // NIGHT_PER_WINDOW))


def night_watch_html(already_lit=0):
    """The dim scene: one lit window for every 5 capacity built. Windows beyond `already_lit` fade in one by one."""
    lit = windows_lit()
    buildings = []
    for building in range(NIGHT_BUILDINGS):
        cells = []
        for floor in range(NIGHT_WINDOWS):
            number = floor * NIGHT_BUILDINGS + building  # fill the lowest floor across the town first
            if number >= lit:
                cells.append('<i class="night-window"></i>')
            elif number >= already_lit:
                cells.append(f'<i class="night-window night-window--lit night-window--new" style="animation-delay:{(number - already_lit) * 0.15:.2f}s"></i>')
            else:
                cells.append('<i class="night-window night-window--lit"></i>')
        buildings.append(f'<span class="night-building">{"".join(cells)}</span>')
    rounds = region.autopilot.get("rounds", 10)
    return (
        "<h2>Night watch</h2>"
        f'<div class="night-town" aria-hidden="true">{"".join(buildings)}</div>'
        f'<p class="night-line" role="status">Round {region.round_number}. {lit} of {NIGHT_BUILDINGS * NIGHT_WINDOWS} '
        f"windows lit (one for every {NIGHT_PER_WINDOW:.0f} capacity). Strain is {region.strain_level()}; wellbeing "
        f"{region.wellbeing_score():.0f}.</p>"
        f'<p class="night-line">{runstate.round_tools_message or "Nothing moves on its own. Each press runs your Autopilot rules once."}</p>'
        f'<div class="night-buttons"><button type="button" class="secondary" data-act="night:run">Run the Autopilot ({rounds} rounds)</button>'
        '<button type="button" class="secondary" data-act="night:close">Close</button></div>'
    )


def render_night_watch():
    document.getElementById("night-watch").hidden = not runstate.night_open
    if not runstate.night_open:
        return
    document.getElementById("night-watch-body").innerHTML = night_watch_html(runstate.night_lit)
    runstate.night_lit = windows_lit()


def set_night_watch(is_open):
    runstate.night_open = bool(is_open)
    runstate.night_lit = windows_lit() if is_open else 0  # what is already built is simply lit
    render_night_watch()
    target = "#night-watch" if is_open else "#night-watch-button"
    try:
        document.querySelector(target).focus()
    except Exception:  # noqa: BLE001 -- no DOM focus here
        pass


def on_night_key(event):
    """Keys stay inside the Night watch screen, so 1, 2, 3 or Enter cannot act on the game behind it."""
    key = getattr(event, "key", "")
    if key == "Escape":
        event.preventDefault()
        set_night_watch(False)
    if key != "Tab":
        event.stopPropagation()


# ---- PD-6: the sister region, linked by a friend's finished-run code ----
def sister_map_html(sister):
    lit = min(12, sister["integrated"] // 20 + 1)
    windows = "".join(f'<i class="night-window{" night-window--lit" if i < lit else ""}"></i>' for i in range(12))
    return (
        f'<span class="sister-town" aria-hidden="true">{windows}</span>'
        f'<span>Sister region: wellbeing {sister["wellbeing"]}, {sister["integrated"]} people integrated, '
        f'{sister["rounds"]} rounds.</span>'
    )


def render_sister():
    sister = sister_region(region)
    _fill("sister-map", sister_map_html(sister) if sister else "")
    document.getElementById("sister-unlink-button").hidden = sister is None
    document.getElementById("sister-status").innerText = (
        f"Linked: the trade tie brings +{SISTER_INCOME:.0f} funds every round." if sister else
        f"Paste a friend's finished-run code. Their region stands beside yours and the trade tie brings +{SISTER_INCOME:.0f} "
        "funds a round; send them yours so they get the same. Linking tags the run: no personal or tier bests."
    )
    own = own_sister_code(region)
    document.getElementById("sister-own-code").innerText = (
        f"Your finished-run code: {own}" if own else
        f"You get your own code once round {SISTER_ROUND} has been played."
    )


def add_sister(text):
    """Returns (linked, sentence)."""
    problem = link_sister(region, text)
    if problem:
        return False, problem
    tag_opt_in_run()
    return True, "Sister region linked."


def remove_sister():
    region.civics["sister"] = None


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
    render_charter()
    _fill("homes-box", homes_html())
    _fill("mix-box", mix_html())
    render_night_watch()
    render_sister()
    line = document.getElementById("opportunity-line")
    line.innerText = opportunity_text()
    line.hidden = line.innerText == ""
    spoken = voices_html()
    document.getElementById("voices-body").innerHTML = spoken
    document.getElementById("voices-box").hidden = not spoken
