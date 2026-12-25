"""The "deck": the newer panels, built from Python so index.html (near its size cap) only holds four empty mounts.

A feature's UI module calls panel(...) at import. build() (from wire_extras_listeners) makes one <details> per panel in
its mount and attaches one delegated listener; render_deck() redraws the notices and the open panels. A button says what
it does with data-action (and data-arg); a text field or select with data-field. An action returning True changed the grid.
"""

from js import document
from pyodide.ffi import create_proxy

from grid_ui import button, panel_open, set_html

PANELS = []  # dicts, in registration order
NOTICES = []  # functions() -> markup for the notice line, or ""
ACTIONS = {}  # action name -> function(arg, value)
_hooks = {}


def panel(panel_id, mount, title, body, static="", summary=None, actions=None):
    """body() -> markup (redrawn when open); static is made once (text inputs live there); summary() -> heading text.
    Registering an id that is waiting as a placeholder (lazy_panel) fills it in where it stands."""
    spec = {"id": panel_id, "mount": mount, "title": title, "body": body, "static": static, "summary": summary}
    waiting = next((known for known in PANELS if known["id"] == panel_id), None)
    ACTIONS.update(actions or {})
    if waiting is None:
        PANELS.append(spec)
        return
    waiting.pop("load", None)
    waiting.update(spec)
    if static and "changed" in _hooks:
        document.getElementById(f"{panel_id}-static").innerHTML = static


def lazy_panel(panel_id, mount, title, after, load):
    """A placeholder for a panel whose module has not been loaded: load(spec) runs when it is opened."""
    spec = {"id": panel_id, "mount": mount, "title": title, "body": None, "static": "", "summary": None, "load": load}
    PANELS.insert(1 + next((i for i, known in enumerate(PANELS) if known["id"] == after), len(PANELS) - 1), spec)


def notice(function):
    NOTICES.append(function)
    return function


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def btn(action, label, arg="", disabled=False, pressed=None):
    extra = f' data-arg="{esc(arg)}"'
    if pressed is not None:
        extra += f' aria-pressed="{"true" if pressed else "false"}"'
    return button(action, label, disabled, "", extra)


def para(text, cls="comparison-message"):
    return f'<p class="{cls}">{text}</p>'


def _attribute(target, name):
    if target is None or not hasattr(target, "getAttribute"):
        return None
    value = target.getAttribute(name)
    return None if value is None else str(value)


def handle(event):
    """One event from a panel or the notice line."""
    kind = str(getattr(event, "type", "click"))
    target = getattr(event, "target", None)
    field = _attribute(target, "data-field")
    if kind in ("input", "change") and field:
        is_box = _attribute(target, "type") == "checkbox"
        value = bool(target.checked) if is_box else str(target.value)
        function = ACTIONS.get("field:" + field)
        if function:
            function(_attribute(target, "data-arg") or "", value)
            if kind == "change":
                _hooks["changed"](False)
        return
    if kind == "keydown" and field and str(getattr(event, "key", "")) == "Enter":
        name = _attribute(target, "data-enter")
    elif kind == "click":
        name = _attribute(target, "data-action")
    else:
        return
    function = ACTIONS.get(name)
    if not function:
        return
    arg = _attribute(target, "data-arg") or ""
    changed = function(arg, str(getattr(target, "value", "")) if field else "")
    _hooks["changed"](bool(changed))
    if kind == "click":
        _refocus(name, arg)


def _refocus(name, arg):
    """A redrawn panel replaces its buttons: put keyboard focus back on the one that was pressed."""
    query = getattr(document, "querySelector", None)
    if query is None or '"' in arg or "\\" in arg:
        return
    again = query(f'.deck-panel [data-action="{name}"][data-arg="{arg}"]:not([disabled])')
    if again is not None:
        again.focus()


def _listen(element):
    proxy = create_proxy(handle)
    for event_name in ("click", "change", "input", "keydown"):
        element.addEventListener(event_name, proxy)


def redraw_page():
    """Redraw the whole page from a callback that finishes later (a confirm dialog)."""
    if "changed" in _hooks:
        _hooks["changed"](True)


def build(on_change):
    """Make every registered panel. on_change(changed) redraws the page after an action."""
    _hooks["changed"] = on_change
    for spec in PANELS:
        details = document.createElement("details")
        details.id = spec["id"]
        details.className = "section deck-panel"
        for tag, suffix, markup in (("summary", "summary", ""), ("div", "static", spec["static"]), ("div", "body", "")):
            child = document.createElement(tag)
            child.id = f"{spec['id']}-{suffix}"
            if markup:
                child.innerHTML = markup
            if suffix == "summary":
                child.innerText = spec["title"]
            details.appendChild(child)
        _listen(details)
        details.addEventListener("toggle", create_proxy(lambda event=None, spec=spec: toggled(spec)))
        document.getElementById(spec["mount"]).appendChild(details)
    _listen(document.getElementById("deck-notices"))


def toggled(spec):
    """A panel was opened or closed. Only this (never a redraw) starts a load, so a failed one is not retried on a loop."""
    if "load" not in spec:
        draw(spec)
    elif panel_open(spec["id"]):
        spec["load"](spec)


def draw(spec):
    if "changed" not in _hooks or "load" in spec:
        return
    if spec["summary"]:
        document.getElementById(f"{spec['id']}-summary").innerText = spec["summary"]()
    if panel_open(spec["id"]):
        set_html(f"{spec['id']}-body", spec["body"]())


def open_panel(arg, value):
    """A notice's "show me" button: open the panel it names."""
    element = document.getElementById(arg)
    element.open = True
    for spec in PANELS:
        if spec["id"] == arg:
            draw(spec)
    if hasattr(element, "scrollIntoView"):
        element.scrollIntoView()


ACTIONS["open-panel"] = open_panel


def render_deck():
    if "changed" not in _hooks:  # before setup() has built the panels
        return
    for spec in PANELS:
        draw(spec)
    set_html("deck-notices", "".join(f'<div class="deck-notice">{markup}</div>' for markup in (n() for n in NOTICES) if markup))
