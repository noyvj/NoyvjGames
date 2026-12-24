"""The 'before the next event' panel: emergency actions (GE-6) and insurance or a bet (GE-12). Built once, redrawn each render."""

from js import document

import aftermath_runstate as runstate
from aftermath_citizens import CITIZENS, GAMBLER_LOSS, fate_sentence, gamble_fails
from aftermath_mutation import mutation_text
from aftermath_boss import boss_hint
from aftermath_persist import _el
from aftermath_rules import SKILLS
from aftermath_variants import (
    BET_RETURN_SHARE, EMERGENCY_ACTIONS, INSURANCE_RECOVER_SHARE,
)

EVENT_ACTION_BUTTON_IDS = {
    **{f"emergency-{key}-button": ("emergency", key) for key in EMERGENCY_ACTIONS},
    "cover-insurance-button": ("cover", "insurance"),
    "cover-bet-button": ("cover", "bet"),
}


def _make(tag, element_id=None, class_name="", text=""):
    element = document.createElement(tag)
    if element_id:
        element.id = element_id
    if class_name:
        element.className = class_name
    if text:
        element.innerText = text
    return element


def build_event_actions():
    """Builds the panel's buttons once (the page holds only the empty container), so keyboard focus survives every render."""
    box = _el("event-actions")
    if box is None:
        return
    box.innerHTML = ""
    daily = _make("p", "mutation-note", "comparison-message")  # GE-19: the daily mutation in force
    daily.setAttribute("role", "status")
    daily.hidden = True
    box.appendChild(daily)
    crew = _make("p", "citizens-note", "comparison-message")  # GE-9: who is serving, and what happened to them last
    crew.setAttribute("role", "status")
    crew.hidden = True
    box.appendChild(crew)
    note = _make("p", "boss-note", "comparison-message boss-note")  # GE-4: what the Compound Disaster needs, while the run has one
    note.setAttribute("role", "status")
    note.hidden = True
    box.appendChild(note)
    box.appendChild(_make("p", "event-actions-heading", "meter-label", "Before the next event (all optional, all refundable until you face it)"))
    for button_id, (kind, key) in EVENT_ACTION_BUTTON_IDS.items():
        button = _make("button", button_id, "secondary event-action-button")
        button.setAttribute("type", "button")
        button.setAttribute("data-kind", kind)
        button.setAttribute("data-key", key)
        button.setAttribute("aria-pressed", "false")
        box.appendChild(button)
    box.appendChild(_make("p", "event-actions-locked", "comparison-message"))
    status = _make("p", "event-actions-status", "comparison-message")
    status.setAttribute("role", "status")
    status.setAttribute("aria-live", "polite")
    box.appendChild(status)


def emergency_label(run, key):
    """(text, disabled, pressed) for one emergency button."""
    action = EMERGENCY_ACTIONS[key]
    state, why = run.emergency_status(key)
    head = f"{action['icon']} {action['label']}"
    effect = f"+{action['bonus'] * 100:.0f}% mitigation on this event"
    if state == "armed":
        return f"{head} is armed: {effect}. Press to cancel and get {action['cost']} back.", False, True
    if state == "used":
        return f"{head}: used this run.", True, False
    if state == "locked":
        return f"{head}: needs the {SKILLS[action['skill']]['label']} skill.", True, False
    text = f"{head}: pay {action['cost']} for {effect}"
    if state == "short":
        text += f" (you have {run.resources:.0f})"
    elif state == "capped":
        text += " (no effect: mitigation is already at the cap)"
    elif state == "busy":
        text += " (one emergency action per event)"
    return text + ".", state != "ready", False


