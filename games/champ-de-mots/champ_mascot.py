"""The scarecrow mascot (L-23): a small drawn scarecrow beside the farm with a few fixed poses (calm, cheering after a run of
correct answers, eyeing the weeds) and outfits that unlock with achievements. Poses change in one step, never animate, and
the scarecrow can be hidden. A caption says in words what the pose means, so the picture is never the only signal.
It only reads the farm; it changes no score and no schedule, and nothing here is saved (the choices are per-device prefs).
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import champ_runstate as runstate
from champ_achievements import ACHIEVEMENTS_BY_ID, achievement_ids_earned
from champ_extras import register_extra, ui_button, ui_text
from champ_model import state
from champ_util import _element, pref_get, pref_set


PREF_MASCOT = "champ-mascot"
PREF_OUTFIT = "champ-mascot-outfit"
CHEER_COMBO = 3
# outfit id -> (name, achievement id that unlocks it, svg drawn over the head or body)
OUTFITS = {
    "straw_hat": ("Straw hat", "automated_25",
                  '<ellipse cx="32" cy="11" rx="15" ry="3.5" fill="#e0b84c" stroke="#8a6a1e"/>'
                  '<path d="M23 11 Q32 -2 41 11 Z" fill="#e0b84c" stroke="#8a6a1e"/>'),
    "red_scarf": ("Red scarf", "row_1",
                  '<rect x="24" y="26" width="16" height="4" rx="2" fill="#c0392b" stroke="#7b241c"/>'
                  '<rect x="36" y="28" width="4" height="10" fill="#c0392b" stroke="#7b241c"/>'),
    "sunflower": ("Sunflower", "automated_100",
                  '<circle cx="42" cy="9" r="5" fill="#f4c20d" stroke="#8a6a1e"/><circle cx="42" cy="9" r="2" fill="#6b3f12"/>'),
    "top_hat": ("Top hat", "automated_250",
                '<rect x="24" y="8" width="16" height="3" fill="#222" stroke="#000"/><rect x="26" y="-3" width="12" height="12" fill="#222" stroke="#000"/>'),
    "crown": ("Crown", "row_23",
              '<path d="M23 10 L25 1 L29 7 L32 0 L35 7 L39 1 L41 10 Z" fill="#f1c40f" stroke="#8a6a1e"/>'),
}
OUTFIT_ORDER = tuple(OUTFITS)
POSES = {
    "calm": "Your scarecrow keeps watch over the farm.",
    "cheer": "Your scarecrow is cheering: {combo} correct in a row.",
    "weeds": "Your scarecrow is eyeing the weeds: {weeds} plot{s} mixed up with a look-alike. A little water helps.",
}
# arms (SVG path), mouth (SVG path) per pose
_ARMS = {
    "calm": '<path d="M32 34 L6 34 M32 34 L58 34" stroke="#8a6a3a" stroke-width="4" stroke-linecap="round"/>',
    "cheer": '<path d="M32 34 L8 16 M32 34 L56 16" stroke="#8a6a3a" stroke-width="4" stroke-linecap="round"/>',
    "weeds": '<path d="M32 34 L6 34 M32 34 L46 28 L40 16" fill="none" stroke="#8a6a3a" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>',
}
_MOUTH = {
    "calm": '<path d="M28 21 L36 21" stroke="#3b2a14" stroke-width="1.6" fill="none" stroke-linecap="round"/>',
    "cheer": '<path d="M27 20 Q32 27 37 20 Z" fill="#7b1e1e" stroke="#3b2a14"/>',
    "weeds": '<path d="M28 23 Q30 20 32 23 Q34 26 36 23" stroke="#3b2a14" stroke-width="1.5" fill="none"/>',
}


def mascot_enabled():
    return pref_get(PREF_MASCOT, "1") != "0"


def set_mascot_enabled(on):
    pref_set(PREF_MASCOT, "1" if on else "0")


def unlocked_outfits():
    earned = set(achievement_ids_earned())
    return [oid for oid in OUTFIT_ORDER if OUTFITS[oid][1] in earned]


def chosen_outfit():
    """The worn outfit id, or '' (plain). One that is not unlocked yet counts as plain."""
    wanted = pref_get(PREF_OUTFIT, "")
    return wanted if wanted in OUTFITS and wanted in unlocked_outfits() else ""


def weeds_count():
    return sum(1 for plot in state.plots if plot.in_weeds)


def current_pose():
    if runstate.combo_count >= CHEER_COMBO:
        return "cheer"
    if weeds_count() > 0:
        return "weeds"
    return "calm"


def caption_for(pose):
    weeds = weeds_count()
    return POSES[pose].format(combo=runstate.combo_count, weeds=weeds, s="" if weeds == 1 else "s")


def scarecrow_svg(pose, outfit):
    label = f"Scarecrow, {pose if pose != 'weeds' else 'watching the weeds'}" + (f", wearing: {OUTFITS[outfit][0]}" if outfit else "")
    parts = [
        f'<svg viewBox="-2 -6 68 88" width="64" height="84" role="img" aria-label="{label}" xmlns="http://www.w3.org/2000/svg">',
        '<rect x="30" y="26" width="4" height="52" fill="#8a6a3a"/>',
        _ARMS[pose],
        '<path d="M24 30 L40 30 L43 54 L21 54 Z" fill="#5b7fc7" stroke="#2d4a85"/>',
        '<rect x="26" y="40" width="6" height="6" fill="#e8c36a"/>',
        '<circle cx="32" cy="18" r="9" fill="#ecd9a0" stroke="#8a6a3a"/>',
        '<circle cx="29" cy="16" r="1.3" fill="#3b2a14"/><circle cx="35" cy="16" r="1.3" fill="#3b2a14"/>',
        _MOUTH[pose],
    ]
    if outfit:
        parts.append(OUTFITS[outfit][2])
    parts.append("</svg>")
    return "".join(parts)


_drawn = {"key": None}


def render_mascot():
    box = _element("mascot")
    if not mascot_enabled():
        box.hidden = True
        return
    pose, outfit = current_pose(), chosen_outfit()
    box.hidden = False
    key = (pose, outfit, caption_for(pose))
    if _drawn["key"] == key:
        return
    _drawn["key"] = key
    box.innerHTML = scarecrow_svg(pose, outfit) + f'<p class="mascot-caption" id="mascot-caption">{caption_for(pose)}</p>'


def _pick_outfit(outfit_id):
    pref_set(PREF_OUTFIT, outfit_id)


def _render_body(body):
    on = mascot_enabled()
    body.appendChild(ui_text(
        "p",
        "A scarecrow stands beside the farm. It cheers after a few correct answers in a row and keeps an eye on weeds. "
        "It changes nothing about your score or your plots, and you can hide it any time.",
        "practice-note",
    ))
    toggle = ui_button(f"Scarecrow: {'shown' if on else 'hidden'} (press to change)", lambda: set_mascot_enabled(not on),
                       "mascot-show-button")
    toggle.setAttribute("aria-pressed", "true" if on else "false")
    body.appendChild(toggle)
    body.appendChild(ui_text("p", "Outfits (each unlocks with an achievement):", "dashboard-practice-row"))
    unlocked, wearing = set(unlocked_outfits()), chosen_outfit()
    plain = ui_button("Plain" + (" (worn)" if not wearing else ""), lambda: _pick_outfit(""), "mascot-outfit-plain-button")
    body.appendChild(plain)
    for outfit_id in OUTFIT_ORDER:
        name, achievement_id, _svg = OUTFITS[outfit_id]
        if outfit_id in unlocked:
            text = name + (" (worn)" if outfit_id == wearing else "")
            body.appendChild(ui_button(text, lambda oid=outfit_id: _pick_outfit(oid), f"mascot-outfit-{outfit_id}-button"))
        else:
            label = ACHIEVEMENTS_BY_ID.get(achievement_id, {}).get("label", achievement_id)
            body.appendChild(ui_button(f"{name}: locked, earn \"{label}\"", lambda: None, f"mascot-outfit-{outfit_id}-button",
                                       disabled=True))


register_extra("mascot", "Scarecrow", "🧑‍🌾", _render_body)
