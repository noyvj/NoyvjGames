"""GH-9 Loop Tycoon Autopilot: an opt-in mode, open once a chain has closed its loop, where cycles advance on a timer.
The count is worked out from timestamps (elapsed time / the tier's interval), so time away is made up when the save is
loaded or the tab wakes, the same way every time. Advance Cycle keeps working. A chain that has used it is tagged and
left out of the records (like Assist)."""

import time

from js import document
from pyodide.ffi import create_proxy

import loop_runstate as runstate
from loop_rules import AUTOPILOT_CATCH_UP, AUTOPILOT_LAST_CYCLE, AUTOPILOT_TIERS


def now_ms():
    return int(time.time() * 1000)


def autopilot_open(chain=None):
    chain = runstate.chain if chain is None else chain
    return chain.puzzle is None and (chain.first_loop_closed_cycle is not None or chain.auto_tier > 0)


def interval_ms(chain=None):
    chain = runstate.chain if chain is None else chain
    return AUTOPILOT_TIERS[max(1, chain.auto_tier)]["seconds"] * 1000


def set_autopilot(on, now):
    """Switches the timer on (from now) or off. False when the mode is not open."""
    chain = runstate.chain
    if not autopilot_open(chain):
        return False
    chain.auto_on = bool(on)
    if chain.auto_on:
        chain.auto_tier = max(1, chain.auto_tier)
        chain.auto_last = now
    return True


def upgrade_cost(chain=None):
    """The price of the next tier, or None at the top (or before the first switch-on)."""
    chain = runstate.chain if chain is None else chain
    following = AUTOPILOT_TIERS.get(chain.auto_tier + 1)
    return following["cost"] if chain.auto_tier and following else None


def buy_upgrade():
    chain = runstate.chain
    cost = upgrade_cost(chain)
    if cost is None or chain.puzzle is not None or chain.funds < cost:
        return False
    chain.funds -= cost
    chain.auto_tier += 1
    chain.lifetime_investment_spend += cost
    return True


def due_cycles(now):
    """How many cycles the timer owes at `now`, moving the clock mark past them. At most AUTOPILOT_CATCH_UP at once, and
    never past cycle AUTOPILOT_LAST_CYCLE (time beyond either limit is dropped)."""
    chain = runstate.chain
    if not (chain.auto_on and autopilot_open(chain)):
        return 0
    step = interval_ms(chain)
    if now < chain.auto_last:  # the device clock went backwards: count from here
        chain.auto_last = now
        return 0
    owed = int((now - chain.auto_last) // step)
    allowed = max(0, min(owed, AUTOPILOT_CATCH_UP, AUTOPILOT_LAST_CYCLE - chain.cycle_number))
    chain.auto_last = chain.auto_last + owed * step
    return allowed


def run_cycles(count):
    for _ in range(count):
        runstate.chain.advance_cycle("")


def status_text(now):
    chain = runstate.chain
    if chain.auto_tier == 0:
        return (
            "Off. Switch it on and a cycle runs by itself every minute, also while you are away. A chain that uses it "
            "keeps out of your records."
        )
    tier = AUTOPILOT_TIERS[chain.auto_tier]
    if not chain.auto_on:
        return f"Off. Tier {chain.auto_tier}: a cycle every {tier['seconds']} seconds when on."
    if chain.cycle_number >= AUTOPILOT_LAST_CYCLE:
        return f"Paused: this chain has reached cycle {AUTOPILOT_LAST_CYCLE}."
    left = max(0, int((chain.auto_last + interval_ms(chain) - now) // 1000))
    return f"On, tier {chain.auto_tier}: a cycle every {tier['seconds']} seconds, next in {left} s."


def build_autopilot(on_toggle, on_upgrade):
    body = document.getElementById("autopilot-body")
    body.innerHTML = ""
    for element_id, tag in (("autopilot-status", "p"), ("autopilot-toggle-button", "button"),
                            ("autopilot-upgrade-button", "button"), ("autopilot-message", "p")):
        item = document.createElement(tag)
        item.id = element_id
        item.className = "secondary goods-category-button" if tag == "button" else "comparison-message"
        if tag == "button":
            item.setAttribute("type", "button")
            item.addEventListener("click", create_proxy(on_toggle if "toggle" in element_id else on_upgrade))
        body.appendChild(item)
    document.getElementById("autopilot-message").setAttribute("role", "status")


def render_autopilot(now=None):
    chain = runstate.chain
    document.getElementById("autopilot-panel").hidden = not autopilot_open(chain)
    document.getElementById("autopilot-status").innerText = status_text(now_ms() if now is None else now)
    toggle = document.getElementById("autopilot-toggle-button")
    toggle.innerText = "Switch autopilot off" if chain.auto_on else "Switch autopilot on"
    toggle.setAttribute("aria-pressed", "true" if chain.auto_on else "false")
    upgrade = document.getElementById("autopilot-upgrade-button")
    cost = upgrade_cost(chain)
    upgrade.hidden = cost is None
    if cost is not None:
        seconds = AUTOPILOT_TIERS[chain.auto_tier + 1]["seconds"]
        upgrade.innerText = f"Upgrade to every {seconds} s ({cost} funds)"
        upgrade.disabled = chain.funds < cost


def show_message(text):
    document.getElementById("autopilot-message").innerText = text


def catch_up_message(count):
    return f"While you were away the autopilot ran {count} cycle{'' if count == 1 else 's'}." if count else ""
