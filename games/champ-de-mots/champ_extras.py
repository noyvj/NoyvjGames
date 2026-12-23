"""The small-panel kit: panels built in Python into empty containers, so index.html (near its size cap) stays small.
A feature calls register_extra(key, ...) once; index.html holds only an empty `<section id="KEY-panel" hidden>` and a
`<button id="KEY-toggle-button">`. This module draws the heading, the body the feature supplies and a Close button,
and wires the toggle. Used by the error detective, cloze stories, the study timer and the other L-section tools.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from js import document
from pyodide.ffi import create_proxy

from champ_util import _element


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

EXTRAS = {}      # key -> spec dict (title, icon, render_body, growth_note, available, on_open, on_close)
OPEN = set()     # keys of the panels that are open now
_PROXIES = {}    # key -> proxies made by the last draw of that panel (destroyed before the next draw)
_BUILDING = []   # the key being drawn right now (ui_button files its proxy under it)

NO_GROWTH_NOTE = "Does not grow plots: this practice counts toward your practice score only, never a plot's schedule."


def register_extra(key, title, icon, render_body, growth_note=NO_GROWTH_NOTE, available=None, on_open=None,
                   on_close=None, toggle_label=None):
    """Add a panel. render_body(body) fills the empty `body` element; available() may return (ok, reason)."""
    EXTRAS[key] = {
        "title": title, "icon": icon, "render_body": render_body, "growth_note": growth_note,
        "available": available, "on_open": on_open, "on_close": on_close, "toggle_label": toggle_label,
    }
    _PROXIES.setdefault(key, [])


def is_open(key):
    return key in OPEN


def open_extra(key):
    if key not in EXTRAS:
        return False
    if key not in OPEN:
        OPEN.add(key)
        hook = EXTRAS[key]["on_open"]
        if hook is not None:
            hook()
    return True


def close_extra(key):
    if key in OPEN:
        OPEN.discard(key)
        hook = EXTRAS[key]["on_close"]
        if hook is not None:
            hook()


def toggle_extra(key):
    if key in OPEN:
        close_extra(key)
    else:
        open_extra(key)


def _make_toggle_handler(key):
    def handler(event=None):
        toggle_extra(key)
        render()
    return handler


def ui_text(tag, text, cls=None):
    element = document.createElement(tag)
    element.innerText = text
    if cls:
        element.className = cls
    return element


def ui_button(text, handler, button_id=None, cls="secondary", disabled=False):
    """A button whose click runs handler() and then redraws the page (so every tool stays in step with the farm)."""
    button = document.createElement("button")
    button.innerText = text
    button.className = cls
    button.setAttribute("type", "button")
    if button_id:
        button.id = button_id
    button.disabled = bool(disabled)

    def clicked(event=None):
        handler()
        render()

    proxy = create_proxy(clicked)
    button.addEventListener("click", proxy)
    if _BUILDING:
        _PROXIES[_BUILDING[-1]].append(proxy)
    return button


def _focused_id():
    try:
        active = document.activeElement
        return str(active.id) if active is not None and active.id else ""
    except Exception:
        return ""


def _restore_focus(element_id):
    if not element_id:
        return
    try:
        target = document.getElementById(element_id)
        if target is not None:
            target.focus()
    except Exception:
        pass


def _destroy(key):
    for proxy in _PROXIES.get(key, []):
        try:
            proxy.destroy()
        except Exception:
            pass
    _PROXIES[key] = []


def _draw(key, spec, panel):
    _destroy(key)
    panel.innerHTML = ""
    panel.className = "section practice extras-panel"
    panel.setAttribute("aria-label", spec["title"])
    panel.appendChild(ui_text("h2", f"{spec['icon']} {spec['title']}", "extras-heading"))
    if spec["growth_note"]:
        note = ui_text("p", spec["growth_note"], "growth-marker")
        note.setAttribute("data-growth", "none")
        panel.appendChild(note)
    body = document.createElement("div")
    body.className = "extras-body"
    body.id = f"{key}-body"
    _BUILDING.append(key)
    try:
        spec["render_body"](body)
        panel.appendChild(body)
        panel.appendChild(ui_button("Close", lambda: close_extra(key), f"{key}-close-button", "secondary practice-close"))
    finally:
        _BUILDING.pop()


def render_extras():
    focus_id = _focused_id()
    for key, spec in EXTRAS.items():
        toggle = _element(f"{key}-toggle-button")
        panel = _element(f"{key}-panel")
        ok, reason = (True, "")
        if spec["available"] is not None:
            ok, reason = spec["available"]()
        toggle.disabled = not ok and key not in OPEN
        toggle.title = reason if not ok else ""
        closed_label = spec["toggle_label"]() if spec["toggle_label"] is not None else f"{spec['icon']} {spec['title']}"
        toggle.innerText = f"Close {spec['title'].lower()}" if key in OPEN else closed_label
        if key not in OPEN:
            if not panel.hidden:
                _destroy(key)
                panel.innerHTML = ""
            panel.hidden = True
            continue
        panel.hidden = False
        _draw(key, spec, panel)
    _restore_focus(focus_id)


def setup_extras():
    for key in EXTRAS:
        _element(f"{key}-toggle-button").addEventListener("click", create_proxy(_make_toggle_handler(key)))
