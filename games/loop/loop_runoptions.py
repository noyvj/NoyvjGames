"""The Run options block of the start-of-chain picker (H-25 chain size; the sandbox tuner and other start options
build their controls here too). The controls are built in Python into the small empty #run-options-body so
index.html stays small (the same pattern as Aftermath's Run options). Rules live on ChainState; click handlers are
in loop_handlers.py."""

from js import document
from pyodide.ffi import create_proxy

import loop_runstate as runstate
from loop_rules import (
    CHAIN_SIZES, DEFAULT_CHAIN_SIZE, DEFAULT_GOODS_TIER, FRANCHISE_MAX_LEVEL, GOODS_TIERS, TUNER_FIELDS, TUNER_LABELS,
)


def _element(tag, text="", class_name=None, element_id=None):
    item = document.createElement(tag)
    if element_id:
        item.id = element_id
    if class_name:
        item.className = class_name
    if text:
        item.innerText = text
    return item


def size_label(size=None):
    return CHAIN_SIZES[runstate.chain.size if size is None else size]["label"]


def size_note():
    """' (short chain)' for a non-standard chain, '' for a standard one (the production line's suffix)."""
    if runstate.chain.tuning:
        return " (custom chain)"
    note = "" if runstate.chain.size == DEFAULT_CHAIN_SIZE else f" ({size_label().lower()} chain)"
    if runstate.chain.tier != DEFAULT_GOODS_TIER:  # GH-10
        note += f" ({GOODS_TIERS[runstate.chain.tier]['label'].lower()} tier)"
    return note


def size_status_text():
    chain = runstate.chain
    if chain.tuning:
        return f"The tuner sets this chain's size: {chain.target:.0f} units a cycle. Go back to the normal rules to pick a size."
    if chain.can_choose_mode():
        return (
            f"{size_label()} chain: {chain.target:.0f} units of goods a cycle. A short chain is quicker to close, a long "
            "one needs more of everything. Scores are also shown per unit so sizes can be compared."
        )
    return f"This is a {size_label().lower()} chain: {chain.target:.0f} units of goods a cycle, fixed for this chain."


def build_run_options():
    """Creates the controls once (setup() calls this before wiring the listeners)."""
    body = document.getElementById("run-options-body")
    body.innerHTML = ""
    body.appendChild(_element("p", "Chain size (pick before the first cycle)", "meter-label"))
    row = _element("div", "", "goods-category-buttons", "chain-size-buttons")
    row.setAttribute("role", "group")
    row.setAttribute("aria-label", "Chain size")
    for size, spec in CHAIN_SIZES.items():
        button = _element("button", f"{spec['label']} ({spec['target']:.0f})", "secondary goods-category-button", f"chain-size-{size}-button")
        button.setAttribute("type", "button")
        button.setAttribute("aria-pressed", "false")
        row.appendChild(button)
    body.appendChild(row)
    body.appendChild(_element("p", "", "comparison-message", "chain-size-status"))
    body.appendChild(_element("p", "Goods tier (opens with franchises, pick before the first cycle)", "meter-label"))
    tiers = _element("div", "", "goods-category-buttons", "goods-tier-buttons")
    tiers.setAttribute("role", "group")
    tiers.setAttribute("aria-label", "Goods tier")
    for tier, spec in GOODS_TIERS.items():
        button = _element("button", spec["label"], "secondary goods-category-button", f"tier-{tier}-button")
        button.setAttribute("type", "button")
        button.setAttribute("aria-pressed", "false")
        tiers.appendChild(button)
    body.appendChild(tiers)
    body.appendChild(_element("p", "", "comparison-message", "tier-status"))
    body.appendChild(_build_tuner())


def render_run_options():
    for size in CHAIN_SIZES:
        button = document.getElementById(f"chain-size-{size}-button")
        chosen = runstate.chain.size == size
        button.setAttribute("aria-pressed", "true" if chosen else "false")
        if chosen:
            button.classList.add("selected")
        else:
            button.classList.remove("selected")
        button.disabled = (not runstate.chain.can_choose_mode() and not chosen) or bool(runstate.chain.tuning)
    document.getElementById("chain-size-status").innerText = size_status_text()
    render_tiers()
    render_tuner()


def tier_status_text():
    chain = runstate.chain
    spec = GOODS_TIERS[chain.tier]
    if chain.tier != DEFAULT_GOODS_TIER:
        return f"{spec['label']} tier: heavier goods, so all circular supply counts at {spec['supply'] * 100:.0f}%."
    if chain.franchise >= FRANCHISE_MAX_LEVEL:
        return "Everyday goods. Every tier is open."
    if chain.franchise == 0:
        return "Everyday goods. Franchise your first chain to open Vehicles, a harder tier."
    return "Everyday goods. Harder tiers are optional: they only make closing the loop take more investment."


