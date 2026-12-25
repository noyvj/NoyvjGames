"""The Robot caretakers panel (R4-PO-4): commission, name and collect the helpers of the last eras."""

from js import document

import caretakers
import sim

import continuum_runstate as runstate
from continuum_base import _resting

render = None  # placeholder: continuum_renderer fills this in when it is imported (it comes later)


def caretakers_after_season(effects):
    """Called by the season loop: the helpers do their jobs (they rest in a Look Back, a challenge or a case)."""
    if runstate.campaign.revisiting is None and not _resting():
        caretakers.after_season(runstate.campaign.ui, runstate.state, runstate.state.food_storage_capacity(effects))


def _cost_text(model):
    price = caretakers.cost(model)
    return f"{price['materials']:g} materials, {price['tools']:g} tools, {price['knowledge']:g} knowledge"


def _html_escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _body_html():
    helpers = caretakers.owned(runstate.campaign.ui)
    rows = []
    for model, (label, era, _default, job, _change) in caretakers.MODELS.items():
        if model in helpers:
            rows.append(f'<li><strong>{_html_escape(helpers[model])}</strong>, {label}: {job} each season. '
                        f'<button type="button" class="secondary" data-act="rename:{model}">Rename {label}</button></li>')
        elif caretakers.arrived(model, runstate.state.era):
            off = "" if caretakers.can_commission(runstate.campaign.ui, runstate.state, model) else " disabled"
            rows.append(f"<li>{label}: {job} each season. Costs {_cost_text(model)}. "
                        f'<button type="button" class="secondary" data-act="commission:{model}"{off}>'
                        f"Commission {label}</button></li>")
        else:
            rows.append(f"<li>{label}: arrives in the {sim.ERA_LABEL[era]} era.</li>")
    return (f"<p>{len(helpers)} of {len(caretakers.MODELS)} models collected. Type a name above before you commission "
            f'or rename one.</p><ul class="caretaker-list">{"".join(rows)}</ul>')


def update_caretakers_panel():
    panel = document.getElementById("caretakers-panel")
    toggle = document.getElementById("caretakers-toggle-button")
    panel.hidden = not runstate.caretakers_open
    toggle.setAttribute("aria-expanded", "true" if runstate.caretakers_open else "false")
    if not runstate.caretakers_open:
        return
    body = document.getElementById("caretakers-body")
    html = _body_html()
    if body.innerHTML != html:
        body.innerHTML = html


def on_toggle_caretakers(event=None):
    runstate.caretakers_open = not runstate.caretakers_open
    update_caretakers_panel()


def on_caretakers_click(event=None):
    try:
        node = event.target.closest("[data-act]")
        kind, _, model = str(node.getAttribute("data-act")).partition(":")
    except Exception:  # noqa: BLE001 -- a click on empty space
        return
    field = document.getElementById("caretaker-name-input")
    name = str(getattr(field, "value", "") or "")
    if kind == "commission":
        done = caretakers.commission(runstate.campaign.ui, runstate.state, model, name)
    elif kind == "rename":
        done = caretakers.rename(runstate.campaign.ui, model, name)
    else:
        return
    if done:
        field.value = ""
        render()
