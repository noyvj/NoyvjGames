"""Made for you: looks and company. R4-PN-4, the Moonlit farm look (a dark sky, soft lamps and still fireflies); R4-PN-17, the
Hydroponic bay (a dark space-station garden tended by little robots); R4-PN-8, a silent
watering-can robot whose eyes react when plots grow or wilt; R4-PN-18, the crow, an optional dry, dark bird; R4-PN-27, the calm farm (no goals, golden plot or combos on show). Looks are a per-device preference, not part of the save, and only mine.css draws them. Nothing here moves or changes a plot.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import ui_button, ui_text
from champ_mine import STRIP, register_tool
from champ_model import is_wilting, state
from champ_points import practice_score
from champ_util import _element, pref_get, pref_set
from champ_watering import water_listeners


PREF_LOOK = "champ-mine-look"
# key -> (name, what it says about itself); "" is the usual farm
LOOKS = {
    "": ("Usual farm", "The farm as your visual style draws it."),
    "moonlit": ("Moonlit", "A dark night sky, soft lamps and fireflies."),
    "hydroponic": ("Hydroponic bay", "A space-station garden with grow lights and tending robots."),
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


# --- R4-PN-8: the silent watering-can robot ---------------------------------

PREF_ROBOT = "champ-mine-robot"
robot = {"grew": None}  # the farm day a plot was last watered, this session
# mood -> (eyes, what the caption says)
ROBOT_MOODS = {
    "calm": ('<circle cx="24" cy="30" r="4" fill="#7ff0ff"/><circle cx="40" cy="30" r="4" fill="#7ff0ff"/>',
             "The robot is watching the farm."),
    "grow": ('<path d="M19 32 L24 26 L29 32 M35 32 L40 26 L45 32" fill="none" stroke="#9dffb0" stroke-width="3"/>',
             "The robot's eyes curve up: something grew."),
    "wilt": ('<path d="M19 28 L29 33 M45 28 L35 33" fill="none" stroke="#ffd27a" stroke-width="3"/>'
             '<circle cx="24" cy="34" r="2" fill="#ffd27a"/><circle cx="40" cy="34" r="2" fill="#ffd27a"/>',
             "The robot's eyes droop: some plots are wilting."),
}


def note_growth(plot, kind):
    robot["grew"] = state.current_day


def robot_mood():
    if robot["grew"] == state.current_day:
        return "grow"
    if any(is_wilting(p, state.current_day) for p in state.plots):
        return "wilt"
    return "calm"


def robot_on():
    return pref_get(PREF_ROBOT, "1") != "0"


def robot_svg(mood):
    return ('<svg viewBox="0 0 84 64" width="63" height="48" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">'
            '<rect x="12" y="16" width="40" height="34" rx="9" fill="#7c8aa5" stroke="#3b465e" stroke-width="2"/>'
            '<rect x="17" y="21" width="30" height="20" rx="6" fill="#152033"/>'
            '<path d="M52 24 L74 14 L78 22 L52 40 Z" fill="#7c8aa5" stroke="#3b465e" stroke-width="2"/>'
            '<path d="M12 24 Q0 30 12 42" fill="none" stroke="#3b465e" stroke-width="4"/>'
            '<rect x="28" y="8" width="8" height="8" fill="#3b465e"/>'
            '<circle cx="21" cy="55" r="6" fill="#3b465e"/><circle cx="43" cy="55" r="6" fill="#3b465e"/>'
            + ROBOT_MOODS[mood][0] + "</svg>")


def _strip_robot(strip):
    if not robot_on():
        return False
    mood = robot_mood()
    box = ui_text("div", "", "mine-companion")
    box.id = "mine-robot"
    box.setAttribute("data-mood", mood)
    art = ui_text("span", "")
    art.innerHTML = robot_svg(mood)
    box.appendChild(art)
    box.appendChild(ui_text("p", ROBOT_MOODS[mood][1], "mine-companion-line"))
    strip.appendChild(box)
    return True


def _render_robot(body):
    on = robot_on()
    button = ui_button(f"Robot: {'shown' if on else 'hidden'} (press to change)",
                       lambda: pref_set(PREF_ROBOT, "0" if on else "1"), "robot-show-button")
    button.setAttribute("aria-pressed", "true" if on else "false")
    body.appendChild(button)


water_listeners.append(note_growth)
STRIP.append(_strip_robot)
register_tool("robot", "Watering-can robot", "🤖", "Looks and friends", _render_robot,
              note="A quiet little robot above the farm. It never speaks: its eyes react when plots grow or wilt.")


# --- R4-PN-18: the crow ------------------------------------------------------

PREF_CROW = "champ-mine-crow"
crow = {"missed": None}  # practice_score() at the last wrong farm answer, this session
# (French, English); dry and a little dark, about the farm only
CROW_LINES = (
    ("Pas mal.", "Not bad."),
    ("Les mots aussi ont soif.", "Words get thirsty too."),
    ("Je regarde. Je juge un peu.", "I am watching. I am judging a little."),
    ("Encore un mot. Le ver de terre attend.", "One more word. The earthworm is waiting."),
    ("Les épouvantails ne me font pas peur.", "Scarecrows do not scare me."),
    ("Il fait nuit quelque part.", "It is night somewhere."),
    ("Tout a une fin, même ce champ. Mais pas aujourd'hui.", "Everything ends, even this field. But not today."),
    ("Bravo. Je suis presque impressionné.", "Bravo. I am almost impressed."),
)
CROW_MISSED = ("Une erreur ? Je l'ai mangée.", "A mistake? I ate it.")
CROW_WILTING = ("Les mauvaises herbes sont ravies.", "The weeds are delighted.")


def note_miss(plot_id, correct):
    crow["missed"] = None if correct else practice_score()


def crow_line():
    if crow["missed"] == practice_score():
        return CROW_MISSED
    turn = state.current_day + practice_score()
    if turn % 3 == 0 and any(is_wilting(p, state.current_day) for p in state.plots):
        return CROW_WILTING
    return CROW_LINES[turn % len(CROW_LINES)]


def crow_on():
    return pref_get(PREF_CROW, "0") == "1"


def crow_svg():
    return ('<svg viewBox="0 0 48 40" width="48" height="40" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">'
            '<path d="M6 30 L18 22 Q18 8 30 8 Q38 8 38 16 L47 19 L38 21 Q37 32 24 32 L16 32 L4 37 Z" fill="#23252f" '
            'stroke="#8b90a8" stroke-width="1.5"/><circle cx="31" cy="15" r="2.4" fill="#ffd45a"/>'
            '<path d="M22 32 V39 M28 32 V39" stroke="#8b90a8" stroke-width="1.5"/></svg>')


def _strip_crow(strip):
    if not crow_on():
        return False
    french, english = crow_line()
    box = ui_text("div", "", "mine-companion")
    box.id = "mine-crow"
    art = ui_text("span", "")
    art.innerHTML = crow_svg()
    box.appendChild(art)
    words = ui_text("p", french, "mine-companion-line")
    words.setAttribute("lang", "fr")
    box.appendChild(words)
    box.appendChild(ui_text("p", f"({english})", "mine-companion-line"))
    strip.appendChild(box)
    return True


def _render_crow(body):
    on = crow_on()
    button = ui_button(f"Crow: {'here' if on else 'away'} (press to change)",
                       lambda: pref_set(PREF_CROW, "0" if on else "1"), "crow-toggle-button")
    button.setAttribute("aria-pressed", "true" if on else "false")
    body.appendChild(button)


state.on_review_listeners.append(note_miss)
STRIP.append(_strip_crow)
register_tool("crow", "The crow", "🐦‍⬛", "Looks and friends", _render_crow,
              note="Optional. A dry, slightly dark crow sits above the farm and comments in French and English.")


# --- R4-PN-27: calm farm ------------------------------------------------------

PREF_CALM = "champ-mine-calm"


def calm_on():
    return pref_get(PREF_CALM, "0") == "1"


def _apply_calm(strip):
    _element("farm").setAttribute("data-calm", "1" if calm_on() else "0")
    return False


def _render_calm(body):
    on = calm_on()
    button = ui_button(f"Calm farm: {'on' if on else 'off'} (press to change)",
                       lambda: pref_set(PREF_CALM, "0" if on else "1"), "calm-toggle-button")
    button.setAttribute("aria-pressed", "true" if on else "false")
    body.appendChild(button)
    body.appendChild(ui_text("p", "Points and progress are still counted; they are only out of sight.", "row-blurb"))


STRIP.append(_apply_calm)
register_tool("calm", "Calm farm", "🍃", "Looks and friends", _render_calm,
              note="Just the plots: no goals, no golden plot, no quest and no combos on show.")