def render_tiers():
    chain = runstate.chain
    for tier, spec in GOODS_TIERS.items():
        button = document.getElementById(f"tier-{tier}-button")
        open_now = chain.franchise >= spec["unlock"]
        chosen = chain.tier == tier
        button.innerText = spec["label"] if open_now else f"{spec['label']} (franchise {spec['unlock']})"
        button.setAttribute("aria-pressed", "true" if chosen else "false")
        if chosen:
            button.classList.add("selected")
        else:
            button.classList.remove("selected")
        button.disabled = not open_now or (not chain.can_choose_mode() and not chosen)
    document.getElementById("tier-status").innerText = tier_status_text()


# ---- H-2: the Sandbox Tuner ----------------------------------------------------------------------------------------
def tuner_value_text(field, value):
    if field == "cost":
        return f"{value * 100:.0f}%"
    if field == "cap":
        return f"x{value:.1f}"
    return f"{value:.0f}"


def _build_tuner():
    panel = _element("details", "", "stats-detail-toggle", "tuner-panel")
    panel.appendChild(_element("summary", "\U0001F6E0\uFE0F Sandbox tuner (custom chain)", "", "tuner-summary"))
    body = _element("div", "", "stats-detail-body")
    body.appendChild(_element(
        "p",
        "Opt in to change the rules for ONE chain before you buy anything. A chain with changed rules is tagged "
        "custom and left out of your records and the achievements that measure difficulty.",
        "comparison-message",
    ))
    for field, (low, high, step, default) in TUNER_FIELDS.items():
        row = _element("div", "", "settings-row settings-row--stack")
        label = _element("label", TUNER_LABELS[field], "settings-label")
        label.setAttribute("for", f"tuner-{field}-input")
        slider = _element("input", "", "", f"tuner-{field}-input")
        for name, value in (("type", "range"), ("min", low), ("max", high), ("step", step), ("value", default)):
            slider.setAttribute(name, str(value))
        slider.value = str(default)
        output = _element("span", tuner_value_text(field, default), "tuner-value", f"tuner-{field}-value")
        output.setAttribute("aria-hidden", "true")
        row.appendChild(label)
        row.appendChild(slider)
        row.appendChild(output)
        body.appendChild(row)
    buttons = _element("div", "", "goods-category-buttons")
    apply_button = _element("button", "Use these settings", "secondary goods-category-button", "tuner-apply-button")
    apply_button.setAttribute("type", "button")
    reset_button = _element("button", "Back to the normal rules", "secondary goods-category-button", "tuner-reset-button")
    reset_button.setAttribute("type", "button")
    buttons.appendChild(apply_button)
    buttons.appendChild(reset_button)
    body.appendChild(buttons)
    body.appendChild(_element("p", "", "comparison-message", "tuner-status"))
    body.setAttribute("aria-live", "polite")
    panel.appendChild(body)
    return panel


def tuner_slider_values():
    """The four slider positions as numbers (a missing or odd value reads as the normal rule's own)."""
    values = {}
    for field, (_low, _high, _step, default) in TUNER_FIELDS.items():
        raw = getattr(document.getElementById(f"tuner-{field}-input"), "value", default)
        try:
            values[field] = float(raw)
        except (TypeError, ValueError):
            values[field] = default
    return values


def show_tuner_values(values):
    """Moves the sliders to `values` and updates the numbers beside them."""
    for field, value in values.items():
        document.getElementById(f"tuner-{field}-input").value = str(value)
        document.getElementById(f"tuner-{field}-value").innerText = tuner_value_text(field, float(value))


def on_tuner_input(event=None):
    """Only the numbers beside the sliders follow the sliders; nothing changes in the chain until 'Use these settings'."""
    for field, value in tuner_slider_values().items():
        document.getElementById(f"tuner-{field}-value").innerText = tuner_value_text(field, value)


def wire_tuner(on_apply, on_reset):
    """Hooks the tuner's buttons and sliders up (the controls are made by build_run_options, so index.html has no ids)."""
    document.getElementById("tuner-apply-button").addEventListener("click", create_proxy(on_apply))
    document.getElementById("tuner-reset-button").addEventListener("click", create_proxy(on_reset))
    for field in TUNER_FIELDS:
        document.getElementById(f"tuner-{field}-input").addEventListener("input", create_proxy(on_tuner_input))


def tuner_status_text():
    chain = runstate.chain
    if chain.tuning:
        t = chain.tuning
        return (
            f"Custom chain: {t['funds']:.0f} starting funds, {t['target']:.0f} units a cycle, damage cap x{t['cap']:.1f}, "
            f"investment costs {t['cost'] * 100:.0f}%. It is left out of records and difficulty achievements. "
            "(The explanations elsewhere on the page still quote the normal numbers.)"
        )
    if not chain.can_tune():
        return "The tuner is only open before the first cycle and before you buy anything. Start a new chain to use it."
    return "Normal rules. Move the sliders and press Use these settings to make this a custom chain."


def render_tuner():
    chain = runstate.chain
    if chain.tuning:
        show_tuner_values(chain.tuning)
    for field in TUNER_FIELDS:
        document.getElementById(f"tuner-{field}-input").disabled = not chain.can_tune()
    document.getElementById("tuner-apply-button").disabled = not chain.can_tune()
    document.getElementById("tuner-reset-button").disabled = not chain.can_tune() or not chain.tuning
    document.getElementById("tuner-status").innerText = tuner_status_text()
