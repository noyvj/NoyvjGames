"""Made for you: looks and company. R4-PN-4, the Moonlit farm look (a dark sky, soft lamps and still fireflies). Looks are
a per-device preference, not part of the save, and only mine.css draws them. Nothing here moves or changes a plot.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import ui_button
from champ_mine import STRIP, register_tool
from champ_util import _element, pref_get, pref_set


PREF_LOOK = "champ-mine-look"
# key -> (name, what it says about itself); "" is the usual farm
LOOKS = {
    "": ("Usual farm", "The farm as your visual style draws it."),
    "moonlit": ("Moonlit", "A dark night sky, soft lamps and fireflies."),
}


def farm_look():
    value = pref_get(PREF_LOOK, "")
    return value if value in LOOKS else ""


def set_farm_look(look):
    if look in LOOKS:
        pref_set(PREF_LOOK, look)


def _apply_look(strip):
    _element("farm").setAttribute("data-look", farm_look() or "usual")
    return False


def _render_looks(body):
    chosen = farm_look()
    for key, (name, about) in LOOKS.items():
        button = ui_button(f"{name}: {about}", lambda k=key: set_farm_look(k), f"looks-{key or 'usual'}-button")
        button.setAttribute("aria-pressed", "true" if key == chosen else "false")
        body.appendChild(button)


STRIP.append(_apply_look)
register_tool("looks", "Farm looks", "🌙", "Looks and friends", _render_looks,
              note="Another look for the farm grid. Saved to this browser only.")
