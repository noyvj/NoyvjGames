"""R4-DR / R4-PD panels that sit around the region: the arrival shape picker (DR-6). Pure display plus the actions
their buttons (data-act) run; drift_extras.handle_action() dispatches to them."""

from js import document

from drift_civics import ARRIVAL_SHAPES, set_shape
from drift_model_region import region


def shape_picker_html():
    """Buttons before round 1; afterwards one line naming the pattern, only when it is not the usual one."""
    chosen = region.civics["shape"]
    if not region.can_set_start():
        if chosen == "steady":
            return ""
        return f'<p class="comparison-message">Arrival shape: {ARRIVAL_SHAPES[chosen]["label"]}. {ARRIVAL_SHAPES[chosen]["blurb"]}</p>'
    buttons = "".join(
        f'<button type="button" class="secondary chip{" active" if key == chosen else ""}" data-act="shape:{key}" '
        f'aria-pressed="{"true" if key == chosen else "false"}">{spec["label"]}</button>'
        for key, spec in ARRIVAL_SHAPES.items()
    )
    note = "" if chosen == "steady" else " This shape keeps no personal or tier bests; achievements still count."
    return (
        '<p class="meter-label">Arrival shape (choose before round 1)</p>'
        f'<div class="settings-control-group" role="group" aria-label="Arrival shape">{buttons}</div>'
        f'<p class="comparison-message">{ARRIVAL_SHAPES[chosen]["blurb"]}{note}</p>'
    )


def shape_action(shape):
    if not set_shape(region, shape):
        return ""
    return f'Arrival shape: {ARRIVAL_SHAPES[shape]["label"]}. {ARRIVAL_SHAPES[shape]["blurb"]}'


def _fill(element_id, html):
    element = document.getElementById(element_id)
    element.innerHTML = html
    element.hidden = not html


def render_community():
    _fill("shape-picker", shape_picker_html())
