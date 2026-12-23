"""GH-26 Landfill Mining: the start option (in the run options, before the first cycle) and the panel with the heap and
its dig rigs. The rules are on ChainState (set_landfill, buy_rig, landfill_mined, toxic_cost_per_unit); the numbers are
LANDFILL_* in loop_rules.py; the click handlers are in loop_handlers.py. Built from Python: index.html has no room."""

from js import document
from pyodide.ffi import create_proxy

import loop_runstate as runstate
from loop_rules import LANDFILL_HEAP, LANDFILL_RIG_MAX, LANDFILL_RIG_UNITS, LANDFILL_SAFE_SHARE, LANDFILL_TOXIC_COST


def _element(tag, text="", class_name=None, element_id=None):
    item = document.createElement(tag)
    if element_id:
        item.id = element_id
    if class_name:
        item.className = class_name
    if text:
        item.innerText = text
    return item


def _button(element_id, on_click):
    button = _element("button", "", "secondary goods-category-button", element_id)
    button.setAttribute("type", "button")
    button.addEventListener("click", create_proxy(on_click))
    return button


def build_landfill(on_toggle, on_buy):
    """Makes the start switch (after the other run options) and the panel (above the circularity investments)."""
    options = document.getElementById("run-options-body")
    options.appendChild(_element("p", "Starting point (pick before the first cycle)", "meter-label"))
    options.appendChild(_button("landfill-start-button", on_toggle))
    panel = _element("div", "", "section landfill-panel", "landfill-panel")
    panel.appendChild(_element("p", "Landfill mining", "meter-label"))
    meter = _element("div", "", "meter")
    meter.setAttribute("aria-hidden", "true")
    meter.appendChild(_element("div", "", "meter-fill meter-fill--extraction meter-fill--striped", "landfill-bar"))
    panel.appendChild(meter)
    panel.appendChild(_element("p", "", "comparison-message", "landfill-status"))
    panel.appendChild(_button("landfill-rig-button", on_buy))
    panel.appendChild(_element("p", "", "comparison-message", "landfill-toxic"))
    panel.hidden = True
    document.getElementById("puzzle-bar").after(panel)


def start_text():
    if runstate.chain.landfill:
        return "\u2713 Landfill mining start"
    return "Landfill mining start"


def status_text():
    chain = runstate.chain
    left = chain.heap_left()
    head = f"Heap: {left:.0f} of {LANDFILL_HEAP:.0f} units left. Rigs: {chain.landfill_rigs} of {LANDFILL_RIG_MAX}."
    if left <= 0:
        tail = " The loop holds without it." if chain.is_loop_closed() else " The rigs are idle now: the loop has to hold on its own."
        return head + " The heap is cleared." + tail
    return head + f" This cycle they bring in {chain.landfill_mined():.0f} units, only as much as you still need."


def toxic_text():
    chain = runstate.chain
    rate = chain.toxic_cost_per_unit()
    safe = LANDFILL_SAFE_SHARE * chain.target
    bill = chain.landfill_mined() * rate
    if rate <= 0:
        return f"Toxicity: none. Repair and Reuse together supply at least {safe:.0f} units, so the dug material is handled safely."
    return (
        f"Toxicity: {rate:.2f} funds a unit (at most {LANDFILL_TOXIC_COST:.2f}), {bill:.0f} funds this cycle. It falls to "
        f"nothing when Repair and Reuse together supply {safe:.0f} units a cycle."
    )


def render_landfill():
    chain = runstate.chain
    start = document.getElementById("landfill-start-button")
    start.innerText = start_text()
    start.setAttribute("aria-pressed", "true" if chain.landfill else "false")
    start.title = (
        f"Start beside a waste heap of {LANDFILL_HEAP:.0f} units that dig rigs can feed into the loop. Its own scenario: "
        "left out of your records."
    )
    start.disabled = not chain.can_choose_mode() or bool(chain.landfill_rigs)
    panel = document.getElementById("landfill-panel")
    panel.hidden = not chain.landfill
    if not chain.landfill:
        return
    document.getElementById("landfill-bar").style.width = f"{100 * chain.heap_left() / LANDFILL_HEAP:.0f}%"
    document.getElementById("landfill-status").innerText = status_text()
    document.getElementById("landfill-toxic").innerText = toxic_text()
    button = document.getElementById("landfill-rig-button")
    button.innerText = (
        f"Buy a dig rig ({chain.rig_cost()}): up to {LANDFILL_RIG_UNITS:.0f} units a cycle"
        if chain.landfill_rigs < LANDFILL_RIG_MAX else "Every rig is working"
    )
    button.disabled = not chain.can_buy_rig()
