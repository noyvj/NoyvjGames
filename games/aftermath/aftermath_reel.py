"""GE-29: the run recap highlight reel. Two cards (the worst hit and the best save of the run) shown above the event table
when a run ends. With effects on, they appear one after the other over about five seconds, with a Skip button; with Reduce
motion or Effects off in Settings (or the system's own reduced-motion setting) both cards are simply there, with no Skip."""

from js import document

import aftermath_runstate as runstate
from aftermath_flourish import effects_enabled
from aftermath_persist import _now
from aftermath_rules import EVENT_ICON, EVENT_LABEL, entry_mitigation, entry_prevented

REEL_SECONDS = 5.0
REEL_CARD_DELAYS = (0.0, 2.5)  # when each card starts to appear; each takes 0.6 s, the whole reel is over by REEL_SECONDS


def worst_hit_index(event_log):
    """Index of the event that did the most damage (the first one on a tie), or None for an empty log."""
    if not event_log:
        return None
    return max(range(len(event_log)), key=lambda i: (event_log[i].get("damage", 0.0), -i))


def best_save_index(event_log):
    """Index of the event where the settlement prevented the most damage (the first on a tie), or None."""
    if not event_log:
        return None
    return max(range(len(event_log)), key=lambda i: (entry_prevented(event_log[i]), -i))


def reel_cards(event_log):
    """[(css kind, text)] for the worst hit and the best save, in words (no card relies on colour or motion)."""
    worst, best = worst_hit_index(event_log), best_save_index(event_log)
    if worst is None:
        return []
    cards = []
    for kind, index, head in (("worst", worst, "\U0001F4A5 Worst hit"), ("best", best, "\U0001F6E1️ Best save")):
        entry = event_log[index]
        mitigation = entry_mitigation(entry)
        held = f", {mitigation * 100:.0f}% prevented" if mitigation is not None else ""
        if kind == "worst":
            body = f"{entry['damage']:.0f} damage{held}"
        else:
            body = f"prevented {entry_prevented(entry):.0f} damage, took {entry['damage']:.0f}{held}"
        cards.append((kind, f"{head}: {EVENT_ICON[entry['type']]} {EVENT_LABEL[entry['type']]} (event {index + 1}), {body}."))
    return cards


def reel_mode(run):
    """"animated" while the sequence may play, else "static". It plays once per finished run: the first render starts the
    clock, renders in the next REEL_SECONDS carry on from where it is, and later ones (or a skip) show the cards at rest."""
    if not effects_enabled() or runstate.reel_skipped == run.run_number:
        return "static"
    if runstate.reel_started is None or runstate.reel_started[0] != run.run_number:
        runstate.reel_started = (run.run_number, _now())
    return "animated" if _now() - runstate.reel_started[1] < REEL_SECONDS else "static"


def skip_reel(run=None):
    """The Skip button: shows both cards at once. Returns True when there was a reel to skip."""
    run = run or runstate.run
    if not run.is_complete():
        return False
    runstate.reel_skipped = run.run_number
    return True


def render_run_reel(container, run):
    """Adds the reel to the end-of-run summary `container` (call it before the event lines)."""
    cards = reel_cards(run.event_log)
    if not cards:
        return None
    mode = reel_mode(run)
    reel = document.createElement("div")
    reel.id = "run-reel"
    reel.className = "run-reel run-reel--animated" if mode == "animated" else "run-reel"
    reel.setAttribute("role", "group")
    reel.setAttribute("aria-label", "Run highlights")
    elapsed = _now() - runstate.reel_started[1] if mode == "animated" else 0.0
    for position, (kind, text) in enumerate(cards):
        card = document.createElement("p")
        card.className = f"run-reel-card run-reel-card--{kind}"
        card.innerText = text
        if mode == "animated":
            card.style.animationDelay = f"{REEL_CARD_DELAYS[position] - elapsed:.2f}s"
        reel.appendChild(card)
    if mode == "animated":
        skip = document.createElement("button")
        skip.id = "run-reel-skip"
        skip.className = "secondary run-reel-skip"
        skip.setAttribute("type", "button")
        skip.innerText = "Skip highlights"
        reel.appendChild(skip)
    container.appendChild(reel)
    return reel
