"""Personal mnemonics (L-13): a short memory sticker of the player's own for any plot, shown after a missed answer, with a
starter suggested from what the game already knows about the miss (the word in pieces, look-alike words). Stickers are
saved only once one is written; they never change a plot's schedule and never cost anything.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from js import document
from pyodide.ffi import create_proxy

from champ_model import state
from champ_grading import weeds_confusions_for
from champ_leech import chunk_text
from champ_util import _element


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

STICKER_LIMIT = 300
STICKER_MAX_CHARS = 140
stickers = {}  # plot_id -> text; changed in place only
sticker_ui = {"editing": "", "draft": "", "key": None, "proxies": []}


def _clean(text):
    return " ".join(str(text).split())[:STICKER_MAX_CHARS]


def get_sticker(plot_id):
    return stickers.get(plot_id, "")


def set_sticker(plot_id, text):
    """Save (or, for empty text, remove) a sticker; False when the plot is unknown or the book is full."""
    if plot_id not in state.plots_by_id:
        return False
    text = _clean(text)
    if not text:
        stickers.pop(plot_id, None)
        return True
    if plot_id not in stickers and len(stickers) >= STICKER_LIMIT:
        return False
    stickers[plot_id] = text
    return True


def remove_sticker(plot_id):
    stickers.pop(plot_id, None)


def _validated_stickers(raw):
    if not isinstance(raw, dict):
        return {}
    clean = {}
    for plot_id, text in raw.items():
        if isinstance(plot_id, str) and plot_id in state.plots_by_id and isinstance(text, str) and _clean(text):
            clean[plot_id] = _clean(text)
        if len(clean) >= STICKER_LIMIT:
            break
    return clean


def load_stickers(raw):
    value = _validated_stickers(raw)
    stickers.clear()
    stickers.update(value)


def stickers_state():
    """What get_state() writes: the stickers, only once there is one."""
    return dict(stickers)


def suggest_sticker(plot):
    """A starter the player finishes: the word and its meaning, in pieces, plus any look-alike words the game
    knows it gets mixed up with. Built only from the plot's own data, never invented."""
    item = plot.items[0]
    fr = str(item.get("fr") or item.get("prompt") or plot.label)
    en = str(item.get("en") or item.get("answer") or "")
    parts = [f"{fr} = {en}." if en else f"{fr}."]
    pieces = chunk_text(fr)
    if pieces and pieces != fr:
        parts.append(f"In pieces: {pieces}.")
    mixups = weeds_confusions_for(plot)
    if mixups:
        parts.append("Not " + " or ".join(mixups) + ".")
    parts.append("My hook:")
    return _clean(" ".join(parts) + " ")


def _destroy_sticker_proxies():
    for proxy in sticker_ui["proxies"]:
        proxy.destroy()
    sticker_ui["proxies"] = []


def _button(box, text, handler, button_id):
    button = document.createElement("button")
    button.className = "secondary"
    button.id = button_id
    button.innerText = text
    button.setAttribute("type", "button")
    proxy = create_proxy(handler)
    button.addEventListener("click", proxy)
    sticker_ui["proxies"].append(proxy)
    box.appendChild(button)
    return button


def _text(box, text, cls="practice-blurb-line"):
    line = document.createElement("p")
    line.className = cls
    line.innerText = text
    box.appendChild(line)
    return line


def _begin_edit(plot_id, draft):
    sticker_ui["editing"] = plot_id
    sticker_ui["draft"] = draft
    sticker_ui["key"] = None
    render()


def _save(plot_id):
    set_sticker(plot_id, _element("practice-sticker-input").value)
    sticker_ui["editing"] = ""
    sticker_ui["key"] = None
    render()


def _make_save_handler(plot_id):
    def handler(event=None):
        _save(plot_id)
    return handler


def _on_key(plot_id):
    def handler(event=None):
        if getattr(event, "key", "") == "Enter":
            _save(plot_id)
    return handler


def _make_start_handler(plot_id, draft):
    def handler(event=None):
        _begin_edit(plot_id, draft)
    return handler


def _make_remove_handler(plot_id):
    def handler(event=None):
        remove_sticker(plot_id)
        sticker_ui["editing"] = ""
        sticker_ui["key"] = None
        render()
    return handler


def render_sticker_box(plot, wrong):
    """Fill #practice-sticker for the plot just missed (`wrong` True); hidden otherwise. The box is only rebuilt when
    what it shows changes, so a half-typed sticker survives the page's other redraws."""
    box = _element("practice-sticker")
    if plot is None or not wrong:
        if not box.hidden or sticker_ui["key"] is not None:
            _destroy_sticker_proxies()
            box.innerHTML = ""
            sticker_ui["key"] = None
            sticker_ui["editing"] = ""
        box.hidden = True
        return
    text = get_sticker(plot.plot_id)
    editing = sticker_ui["editing"] == plot.plot_id
    key = (plot.plot_id, text, editing)
    box.hidden = False
    if sticker_ui["key"] == key:
        return
    sticker_ui["key"] = key
    _destroy_sticker_proxies()
    box.innerHTML = ""
    _text(box, "Your memory sticker", "practice-blurb-line sticker-title")
    if editing:
        label = document.createElement("label")
        label.setAttribute("for", "practice-sticker-input")
        label.className = "practice-blurb-line"
        label.innerText = f"Write your own hook for {plot.label} (picture it, rhyme it, link it to a word you know):"
        box.appendChild(label)
        field = document.createElement("input")
        field.id = "practice-sticker-input"
        field.setAttribute("type", "text")
        field.setAttribute("maxlength", str(STICKER_MAX_CHARS))
        field.value = sticker_ui["draft"]
        proxy = create_proxy(_on_key(plot.plot_id))
        field.addEventListener("keydown", proxy)
        sticker_ui["proxies"].append(proxy)
        box.appendChild(field)
        _button(box, "Save sticker", _make_save_handler(plot.plot_id), "practice-sticker-save-button")
        return
    if text:
        _text(box, text, "practice-blurb-line sticker-text")
        _button(box, "Edit", _make_start_handler(plot.plot_id, text), "practice-sticker-edit-button")
        _button(box, "Remove", _make_remove_handler(plot.plot_id), "practice-sticker-remove-button")
    else:
        _text(box, "You have not written a sticker for this one yet. A hook in your own words sticks best.")
        _button(
            box, "Write a sticker (with a starter)", _make_start_handler(plot.plot_id, suggest_sticker(plot)),
            "practice-sticker-write-button",
        )