def cover_labels(run):
    """{kind: (text, disabled, pressed)} for the insurance and bet buttons."""
    quote = run.cover_quote()
    if quote is None:
        return {}
    held = run.cover["kind"] if run.cover else None
    out = {}
    insurance = f"\U0001F6E1️ Insure this event: pay {quote['premium']}, get back {INSURANCE_RECOVER_SHARE * 100:.0f}% of the damage it does (expected range {quote['low']:.0f}–{quote['high']:.0f})."
    bet = (
        f"\U0001F3AF Bet on this event: stake {quote['stake']}, get {quote['stake'] * BET_RETURN_SHARE:.0f} back if the damage is "
        f"{quote['limit']:.0f} or less (you can still invest to get there; otherwise the stake is spent)."
    )
    if held == "insurance":
        insurance = f"\U0001F6E1️ Insured (paid {run.cover['paid']}). Press to cancel and get it back."
    elif held == "bet":
        bet = f"\U0001F3AF Bet placed: stake {run.cover['paid']}, wins at {run.cover['limit']:.0f} damage or less. Press to cancel and get it back."
    short = {"insurance": quote["premium"], "bet": quote["stake"]}
    for kind, text in (("insurance", insurance), ("bet", bet)):
        if held == kind:
            out[kind] = (text, False, True)
        else:
            out[kind] = (text, held is not None or run.resources < short[kind], False)
    return out


def event_actions_status(run):
    parts = []
    if run.emergency_armed:
        parts.append(EMERGENCY_ACTIONS[run.emergency_armed]["label"])
    if run.cover:
        parts.append("insurance" if run.cover["kind"] == "insurance" else "a bet")
    fog = " Insurance and bets are off in fog: they are priced from the forecast." if run.fogged() else ""  # FY-34
    if not parts:
        return "Nothing armed for the next event." + fog
    return "Armed for the next event: " + " and ".join(parts) + "." + fog


def citizens_note(run):
    """GE-9: who is serving, the last event's fates and whether the Gambler loses on this one."""
    if not run.citizens:
        return ""
    parts = ["With you: " + ", ".join(f"{CITIZENS[k]['name']} ({CITIZENS[k]['role']})" for k in run.citizens) + "."]
    if run.event_log:
        last = run.event_log[-1]
        parts += [fate_sentence(key, fate, last["type"]) for key, fate in (last.get("citizens") or {}).items() if key in CITIZENS]
    if "gambler" in run.citizens and gamble_fails(run.event_index):
        parts.append(f"Juno's gamble fails on this event: {GAMBLER_LOSS} resources go after it.")
    return " ".join(parts)


def render_event_actions():
    box = _el("event-actions")
    if box is None:
        return
    run = runstate.run
    box.hidden = run.is_complete() or run.normalised
    if box.hidden:
        return
    daily = _el("mutation-note")
    if daily is not None:
        daily.innerText = f"Mutation of the Day. {mutation_text(run.mutation)}." if run.mutation else ""
        daily.hidden = not run.mutation
    crew = _el("citizens-note")
    if crew is not None:
        crew.innerText = citizens_note(run)
        crew.hidden = not crew.innerText
    covers = cover_labels(run)
    for button_id, (kind, key) in EVENT_ACTION_BUTTON_IDS.items():
        button = _el(button_id)
        if button is None:
            continue
        if kind == "cover" and key not in covers:  # FY-34: no insurance or bets in fog
            button.hidden = True
            continue
        text, disabled, pressed = emergency_label(run, key) if kind == "emergency" else covers[key]
        button.innerText = text
        button.disabled = disabled
        button.hidden = kind == "emergency" and run.emergency_status(key)[0] == "locked"  # listed in words below instead
        button.setAttribute("aria-pressed", "true" if pressed else "false")
    locked = _el("event-actions-locked")
    if locked is not None:
        names = [
            f"{EMERGENCY_ACTIONS[key]['label']} ({SKILLS[EMERGENCY_ACTIONS[key]['skill']]['label']})"
            for key in EMERGENCY_ACTIONS if run.emergency_status(key)[0] == "locked"
        ]
        locked.innerText = ("Emergency actions still locked (the skill that unlocks each): " + ", ".join(names) + ".") if names else ""
        locked.hidden = not names
    status = _el("event-actions-status")
    if status is not None:
        status.innerText = event_actions_status(run)
    note = _el("boss-note")
    if note is not None:
        note.innerText = boss_hint(run)
        note.hidden = not note.innerText
