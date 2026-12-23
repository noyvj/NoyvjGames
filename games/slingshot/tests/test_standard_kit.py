"""The standard kit (milestone 5) is wired: opening screen, tutorial, keyboard help, confirm dialogs, difficulty, goals, About, What's New, settings."""

import json
import re
from pathlib import Path

from .pagefiles import app_text

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = app_text()


def _ids():
    return set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))


def test_the_page_includes_every_shared_piece_of_the_kit_in_a_workable_order():
    for needle in ("shared/tutorial.js", "shared/opening-screen.js", "shared/keyboard-shortcuts.js", "shared/confirm-dialog.js", "shared/difficulty.js",
                   "shared/goals-panel.js", "shared/whats-new-banner.js", "shared/last-played.js", "shared/announcer.js", "shared/touch-targets.css",
                   "shared/a11y.css", "shared/theme-light-games.css", "shared/info-footer.js", "shared/report-problem.js"):
        assert needle in HTML, needle
    assert HTML.index("save-widget.js") < HTML.index("opening-screen.js")           # the opening screen waits on the save widget's autoload


def test_the_tutorial_has_steps_and_every_selector_names_an_id_that_exists():
    block = APP.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "#([\w-]+)"', block)
    assert len(re.findall(r"title:", block)) >= 8 and selectors
    assert set(selectors) <= _ids(), sorted(set(selectors) - _ids())
    assert "GameTutorial.init" in APP and 'id="tutorial-restart-button"' in HTML


def test_the_keyboard_help_lists_only_panels_that_exist():
    block = HTML.split("window.KeyboardShortcuts.init(")[1].split("</script>")[0]
    for toggle, panel in re.findall(r'toggle: "([\w-]+)", panel: "([\w-]+)"', block):
        assert toggle in _ids() and panel in _ids(), (toggle, panel)


def test_the_hard_questions_ask_first_with_the_shared_confirm_dialog():
    assert "ConfirmDialog" in APP and 'askThen("slingshot-reset"' in APP and 'askThen("slingshot-hint-answer"' in APP


def test_settings_has_the_standard_controls_and_a_reset_for_the_display_ones():
    for ident in ("text-size-decrease-button", "reduced-motion-checkbox", "effects-checkbox", "high-contrast-checkbox", "theme-setting-button", "display-reset-button", "reset-button",
                  "goals-checkbox", "hints-checkbox", "labels-checkbox"):
        assert ident in _ids(), ident
    assert "difficulty-slot" in _ids() and "NoyvjDifficulty" in APP and "NoyvjGoals" in APP


def test_the_changelog_is_dated_newest_first_and_names_the_new_chapters():
    data = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
    assert data[0]["date"] >= data[-1]["date"] and "Giants" in data[0]["entry"] and "Far Shore" in data[0]["entry"]
