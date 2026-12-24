"""GE-17: the mystery nodes panel, built in Python at the foot of the skill tree (so index.html does not grow)."""

from js import document

import aftermath_runstate as runstate
from aftermath_mystery import (
    HIDDEN_LABEL, MYSTERY_NODES, MYSTERY_ORDER, mystery_odds_text, mystery_state,
)
from aftermath_persist import _el, save_meta
from aftermath_rules import SKILLS

MYSTERY_BUTTON_IDS = {f"mystery-{key}-buy-button": key for key in MYSTERY_ORDER}


def _make(tag, element_id=None, class_name="", text=""):
    element = document.createElement(tag)
    if element_id:
        element.id = element_id
    if class_name:
        element.className = class_name
    if text:
        element.innerText = text
    return element


def mystery_owned():
    return list(runstate.meta.get("mystery", []))


def buy_mystery(node_id):
    """Spends the node's knowledge and keeps it for good. Returns True when it was bought (False: not revealed, already
    owned or too little knowledge; nothing changes)."""
    if node_id not in MYSTERY_NODES:
        return False
    tree = runstate.skill_tree
    if mystery_state(node_id, mystery_owned(), tree.unlocked, tree.knowledge_points) != "available":
        return False
    tree.knowledge_points -= MYSTERY_NODES[node_id]["cost"]
    runstate.meta["mystery"] = mystery_owned() + [node_id]
    tree.save()
    save_meta()
    return True


def build_mystery_panel():
    """Adds the panel to the foot of #skill-tree once (the page holds no markup for it). Safe to call twice."""
    tree = _el("skill-tree")
    if tree is None or _el("mystery-panel") is not None:
        return
    panel = _make("div", "mystery-panel", "mystery-panel")
    panel.appendChild(_make("p", "mystery-heading", "meter-label", "Mystery nodes"))
    panel.appendChild(_make("p", "mystery-intro", "comparison-message"))
    for key in MYSTERY_ORDER:
        card = _make("div", f"mystery-{key}-card", "mystery-card")
        card.appendChild(_make("p", f"mystery-{key}-title", "mystery-title"))
        card.appendChild(_make("p", f"mystery-{key}-text", "comparison-message"))
        button = _make("button", f"mystery-{key}-buy-button", "secondary")
        button.setAttribute("type", "button")
        card.appendChild(button)
        panel.appendChild(card)
    reset = _el("reset-skill-tree-button")
    insert = getattr(tree, "insertBefore", None)
    if insert is not None and reset is not None:
        insert(panel, reset)
    else:
        tree.appendChild(panel)


def mystery_title(key, state):
    node = MYSTERY_NODES[key]
    if state == "hidden":
        return HIDDEN_LABEL
    return {"owned": f"{node['label']} (owned)", "dormant": f"{node['label']} (owned, resting)"}.get(state, f"{node['label']} (revealed)")


def mystery_text(key, state):
    node = MYSTERY_NODES[key]
    needs = " and ".join(SKILLS[s]["label"] for s in node["prereqs"])
    if state == "hidden":
        return f"Something is hidden here. It wakes when you own {needs}."
    run = runstate.run
    odds = mystery_odds_text(key, run.run_number, len(run.schedule), hidden=run.fog_hides_later())
    if state == "dormant":
        return f"{node['blurb']} It is yours and rests until you own {needs} again. {odds}"
    return f"{node['blurb']} {odds} {node['real_practice']}"


def render_mystery():
    """Redraws each card: '?' with only its needs until the skills are owned, then the name, effect, exact odds and price."""
    intro = _el("mystery-intro")
    if intro is None:
        return
    tree = runstate.skill_tree
    owned = mystery_owned()
    intro.innerText = (
        "Two hidden perks sit beside the skills. They are extras, not skills: they never count toward your skill total, "
        "and what each does is fixed, shown in full once revealed, and never a roll."
    )
    for key in MYSTERY_ORDER:
        state = mystery_state(key, owned, tree.unlocked, tree.knowledge_points)
        node = MYSTERY_NODES[key]
        title, text, button = _el(f"mystery-{key}-title"), _el(f"mystery-{key}-text"), _el(f"mystery-{key}-buy-button")
        if title is not None:
            title.innerText = mystery_title(key, state)
        if text is not None:
            text.innerText = mystery_text(key, state)
        if button is not None:
            button.hidden = state in ("hidden", "owned", "dormant")
            button.disabled = state != "available"
            label = f"Unlock {node['label']} ({node['cost']})" + ("" if state != "short" else f": needs {node['cost'] - tree.knowledge_points} more knowledge")
            button.innerText = label
            button.setAttribute("aria-label", label)
