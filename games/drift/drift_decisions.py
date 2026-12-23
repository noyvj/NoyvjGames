"""The decision card above Advance Round: whatever optional rule needs the player's attention this round (an open grant,
the council vote and the emergency response). Each part is plain HTML; buttons carry data-act and are served by the one
delegated listener (see drift_extras). Also the vote's text, actions and save fragment."""

from js import document

from drift_grants import grant_card_text
from drift_model_region import region
from drift_rules import CAPACITY_LABEL, INVEST_COST, VOTE_CHOICES, VOTE_FLAVOUR, VOTE_REBATE_FRACTION, _small_int


# ---- GI-23: Council votes ----
def vote_flavour(choice):
    line = VOTE_FLAVOUR[region.round_number % len(VOTE_FLAVOUR)]
    return line[VOTE_CHOICES.index(choice)]


def vote_rebate_text(choice):
    amount = INVEST_COST[choice] * VOTE_REBATE_FRACTION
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


def decision_card_parts():
    """The card's paragraphs as HTML strings, in the order they show."""
    parts = []
    grant = grant_card_text()
    if grant:
        parts.append(f'<p class="decision-line decision-grant">{grant}</p>')
    vote = vote_card_html()
    if vote:
        parts.append(vote)
    return parts


def render_decision_card():
    card = document.getElementById("decision-card")
    parts = decision_card_parts()
    card.innerHTML = "".join(parts)
    card.hidden = not parts
