"""R4-PC-1: wildlife rescue. Clearing a plot that had wildlife displaces its animal, which waits (for as long as you
like) until you tap it and then tap any mature plot. The first rescue of each kind earns its shelter badge (browser
storage). Nothing is timed and nothing can be lost."""

import json

from js import document
from pyodide.ffi import create_proxy

import canopy_runstate as runstate
from canopy_forestlog import WILDLIFE_SPECIES, wildlife_species_for_plot
from canopy_helpers import _announce, _el, _gb_toast, _log_event, _plot_ref, event_listeners
from canopy_journal import grove_add, grove_count, grove_get
from canopy_rules import _is_mature_standing

RESCUE_WAITING_MAX = 80
SHELTERS_KEY = "shelters"  # browser storage (grove): the kinds rescued so far

rescue_waiting = []  # plot indices the waiting animals came from (the save's "rescue" key)
rescue_hand = {"at": None}  # position in rescue_waiting of the animal picked up
_strip = {"shown": None}
_strip_proxies = []


def _rescue_listener(kind, index):
    if kind == "displaced" and len(rescue_waiting) < RESCUE_WAITING_MAX:
        rescue_waiting.append(index)
        _announce(f"A {wildlife_species_for_plot(index)[1]} left {_plot_ref(index)} and is waiting for a new home. "
                  "Pick it up above the forest when you like, then choose a mature plot.")


event_listeners.append(_rescue_listener)


def reset_rescue():
    rescue_waiting.clear()
    rescue_hand["at"] = None


def forget_displaced(index):
    """The clear was undone: that animal never had to leave."""
    for at in range(len(rescue_waiting) - 1, -1, -1):
        if rescue_waiting[at] == index:
            del rescue_waiting[at]
            rescue_hand["at"] = None
            return


def pick_up_animal(at):
    """Picks up a waiting animal, or puts it back down when it is already in hand."""
    if not 0 <= at < len(rescue_waiting):
        return False
    rescue_hand["at"] = None if rescue_hand["at"] == at else at
    if rescue_hand["at"] is not None:
        _announce(f"Carrying the {wildlife_species_for_plot(rescue_waiting[at])[1]}. Choose any mature plot.")
    return True


def held_animal():
    """(icon, name) of the animal in hand, or None."""
    at = rescue_hand["at"]
    return wildlife_species_for_plot(rescue_waiting[at]) if at is not None and at < len(rescue_waiting) else None


def can_shelter(plot):
    return not plot.blocked and _is_mature_standing(plot)


def place_held_animal(index):
    """Called when a plot is chosen: rehomes the animal in hand if that plot is mature. Returns True when it did."""
    animal = held_animal()
    if animal is None or not 0 <= index < len(runstate.plots):
        return False
    icon, name = animal
    if not can_shelter(runstate.plots[index]):
        _announce(f"The {name} needs a mature plot. It is happy to wait.")
        return False
    del rescue_waiting[rescue_hand["at"]]
    rescue_hand["at"] = None
    first = name not in grove_get(SHELTERS_KEY, [])
    grove_add(SHELTERS_KEY, name)
    grove_count("rescues")
    _log_event("rescue", f"{icon} The {name} settled at {_plot_ref(index)}", index)
    if first:
        _gb_toast(f"{icon} Shelter badge: {name}")
    return True


def shelter_badges():
    have = grove_get(SHELTERS_KEY, [])
    have = have if isinstance(have, list) else []
    return [{"icon": icon, "name": name, "have": name in have} for icon, name in WILDLIFE_SPECIES]


def rescue_json():
    """For the Activities panel."""
    count = grove_get("rescues", 0)
    return json.dumps({"badges": shelter_badges(), "waiting": len(rescue_waiting),
                       "rescues": count if isinstance(count, int) else 0})


def rescue_state_fields():
    return {"rescue": list(rescue_waiting)} if rescue_waiting else {}


def load_rescue_state(data):
    reset_rescue()
    saved = data.get("rescue")
    for index in saved if isinstance(saved, list) else []:
        if isinstance(index, int) and not isinstance(index, bool) and 0 <= index < len(runstate.plots):
            rescue_waiting.append(index)
    del rescue_waiting[RESCUE_WAITING_MAX:]


def render_rescue_strip(redraw):
    """The waiting animals above the forest. Rebuilt only when they change, so keyboard focus is kept."""
    strip = _el("rescue-strip")
    if strip is None:
        return
    ready = any(can_shelter(plot) for plot in runstate.plots)
    shown = (tuple(rescue_waiting), rescue_hand["at"], ready)
    if shown == _strip["shown"]:
        return
    _strip["shown"] = shown
    strip.hidden = not rescue_waiting
    strip.innerHTML = ""
    for proxy in _strip_proxies:
        proxy.destroy()
    _strip_proxies.clear()
    if not rescue_waiting:
        return
    words = document.createElement("p")
    held = held_animal()
    words.innerText = (f"Carrying the {held[1]}: choose a mature plot." if held
                       else "Waiting for a new home. Tap an animal, then a mature plot. No hurry.")
    if not ready:
        words.innerText += " No plot is mature yet, so they are resting here until one is."
    strip.appendChild(words)
    for at, source in enumerate(rescue_waiting):
        icon, name = wildlife_species_for_plot(source)
        button = document.createElement("button")
        button.id = f"rescue-animal-{at}"
        button.className = "secondary rescue-animal"
        button.setAttribute("type", "button")
        button.setAttribute("aria-pressed", "true" if rescue_hand["at"] == at else "false")
        button.innerText = f"{icon} {name}"
        button.title = f"The {name} from {_plot_ref(source)}"

        def pick(event, chosen=at):
            pick_up_animal(chosen)
            redraw()
            held_button = _el(f"rescue-animal-{chosen}")
            if held_button is not None and hasattr(held_button, "focus"):
                held_button.focus()

        proxy = create_proxy(pick)
        _strip_proxies.append(proxy)
        button.addEventListener("click", proxy)
        strip.appendChild(button)
