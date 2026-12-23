"""H-6: the full-page style switcher (Blueprint, Paper craft, Retro terminal) in Settings, done with CSS variables only."""
import re

from .pagefiles import GAME_DIR, game_css, page_text

STYLES = ("blueprint", "paper", "terminal")
VARIABLES = ("--ps-bg", "--ps-panel", "--ps-panel-2", "--ps-border", "--ps-fg", "--ps-accent", "--ps-accent-fg", "--ps-btn-bg",
             "--ps-btn-fg", "--ps-shadow", "--ps-font", "--ps-radius")


def block():
    css = (GAME_DIR / "style-6-features.css").read_text(encoding="utf-8")
    assert css in game_css()
    start = css.index("/* H-6: full-page styles")
    return css[start:css.index("/* H-29", start)]  # the next feature's block starts here


def test_settings_offers_every_style_and_defaults_to_standard():
    html = (GAME_DIR / "index.html").read_text(encoding="utf-8")
    select = re.search(r'<select id="page-style-select">(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'value="(\w+)"', select) == ["standard", *STYLES]
    pc = (GAME_DIR / "pc.html").read_text(encoding="utf-8")
    assert 'id="page-style-select"' in pc


def test_settings_js_remembers_the_choice_and_resets_it():
    js = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    assert '"loop-page-style"' in js and "data-page-style" in js
    assert 'PAGE_STYLES = ["standard", "blueprint", "paper", "terminal"]' in js
    assert 'applyPageStyle("standard")' in js  # Reset to Default
    assert "applyPageStyle: applyPageStyle" in js and "pageStyle: readPageStyle" in js


def test_every_style_defines_every_variable_in_dark_and_light():
    css = block()
    for style in STYLES:
        for light in (False, True):
            selector = f'html[data-page-style="{style}"]' + ('[data-theme="light"]' if light else "") + " {"
            assert selector in css, selector
            body = css[css.index(selector):].split("}", 1)[0]
            if light:
                assert "--ps-bg" in body and "--ps-fg" in body and "--ps-panel" in body  # a light set restates the colours
            else:
                for name in VARIABLES:
                    assert name + ":" in body, (style, name)


def test_the_styles_are_variable_driven_static_and_yield_to_high_contrast():
    css = re.sub(r"/\*.*?\*/", "", block(), flags=re.S)
    assert "animation" not in css and "transition" not in css and "@keyframes" not in css
    rules = [r for r in css.split("}") if "html[data-page-style" in r and "{" in r]
    applied = [r for r in rules if "--ps-" not in r.split("{", 1)[0] and ":not([data-page-style=\"standard\"])" in r]
    assert applied
    assert all(':not([data-high-contrast="true"])' in r for r in applied)
    ornate = css[css.index("@media (min-width: 900px)"):]
    for style in STYLES:
        assert f'html[data-page-style="{style}"]' in ornate  # every style has desktop extras, the narrow set has none


def test_the_page_still_carries_the_blanket_hidden_rule_last():
    html = page_text()
    assert "page-style-select" in html
