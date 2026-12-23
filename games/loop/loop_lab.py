"""GH-4 Loop Lab: meta-progression. Finished chains earn Patents (career_lab in loop_career.py); a skill tree
(LAB_TREE, rules in shared/skill_tree.py, drawn by shared/skill-tree.js through loop-lab.js) spends them to unlock
options a later chain may opt into: starting funds, two investment variants and a fourth investment slot."""

import json

import skill_tree
from js import document
from pyodide.ffi import create_proxy

import loop_runstate as runstate
from loop_career import career_lab
from loop_rules import LAB_BAY, LAB_FUND_STEPS, LAB_TREE, LAB_VARIANTS


def lab_owned():
    return career_lab["owned"]


def lab_has(node_id):
    return node_id in career_lab["owned"]


def lab_points_left():
    return skill_tree.points_left(LAB_TREE, career_lab["owned"], career_lab["patents"])


def lab_buy(node_id):
    """Spends patents on one node (the page's tree calls this). Returns True when something was bought."""
    result = skill_tree.buy(LAB_TREE, career_lab["owned"], str(node_id), career_lab["patents"])
    if not result["ok"]:
        return False
    career_lab["owned"] = result["owned"]
    return True


def lab_fund_bonus():
    """The extra starting funds the best owned funds node gives (0 with none)."""
    return max([bonus for node, bonus in LAB_FUND_STEPS.items() if lab_has(node)], default=0)


def lab_tree_json():
    return json.dumps({"tree": LAB_TREE, "owned": list(career_lab["owned"]), "earned": career_lab["patents"]})


def lab_status_text():
    total = career_lab["patents"]
    if not total and not career_lab["owned"]:
        return (
            "No patents yet. Finish a chain (Start New Chain or Franchise) after closing its loop to earn them: 2, or 3 "
            "for closing early. A chain that only reached half circular after five cycles earns 1."
        )
    return f"Patents: {lab_points_left()} to spend, {total} earned in all. Options are chosen per chain, below."


def bay_note():
    return (
        f"{LAB_BAY['label']}: {LAB_BAY['cost']} funds each, supplies {LAB_BAY['supply']:.0f} units a cycle "
        f"(counted with reuse), {LAB_BAY['max']} at most. You have {runstate.chain.lab_bay}."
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


def build_lab(on_funds, on_variant, on_bay):
    """Makes the controls once into the empty #lab-body."""
    body = document.getElementById("lab-body")
    body.innerHTML = ""
    body.appendChild(_element("p", "", "comparison-message", "lab-status"))
    row = _element("div", "", "goods-category-buttons")
    buttons = [("lab-funds-button", on_funds)]
    buttons += [(f"lab-variant-{m}-button", on_variant(m)) for m in LAB_VARIANTS]
    buttons.append(("lab-bay-button", on_bay))
    for element_id, handler in buttons:
        button = _element("button", "", "secondary goods-category-button", element_id)
        button.setAttribute("type", "button")
        button.addEventListener("click", create_proxy(handler))
        row.appendChild(button)
    body.appendChild(row)
    body.appendChild(_element("p", "", "comparison-message", "lab-bay-note"))


def _show_button(element_id, visible, text, pressed=None, enabled=True):
    button = document.getElementById(element_id)
    button.hidden = not visible
    button.innerText = text
    button.disabled = not enabled
    if pressed is not None:
        button.setAttribute("aria-pressed", "true" if pressed else "false")
        if pressed:
            button.classList.add("selected")
        else:
            button.classList.remove("selected")


def render_lab():
    chain = runstate.chain
    start = chain.can_tune()  # funds and variants are chosen before the first cycle and before buying anything
    document.getElementById("lab-summary").innerText = f"\U0001F9EA Loop Lab ({lab_points_left()} patents to spend)"
    document.getElementById("lab-status").innerText = lab_status_text()
    bonus = lab_fund_bonus()
    _show_button(
        "lab-funds-button", bool(bonus) or bool(chain.lab_funds), f"Start with +{chain.lab_funds or bonus} funds",
        pressed=bool(chain.lab_funds), enabled=start,
    )
    for measure, spec in LAB_VARIANTS.items():
        on = measure in chain.lab_variants
        _show_button(
            f"lab-variant-{measure}-button", lab_has(spec["node"]) or on,
            f"{spec['label']} instead ({spec['cost']}, {spec['supply']:g} units)", pressed=on, enabled=start,
        )
    bay = lab_has(LAB_BAY["node"]) or chain.lab_bay > 0
    cost = chain.bay_cost()
    _show_button(
        "lab-bay-button", bay, f"Add a {LAB_BAY['label']} ({cost})",
        enabled=lab_has(LAB_BAY["node"]) and chain.lab_bay < LAB_BAY["max"] and chain.funds >= cost,
    )
    note = document.getElementById("lab-bay-note")
    note.hidden = not bay
    note.innerText = bay_note()
    _draw_tree()


def _draw_tree():
    try:
        from js import window  # noqa: PLC0415 -- the page only
        window.loopLabTree(lab_tree_json())
    except (ImportError, AttributeError):
        pass
