"""The decision card above Advance Round: whatever optional rule needs the player's attention this round (an open grant,
the council vote and the emergency response). Each part is plain HTML; buttons carry data-act and are served by the one
delegated listener (see drift_extras). Also the vote's text, actions and save fragment."""

from js import document

from drift_civics import (
    FESTIVAL_COST, FESTIVALS, PROGRAMMES, festival_due, hold_festival, hours_per_round, programme_running, run_programme,
)
from drift_grants import grant_card_text
from drift_model_region import region
from drift_rules import (
    CAPACITY_LABEL, EMERGENCY_OPTIONS, EMERGENCY_ROUNDS, VOTE_CHOICES, VOTE_FLAVOUR, VOTE_REBATE_FRACTION,
    _small_int,
)


# ---- GI-23: Council votes ----
def vote_flavour(choice):
    line = VOTE_FLAVOUR[region.round_number % len(VOTE_FLAVOUR)]
    return line[VOTE_CHOICES.index(choice)]


def vote_rebate_text(choice):
    amount = region.cost_of(choice) * VOTE_REBATE_FRACTION
    return f"{VOTE_REBATE_FRACTION * 100:.0f}% back (about {amount:.0f} funds) on your next {CAPACITY_LABEL[choice]} purchase this round"


def vote_card_html():
    """The two-button vote when it is on offer, the result once cast (this round), else ""."""
    if region.vote_available():
        buttons = "".join(
            f'<button type="button" class="secondary" data-act="vote:{choice}">Back {CAPACITY_LABEL[choice]} first</button>'
            for choice in VOTE_CHOICES
        )
        lines = " ".join(vote_flavour(choice) for choice in VOTE_CHOICES)
        return (
            f'<p class="decision-line decision-vote">🏛️ Council vote: you can pay for one of Housing or Integration Services '
            f"this round, not both. {lines} Either path is fine: the path the council backs gets "
            f"{VOTE_REBATE_FRACTION * 100:.0f}% back on its next purchase this round.</p>"
            f'<div class="decision-buttons" role="group" aria-label="Council vote">{buttons}</div>'
        )
    vote = region.vote
    if region.votes_enabled and vote is not None and vote["round"] == region.round_number:
        waiting = vote["choice"] in region.rebate
        state = f"Its rebate ({vote_rebate_text(vote['choice'])}) is waiting." if waiting else "Its rebate has been paid out."
        return (
            f'<p class="decision-line decision-vote">🏛️ The council backed {CAPACITY_LABEL[vote["choice"]]} this round. {state}</p>'
        )
    return ""


def votes_status_text():
    if not region.votes_enabled:
        return (
            "Off. Switch it on and, in any round where your funds pay for a Housing or an Integration Services purchase but "
            "not both, the council puts a two-button vote above Advance Round. The path it backs gets "
            f"{VOTE_REBATE_FRACTION * 100:.0f}% back on its next purchase that round. Either choice is fine."
        )
    return "On. A vote appears above Advance Round when your funds cover one of Housing or Integration Services but not both."


def votes_state_fields():
    if not region.votes_enabled:
        return {}
    saved = {}
    if region.vote is not None:
        saved["vote"] = dict(region.vote)
    if region.rebate:
        saved["rebate"] = dict(region.rebate)
    return {"votes": saved}


def load_votes(raw):
    """Reads the saved votes back; a missing or damaged part means off, nothing cast, no rebate."""
    region.votes_enabled = isinstance(raw, dict)
    region.vote = None
    region.rebate = {}
    if not region.votes_enabled:
        return
    vote = raw.get("vote")
    if isinstance(vote, dict) and vote.get("choice") in VOTE_CHOICES and _small_int(vote.get("round"), 1):
        region.vote = {"round": vote["round"], "choice": vote["choice"]}
    rebate = raw.get("rebate")
    if isinstance(rebate, dict):
        for choice in VOTE_CHOICES:
            fraction = rebate.get(choice)
            if isinstance(fraction, (int, float)) and not isinstance(fraction, bool) and 0.0 < fraction <= 1.0:
                region.rebate[choice] = float(fraction)


def cast_vote_action(choice):
    """The action behind a vote button: the sentence to announce, or "" when the vote could not be cast."""
    if not region.cast_vote(choice):
        return ""
    return f"The council backs {CAPACITY_LABEL[choice]}: {vote_rebate_text(choice)}."


# ---- GI-26: Emergency Response ----
def emergency_card_html():
    """The three-response panel in a surge round, the response in force afterwards, else ""."""
    if region.emergency_available():
        event = region.calendar_event()
        buttons = "".join(
            f'<button type="button" class="secondary" data-act="emergency:{key}"'
            f'{" disabled" if region.funds < option["cost"] else ""}>{option["label"]} ({option["text"]})</button>'
            for key, option in EMERGENCY_OPTIONS.items()
        )
        return (
            f'<p class="decision-line decision-emergency">🚨 Emergency response for {event["name"]}: more people arrive when '
            f"this round ends. Pick one response (it covers this round and the next), or press Advance Round without one.</p>"
            f'<div class="decision-buttons" role="group" aria-label="Emergency response">{buttons}</div>'
        )
    option = region.emergency_active()
    if region.emergency_enabled and option is not None:
        left = EMERGENCY_ROUNDS - (region.round_number - region.emergency["round"])
        unit = "round" if left == 1 else "rounds"
        return (
            f'<p class="decision-line decision-emergency">🚨 Response in force: {option["label"]} ({option["text"]}); '
            f"{left} {unit} left.</p>"
        )
    return ""


