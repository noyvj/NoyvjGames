"""GC-6 ribbon-cutting effects: a pop on the plant row you built (bigger for the first of its type), a skyline light-up
at 25/50/75% clean, the words always shown, the Settings switch and Reduce motion."""
import copy

from .pagefiles import game_css, page_text


def _row_classes(game_env, plant_type):
    return game_env.elements[f"{plant_type}-row"].classList._classes


def test_first_plant_of_a_type_gets_the_big_pop_and_the_words(game_env):
    game_env.state.funds = 5000
    game_env.build("solar")
    classes = _row_classes(game_env, "solar")
    assert "ribbon-first" in classes and ({"ribbon-a", "ribbon-b"} & classes)
    note = game_env.elements["ribbon-note"]
    assert note.hidden is False
    assert note.innerText.startswith("Ribbon cut: your first Solar plant is up!")


def test_the_second_plant_is_a_small_pop_and_the_classes_clear_on_the_next_redraw(game_env):
    game_env.state.funds = 5000
    game_env.build("solar")
    game_env.build("solar")
    classes = _row_classes(game_env, "solar")
    assert "ribbon-first" not in classes and ({"ribbon-a", "ribbon-b"} & classes)
    assert game_env.elements["ribbon-note"].innerText == "Ribbon cut: another Solar plant online."
    game_env.module.render()
    assert not ({"ribbon-a", "ribbon-b", "ribbon-first"} & _row_classes(game_env, "solar"))


def test_two_builds_in_a_row_alternate_the_class_so_the_animation_restarts(game_env):
    game_env.state.funds = 5000
    game_env.build("wind")
    first = _row_classes(game_env, "wind") & {"ribbon-a", "ribbon-b"}
    game_env.build("wind")
    second = _row_classes(game_env, "wind") & {"ribbon-a", "ribbon-b"}
    assert first and second and first != second


def test_a_failed_build_celebrates_nothing(game_env):
    game_env.state.funds = 0
    game_env.build("solar")
    assert not ({"ribbon-a", "ribbon-b", "ribbon-first"} & _row_classes(game_env, "solar"))
    assert game_env.elements["ribbon-note"].hidden is not False or game_env.elements["ribbon-note"].innerText == ""


def test_the_settings_switch_removes_the_effect_but_keeps_the_words(game_env):
    game_env.module.set_pref("ribbon_juice", False)
    game_env.state.funds = 5000
    game_env.build("solar")
    assert not ({"ribbon-a", "ribbon-b", "ribbon-first"} & _row_classes(game_env, "solar"))
    assert game_env.elements["ribbon-note"].innerText.startswith("Ribbon cut: your first Solar plant")
    assert game_env.elements["pref-ribbon-juice"].checked is False


def test_the_checkbox_changes_the_pref_and_it_validates_on_reload(game_env):
    game_env.elements["pref-ribbon-juice"].dispatch("change", None)
    assert game_env.module.runstate.prefs["ribbon_juice"] is False
    assert game_env.module.validate_prefs({"ribbon_juice": "no"})["ribbon_juice"] is True
    assert game_env.module.validate_prefs({"ribbon_juice": False})["ribbon_juice"] is False


def test_clean_share_marks_light_the_skyline_once(game_env):
    s = game_env.state
    s.funds = 100000
    game_env.build("coal")
    game_env.build("solar")  # 1 coal + 1 solar: how clean depends on capacities
    assert s.ribbon_marks == [m for m in (25, 50, 75) if m <= game_env.module.clean_percent()]
    marks_now = list(s.ribbon_marks)
    assert marks_now, "one coal and one solar should pass the 25% mark"
    graphic = game_env.elements["skyline-graphic"].classList._classes
    assert {"ribbon-a", "ribbon-b"} & graphic
    assert "The city lights up" in game_env.elements["ribbon-note"].innerText
    game_env.build("solar")
    game_env.build("solar")
    game_env.build("solar")
    for _ in range(6):
        game_env.build("solar")
    assert game_env.state.ribbon_marks == [25, 50, 75]
    # nothing re-fires for marks already reached
    game_env.build("solar")
    assert "The city lights up" not in game_env.elements["ribbon-note"].innerText


def test_marks_are_saved_only_when_reached_and_round_trip_validated(game_env):
    m = game_env.module
    assert "ribbon_marks" not in m.get_state()
    game_env.state.ribbon_marks = [25, 50]
    data = m.get_state()
    assert data["ribbon_marks"] == [25, 50]
    game_env.state.ribbon_marks = []
    m.load_state(copy.deepcopy(data))
    assert game_env.state.ribbon_marks == [25, 50]
    data["ribbon_marks"] = [50, 50, "x", 99, True, 25]
    m.load_state(data)
    assert game_env.state.ribbon_marks == [25, 50]
    data["ribbon_marks"] = "nope"
    m.load_state(data)
    assert game_env.state.ribbon_marks == []


def test_markup_wiring_and_reduced_motion_css():
    html = page_text("index.html")
    assert 'id="ribbon-note"' in html and 'id="pref-ribbon-juice"' in html
    css = game_css()
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert 'html[data-reduced-motion="true"] .ribbon-a' in css
    assert ".ribbon-note[hidden] { display: none; }" in css
