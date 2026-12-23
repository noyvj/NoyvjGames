"""GH-10: the Franchise panel. A chain that has closed the loop and passed the score bar can be franchised: it is filed,
a new chain starts, every later chain earns +15% per unit sold per franchise level, and harder goods tiers (Vehicles,
Buildings) open for the start of a chain. The rules are on ChainState (franchise_ready, set_tier, revenue_multiplier);
the click handler is in loop_handlers.py and the tier buttons are built by loop_runoptions.py."""

from js import document
from pyodide.ffi import create_proxy

import loop_runstate as runstate
from loop_career import career_franchise
from loop_rules import FRANCHISE_MAX_LEVEL, FRANCHISE_REVENUE_BONUS, GOODS_TIERS


def _element(tag, text="", class_name=None, element_id=None):
    item = document.createElement(tag)
    if element_id:
        item.id = element_id
    if class_name:
        item.className = class_name
    if text:
        item.innerText = text
    return item


def build_franchise(on_click):
    """Makes the panel's contents once (the panel itself is an empty shell in index.html) and hooks up its button."""
    body = document.getElementById("franchise-body")
    body.innerHTML = ""
    body.appendChild(_element("p", "", "comparison-message", "franchise-status"))
    button = _element("button", "Franchise", "secondary", "franchise-button")
    button.setAttribute("type", "button")
    button.addEventListener("click", create_proxy(on_click))
    body.appendChild(button)
    message = _element("p", "", "comparison-message", "franchise-message")
    message.setAttribute("role", "status")
    body.appendChild(message)


def franchise_message():
    level = career_franchise["level"]
    unlocked = [spec["label"] for spec in GOODS_TIERS.values() if spec["unlock"] and spec["unlock"] <= level]
    tiers = f" Open now: {', '.join(unlocked)} (pick at the start of a chain)." if unlocked else ""
    return (
        f"Franchised: level {level}. Every chain now earns {round(FRANCHISE_REVENUE_BONUS * level * 100)}% more per unit sold.{tiers}"
    )


def franchise_status_text():
    chain = runstate.chain
    level = career_franchise["level"]
    bonus = round(FRANCHISE_REVENUE_BONUS * level * 100)
    held = f"Franchise level {level} of {FRANCHISE_MAX_LEVEL}: +{bonus}% revenue on every chain. " if level else "Not franchised yet. "
    bar = chain.franchise_bar()
    if bar is None:
        return held + "That is the top level."
    if chain.assist_used or chain.is_custom():
        return held + "A chain that used Assist, custom rules or a landfill start cannot be franchised; start a plain chain."
    if chain.first_loop_closed_cycle is None:
        return held + f"To franchise: close the loop, then reach a score of {bar:.0f} (on the 50-unit scale)."
    return held + f"Score {chain.standard_score():.0f} of {bar:.0f} needed (on the 50-unit scale)."


def render_franchise():
    chain = runstate.chain
    document.getElementById("franchise-summary").innerText = (
        f"\U0001F3E2 Franchise (level {career_franchise['level']})"
    )
    document.getElementById("franchise-status").innerText = franchise_status_text()
    button = document.getElementById("franchise-button")
    ready = chain.franchise_ready()
    button.disabled = not ready
    button.innerText = "Franchise now" if ready else "Franchise (not yet)"
