"""L-30: seasonal farm decoration. The season follows the real date or a pick, falling weather has its own switch and lives
only in seasons.css inside the no-preference media query, the farm's own stylesheets stay free of animation."""
import re
from pathlib import Path

from .pagefiles import style_css

GAME_DIR = Path(__file__).resolve().parent.parent
SEASONS_CSS = (GAME_DIR / "seasons.css").read_text(encoding="utf-8")


def _prefs(module, values=None):
    values = {} if values is None else values
    module.pref_get = lambda key, default=None: values.get(key, default)
    module.pref_set = lambda key, value: values.__setitem__(key, str(value))
    return values


def test_the_months_map_to_the_four_northern_seasons(game_env):
    module = game_env.module
    names = [module.season_for_month(m) for m in range(1, 13)]
    assert names == ["winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer",
                     "autumn", "autumn", "autumn", "winter"]


def test_auto_follows_the_real_date_and_shows_nothing_without_one(game_env):
    module = game_env.module
    _prefs(module)
    module._today_override = None
    module.render()
    assert game_env.elements["season-strip"].hidden is True and module.current_season() == ""
    module._today_override = "2026-10-15"
    module.render()
    strip = game_env.elements["season-strip"]
    assert strip.hidden is False and module.current_season() == "autumn"
    assert strip.getAttribute("data-season") == "autumn"
    assert "leaves are falling" in strip.innerHTML and strip.innerHTML.count("season-particle") == module.PARTICLES


def test_a_manual_pick_beats_the_date_and_off_hides_it(game_env):
    module = game_env.module
    prefs = _prefs(module, {"champ-season": "winter"})
    module._today_override = "2026-07-04"
    assert module.current_season() == "winter"
    module.render()
    assert "snow" in game_env.elements["season-strip"].innerHTML.lower() or "❄" in game_env.elements["season-strip"].innerHTML
    prefs["champ-season"] = "off"
    module.render()
    assert game_env.elements["season-strip"].hidden is True
    prefs["champ-season"] = "nonsense"
    assert module.season_choice() == "auto"


def test_the_weather_switch_removes_the_falling_particles_but_keeps_the_sprites(game_env):
    module = game_env.module
    prefs = _prefs(module, {"champ-season": "autumn"})
    module.render()
    assert "season-particle" in game_env.elements["season-strip"].innerHTML
    prefs["champ-season-weather"] = "0"
    module.render()
    html = game_env.elements["season-strip"].innerHTML
    assert "season-particle" not in html and "season-sprites" in html
    assert game_env.elements["season-strip"].getAttribute("data-weather") == "off"


def test_the_panel_picks_a_season_and_toggles_the_weather(game_env):
    module = game_env.module
    prefs = _prefs(module)
    game_env.elements["seasons-toggle-button"].dispatch("click", None)
    ids = {n.id: n for n in game_env.elements["seasons-panel"].descendants() if n.id}
    assert set(ids) >= {f"season-pick-{c}-button" for c in module.SEASON_CHOICES} | {"season-weather-button"}
    ids["season-pick-spring-button"].dispatch("click", None)
    assert prefs["champ-season"] == "spring"
    ids = {n.id: n for n in game_env.elements["seasons-panel"].descendants() if n.id}
    assert ids["season-pick-spring-button"].getAttribute("aria-pressed") == "true"
    ids["season-weather-button"].dispatch("click", None)
    assert prefs["champ-season-weather"] == "0"


def test_it_changes_no_score_and_saves_nothing(game_env):
    module = game_env.module
    _prefs(module, {"champ-season": "autumn"})
    before_keys, before_score = set(module.get_state()), module.practice_score()
    module.render()
    assert set(module.get_state()) == before_keys and module.practice_score() == before_score


def test_the_only_animation_is_the_falling_weather_and_it_respects_reduced_motion():
    for sheet in (style_css(),):
        assert "@keyframes" not in sheet and "animation:" not in sheet  # the farm's own sheets stay still
    inside = SEASONS_CSS[SEASONS_CSS.index("@media (prefers-reduced-motion: no-preference)"):]
    assert inside.count("@keyframes") == 1 and "animation:" in inside
    outside = SEASONS_CSS[:SEASONS_CSS.index("@media (prefers-reduced-motion: no-preference)")]
    assert "@keyframes" not in outside and "animation" not in re.sub(r"/\*.*?\*/", "", outside, flags=re.S)


def test_the_weather_has_an_off_switch_and_the_text_based_style_hides_the_strip():
    assert '.season-strip[data-weather="off"] .season-weather { display: none; }' in SEASONS_CSS
    assert 'html[data-visual-style="textbased"] .season-strip { display: none; }' in SEASONS_CSS


def test_the_page_loads_the_seasons_stylesheet_after_the_farm_sheets():
    html = (GAME_DIR / "index.html").read_text(encoding="utf-8")
    assert html.index('href="style.css"') < html.index('href="seasons.css"')
