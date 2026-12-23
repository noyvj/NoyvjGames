"""Seasonal farm decoration (L-30): a strip above the farm with the season's sprites and, optionally, falling leaves, petals or
snow. The season follows the real date (northern-hemisphere seasons) or the player picks one, or switches it off. The falling
weather is drawn by seasons.css (the one place on the farm that animates, an owner-approved exception): it stops under
reduced motion and lite mode, has its own off switch and is hidden by the Text-based style. Purely cosmetic: it changes no
score and no schedule, and both choices are per-device prefs, not part of the save.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_calendar import _parse_iso_date, study_today
from champ_extras import register_extra, ui_button, ui_text
from champ_util import _element, pref_get, pref_set


PREF_SEASON = "champ-season"
PREF_WEATHER = "champ-season-weather"
SEASON_CHOICES = ("auto", "spring", "summer", "autumn", "winter", "off")
# season -> (name, sprites drawn in the strip, the particle that falls, caption)
SEASONS = {
    "spring": ("Spring", "🌷 🌱 🐝", "🌸", "Spring on the farm: petals on the breeze."),
    "summer": ("Summer", "🌻 ☀️ 🦋", "🦋", "Summer on the farm: warm and bright."),
    "autumn": ("Autumn", "🎃 🍄 🌰", "🍂", "Autumn on the farm: leaves are falling."),
    "winter": ("Winter", "⛄ 🧣 🌲", "❄️", "Winter on the farm: a little snow."),
}
PARTICLES = 8


def season_for_month(month):
    """Meteorological seasons for the northern hemisphere (March to May is spring, and so on)."""
    if month in (3, 4, 5):
        return "spring"
    if month in (6, 7, 8):
        return "summer"
    if month in (9, 10, 11):
        return "autumn"
    return "winter"


def season_choice():
    value = pref_get(PREF_SEASON, "auto")
    return value if value in SEASON_CHOICES else "auto"


def weather_enabled():
    return pref_get(PREF_WEATHER, "1") != "0"


def current_season():
    """The season shown now, or '' for none (switched off, or 'auto' without a real date)."""
    choice = season_choice()
    if choice == "off":
        return ""
    if choice != "auto":
        return choice
    parts = _parse_iso_date(study_today() or "")
    return season_for_month(parts[1]) if parts else ""


_drawn = {"key": None}


def render_seasons():
    strip = _element("season-strip")
    season = current_season()
    if not season:
        strip.hidden = True
        _drawn["key"] = None
        strip.setAttribute("data-season", "none")
        return
    weather = weather_enabled()
    strip.hidden = False
    key = (season, weather)
    if _drawn["key"] == key:
        return
    _drawn["key"] = key
    name, sprites, particle, caption = SEASONS[season]
    strip.setAttribute("data-season", season)
    strip.setAttribute("data-weather", "on" if weather else "off")
    drops = "".join(f'<span class="season-particle" aria-hidden="true">{particle}</span>' for _ in range(PARTICLES)) if weather else ""
    strip.innerHTML = (
        f'<span class="season-sprites" aria-hidden="true">{sprites}</span>'
        f'<span class="season-caption" id="season-caption">{caption}</span>'
        f'<span class="season-weather" aria-hidden="true">{drops}</span>'
    )


def _pick(choice):
    pref_set(PREF_SEASON, choice)


def _toggle_weather():
    pref_set(PREF_WEATHER, "0" if weather_enabled() else "1")


def _render_body(body):
    body.appendChild(ui_text(
        "p", "Decoration for the farm that follows the real date: sprites in a strip above the farm and, if you like, falling "
        "leaves, petals or snow. It changes nothing about your score or your plots.", "practice-note"))
    chosen = season_choice()
    for choice in SEASON_CHOICES:
        label = {"auto": "Follow the date", "off": "Off"}.get(choice, SEASONS.get(choice, (choice.title(),))[0])
        button = ui_button(label, lambda c=choice: _pick(c), f"season-pick-{choice}-button")
        button.setAttribute("aria-pressed", "true" if choice == chosen else "false")
        body.appendChild(button)
    on = weather_enabled()
    weather = ui_button(f"Falling weather: {'on' if on else 'off'} (press to change)", _toggle_weather, "season-weather-button")
    weather.setAttribute("aria-pressed", "true" if on else "false")
    body.appendChild(weather)
    body.appendChild(ui_text(
        "p", "The falling weather stops by itself if your device asks for reduced motion or Lite mode is on, and the "
        "Text-based visual style hides the decoration.", "practice-note"))
    shown = current_season()
    body.appendChild(ui_text("p", f"Showing now: {SEASONS[shown][0] if shown else 'nothing'}.", "dashboard-practice-row"))


register_extra("seasons", "Farm seasons", "🍂", _render_body)
