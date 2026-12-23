"""The Run options block of the start-of-chain picker (H-25 chain size; the sandbox tuner and other start options
build their controls here too). The controls are built in Python into the small empty #run-options-body so
index.html stays small (the same pattern as Aftermath's Run options). Rules live on ChainState; click handlers are
in loop_handlers.py."""

from js import document

import loop_runstate as runstate
from loop_rules import CHAIN_SIZES, DEFAULT_CHAIN_SIZE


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
    if runstate.chain.size == DEFAULT_CHAIN_SIZE:
        return ""
    return f" ({size_label().lower()} chain)"


def size_status_text():
    chain = runstate.chain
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


def render_run_options():
    for size in CHAIN_SIZES:
        button = document.getElementById(f"chain-size-{size}-button")
        chosen = runstate.chain.size == size
        button.setAttribute("aria-pressed", "true" if chosen else "false")
        if chosen:
            button.classList.add("selected")
        else:
            button.classList.remove("selected")
        button.disabled = not runstate.chain.can_choose_mode() and not chosen
    document.getElementById("chain-size-status").innerText = size_status_text()
