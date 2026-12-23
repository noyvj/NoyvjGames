"""GI-3 Advisors: the Advisors panel (hire, fire, special move), its status text and the save helpers."""

from js import document

from drift_assist import tag_opt_in_run
from drift_model_region import region
from drift_rules import ADVISOR_BY_ID, ADVISOR_MAX, ADVISOR_SALARY, ADVISORS, _small_int


def advisor_row_html(advisor):
    hired = advisor["id"] in region.advisors
    left = region.advisor_rounds_to_ready(advisor["id"])
    state = "hired" if hired else "not hired"
    text = (
        f"<strong>{advisor['name']}</strong> ({state}). While hired: {advisor['passive_text']}, and a salary of "
        f"{ADVISOR_SALARY:.0f} funds a round. Special, {advisor['special']}: {advisor['special_text']}; it can be used again "
        f"{advisor['cooldown']} rounds after each use."
    )
    if not hired:
        affordable = region.funds >= advisor["hire"] and len(region.advisors) < ADVISOR_MAX
        buttons = (
            f'<button type="button" class="secondary" data-act="advisor:hire:{advisor["id"]}"'
            f'{"" if affordable else " disabled"}>Hire ({advisor["hire"]:.0f} funds)</button>'
        )
    else:
        label = advisor["special"] if left == 0 else f"{advisor['special']} (ready in {left} {'round' if left == 1 else 'rounds'})"
        buttons = (
            f'<button type="button" class="secondary" data-act="advisor:special:{advisor["id"]}"'
            f'{"" if left == 0 else " disabled"}>{label}</button>'
            f'<button type="button" class="secondary" data-act="advisor:fire:{advisor["id"]}">Let go (+{advisor["refund"]:.0f} funds back)</button>'
        )
    return f'<div class="advisor-row"><p class="comparison-message">{text}</p><div class="decision-buttons">{buttons}</div></div>'


def advisors_summary():
    count = len(region.advisors)
    line = f"Advisors hired: {count} of {ADVISOR_MAX}. Payroll: {region.advisor_payroll():.0f} funds a round."
    if region.round_discount.get("housing"):
        line += " Surge Build is active: every Housing purchase for the rest of this round costs half."
    return line


def render_advisors():
    html = f'<p class="comparison-message">{advisors_summary()}</p>' + "".join(advisor_row_html(a) for a in ADVISORS)
    document.getElementById("advisors-body").innerHTML = html


def advisor_action(arg):
    """The action behind an advisor button ("hire:id", "fire:id" or "special:id"): the sentence to announce, or ""."""
    verb, _, advisor_id = arg.partition(":")
    advisor = ADVISOR_BY_ID.get(advisor_id)
    if advisor is None:
        return ""
    if verb == "hire" and region.hire_advisor(advisor_id):
        tag_opt_in_run()  # FY-D3
        return f"Hired the {advisor['name']} for {advisor['hire']:.0f} funds. {advisor['passive_text'].capitalize()} while hired."
    if verb == "fire" and region.fire_advisor(advisor_id):
        return f"Let the {advisor['name']} go and got {advisor['refund']:.0f} funds back. You can hire again any time."
    if verb == "special" and region.use_advisor_special(advisor_id):
        return f"{advisor['special']}: {advisor['special_text']}."
    return ""


def advisors_state_fields():
    if not region.advisors and not region.advisor_ready:
        return {}
    return {"advisors": {"hired": list(region.advisors), "ready": dict(region.advisor_ready)}}


def load_advisors(raw):
    """Reads the saved advisors back: only known ids, at most ADVISOR_MAX hired, ready rounds as whole numbers."""
    region.advisors = []
    region.advisor_ready = {}
    if not isinstance(raw, dict):
        return
    hired = raw.get("hired")
    if isinstance(hired, list):
        for advisor_id in hired:
            if isinstance(advisor_id, str) and advisor_id in ADVISOR_BY_ID and advisor_id not in region.advisors:
                region.advisors.append(advisor_id)
        region.advisors = region.advisors[:ADVISOR_MAX]
    ready = raw.get("ready")
    if isinstance(ready, dict):
        for advisor_id, round_number in ready.items():
            if advisor_id in ADVISOR_BY_ID and _small_int(round_number, 0):
                region.advisor_ready[advisor_id] = round_number
