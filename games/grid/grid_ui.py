"""Small page helpers for panels that are built from Python into an empty container (index.html is near its size cap).
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

set_html() writes a container only when its markup really changed (so a redraw does not rebuild what did not move), and
panel_open() says whether a <details> panel is open: a closed panel's body is not worth building.
"""

from js import document

_written = {}  # element id -> the markup last written into it


def set_html(element_id, html):
    """Write html into the element, only if it is not what is already there. Returns True when it wrote."""
    element = document.getElementById(element_id)
    if _written.get(element_id) == html and element.innerHTML != "":
        return False
    element.innerHTML = html
    _written[element_id] = html
    return True


def panel_open(element_id):
    """False only for a <details> that is closed (an element with no open state counts as open)."""
    return getattr(document.getElementById(element_id), "open", True) is not False


def action_of(event, attribute="data-action"):
    """The data-action of the button a delegated click came from, or None."""
    target = getattr(event, "target", None)
    if target is None or not hasattr(target, "getAttribute"):
        return None
    return target.getAttribute(attribute)


def button(action, label, disabled=False, title="", extra=""):
    """One delegated-click button as markup. label and title must already be safe to put in markup."""
    off = " disabled" if disabled else ""
    tip = f' title="{title}"' if title else ""
    return f'<button type="button" class="secondary" data-action="{action}"{off}{tip}{extra}>{label}</button>'