def emergency_status_text():
    if not region.emergency_enabled:
        return (
            "Off. Needs the Crisis Calendar. Switch it on and, in a surge round (an Arrivals surge or a Surge Test), a "
            "three-response panel appears above Advance Round: open temporary shelter (30 funds, +16 coverage), request "
            "mutual aid (10 funds, +8 coverage) or ration services (free, +10 coverage, integration at half speed). Each "
            "lasts two rounds. You can always advance without one."
        )
    if not region.calendar_enabled:
        return "On, but the Crisis Calendar is off, so no surge rounds are scheduled. Switch the calendar on to see them."
    return "On. The response panel appears in surge rounds."


def emergency_state_fields():
    if not region.emergency_enabled:
        return {}
    saved = {}
    if region.emergency is not None and region.round_number - region.emergency["round"] < EMERGENCY_ROUNDS:
        saved["response"] = dict(region.emergency)
    return {"emergency": saved}


def load_emergency(raw):
    region.emergency_enabled = isinstance(raw, dict)
    region.emergency = None
    if not region.emergency_enabled:
        return
    response = raw.get("response")
    if isinstance(response, dict) and isinstance(response.get("choice"), str) and response["choice"] in EMERGENCY_OPTIONS and _small_int(response.get("round"), 1):
        region.emergency = {"round": response["round"], "choice": response["choice"]}


def emergency_action(choice):
    """The action behind a response button: the sentence to announce, or "" when it could not be taken."""
    if not region.respond_emergency(choice):
        return ""
    option = EMERGENCY_OPTIONS[choice]
    return f"{option['label']}: {option['text']}."


# ---- R4-DR-7: cohesion festivals ----
def festival_card_html():
    """The theme buttons in a festival round, the one held this round, else ""."""
    if festival_due(region):
        short = region.funds < FESTIVAL_COST
        buttons = "".join(
            f'<button type="button" class="secondary" data-act="festival:{key}"{" disabled" if short else ""}>{spec["label"]}</button>'
            for key, spec in FESTIVALS.items()
        )
        helps = " ".join(f"{spec['label']} helps {spec['helps']}." for spec in FESTIVALS.values())
        return (
            f'<p class="decision-line decision-festival">🎪 Cohesion festival this round ({FESTIVAL_COST:.0f} funds). '
            f"Pick one theme, or just advance without one. {helps}</p>"
            f'<div class="decision-buttons" role="group" aria-label="Festival theme">{buttons}</div>'
        )
    held = region.civics["festival"]
    if region.civics["festivals"] and held is not None and held["round"] == region.round_number:
        spec = FESTIVALS[held["choice"]]
        return f'<p class="decision-line decision-festival">🎪 {spec["label"]} festival held: it helped {spec["helps"]}.</p>'
    return ""


def festival_action(theme):
    if not hold_festival(region, theme):
        return ""
    return f"{FESTIVALS[theme]['label']} festival held."


# ---- R4-DR-9: volunteer hours ----
def volunteer_card_html():
    if not region.civics["volunteers"]:
        return ""
    hours = region.civics["hours"]
    buttons = "".join(
        f'<button type="button" class="secondary" data-act="volunteer:{key}"'
        f'{" disabled" if hours < spec["hours"] or programme_running(region, key) or (key == "buddy" and region.pending_population() <= 0) else ""}>'
        f'{spec["label"]}{" (running)" if programme_running(region, key) else ""} ({spec["hours"]} h)</button>'
        for key, spec in PROGRAMMES.items()
    )
    does = " ".join(f"{spec['label']}: {spec['does']}." for spec in PROGRAMMES.values())
    return (
        f'<p class="decision-line decision-volunteers">🙋 Volunteer hours: {hours} (+{hours_per_round(region)} a round; '
        f"more as social cohesion grows). {does}</p>"
        f'<div class="decision-buttons" role="group" aria-label="Volunteer programmes">{buttons}</div>'
    )


def volunteer_action(programme):
    if not run_programme(region, programme):
        return ""
    spec = PROGRAMMES[programme]
    return f"{spec['label']}: {spec['does']}."


def decision_card_parts():
    """The card's paragraphs as HTML strings, in the order they show."""
    parts = []
    grant = grant_card_text()
    if grant:
        parts.append(f'<p class="decision-line decision-grant">{grant}</p>')
    vote = vote_card_html()
    if vote:
        parts.append(vote)
    emergency = emergency_card_html()
    if emergency:
        parts.append(emergency)
    festival = festival_card_html()
    if festival:
        parts.append(festival)
    volunteers = volunteer_card_html()
    if volunteers:
        parts.append(volunteers)
    return parts


def render_decision_card():
    card = document.getElementById("decision-card")
    parts = decision_card_parts()
    card.innerHTML = "".join(parts)
    card.hidden = not parts
