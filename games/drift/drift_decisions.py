"""The decision card above Advance Round: whatever optional rule needs the player's attention this round (an open grant,
and the council vote and emergency response added after it). Each part is plain HTML; buttons carry data-act and are
served by the one delegated listener (see drift_extras)."""

from js import document

from drift_grants import grant_card_text


def decision_card_parts():
    """The card's paragraphs as HTML strings, in the order they show."""
    parts = []
    grant = grant_card_text()
    if grant:
        parts.append(f'<p class="decision-line decision-grant">{grant}</p>')
    return parts


def render_decision_card():
    card = document.getElementById("decision-card")
    parts = decision_card_parts()
    card.innerHTML = "".join(parts)
    card.hidden = not parts
