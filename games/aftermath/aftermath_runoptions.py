"""The Run options panel: reads its controls into a new run and keeps them in step with the live run (GE-24 starting twists)."""

from js import document

import aftermath_runstate as runstate
from aftermath_persist import _el
from aftermath_variants import DEFAULT_TWIST, SURPRISE_TWIST, TWISTS, resolve_twist_choice, twist_for_run_number, twist_text


TWIST_CHOICES = [(key, twist["label"]) for key, twist in TWISTS.items()] + [(SURPRISE_TWIST, "Surprise me (fixed by the run number)")]
RUN_OPTION_IDS = ("twist-select",)  # the controls whose change event applies the options (game.py wires them)
INTRO = (
    "Optional ways to start a run. Pick them before your first event; a run under way keeps what it began with. "
    "Nothing here is required for anything in the game, and none of it is left to chance."
)


def _make(tag, element_id=None, class_name="", text=""):
    element = document.createElement(tag)
    if element_id:
        element.id = element_id
    if class_name:
        element.className = class_name
    if text:
        element.innerText = text
    return element


def _select_row(body, element_id, label, choices):
    row = _make("label", None, "run-option-label", label)
    row.setAttribute("for", element_id)
    select = _make("select", element_id, "preset-select")
    select.setAttribute("aria-label", label)
    for value, text in choices:
        option = _make("option", None, "", text)
        option.setAttribute("value", value)
        select.appendChild(option)
    row.appendChild(select)
    body.appendChild(row)
    return select


def build_run_options():
    """Builds the panel's controls once (the page holds only the empty panel). Safe to call twice."""
    body = _el("run-options-body")
    if body is None:
        return
    body.innerHTML = ""
    body.appendChild(_make("p", None, "progress-code-label", INTRO))
    select = _select_row(body, "twist-select", "Starting twist", TWIST_CHOICES)
    select.value = DEFAULT_TWIST
    blurb = _make("p", "twist-blurb", "comparison-message")
    blurb.setAttribute("aria-live", "polite")
    body.appendChild(blurb)
    status = _make("p", "run-options-status", "comparison-message")
    status.setAttribute("role", "status")
    body.appendChild(status)


def _value(element_id, default=""):
    element = _el(element_id)
    value = getattr(element, "value", "") if element is not None else ""
    return value if isinstance(value, str) and value else default


def next_run_number():
    """The number the next run will have: the live run's own while it is still untouched, else the one after."""
    run = runstate.run
    if run.can_change_options():
        return run.run_number
    return max(run.run_number, runstate.highest_awarded_run) + 1


def apply_run_options(run):
    """Reads the page's option controls into `run`, a run that was just created or is still untouched. A friend's
    challenge run ignores them all (it has the same numbers for everyone)."""
    if run.normalised:
        return
    run.set_twist(resolve_twist_choice(_value("twist-select", DEFAULT_TWIST), run.run_number))


def options_editable():
    """True while the controls mean something: before a run's first action, or between runs (for the next one)."""
    run = runstate.run
    return (run.can_change_options() or run.is_complete()) and not (run.normalised and not run.is_complete())


def _twist_line():
    run = runstate.run
    if options_editable():
        choice = _value("twist-select", DEFAULT_TWIST)
        if choice == SURPRISE_TWIST:
            key = twist_for_run_number(next_run_number())
            return f"Surprise me: run {next_run_number()} gets {twist_text(key)}"
        return twist_text(resolve_twist_choice(choice, next_run_number()))
    return f"This run began with {twist_text(run.twist)}" if run.twist != DEFAULT_TWIST else "This run began with no twist."


def render_run_options():
    """Keeps the Run options controls in step with the live run: locked once the run is under way."""
    run = runstate.run
    select = _el("twist-select")
    if select is None:
        return
    if run.can_change_options() and not run.normalised:
        if not (select.value == SURPRISE_TWIST and run.twist == twist_for_run_number(run.run_number)):
            select.value = run.twist
    editable = options_editable()
    select.disabled = not editable
    blurb = _el("twist-blurb")
    if blurb is not None:
        blurb.innerText = _twist_line()
    status = _el("run-options-status")
    if status is not None:
        parts = [TWISTS[run.twist]["label"]] if run.twist != DEFAULT_TWIST else []
        status.innerText = (
            "Active in this run: " + ", ".join(parts) + "." if parts else "No run options are active in this run."
        )
