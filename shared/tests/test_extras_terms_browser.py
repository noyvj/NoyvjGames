"""R4-XG-1: term popovers."""

import json

from conftest import ROOT
from extras_support import open_demo, open_tools

BODY = '<p class="tagline">Biodiversity matters. Biodiversity again. <a href="#">emissions</a></p>' \
       '<p>Mine is <span data-term="resilience">toughness</span>.</p>'


def test_first_use_is_marked_and_a_tap_shows_one_line(chromium):
    harness = open_demo(chromium, body=BODY, size=(360, 740))
    page = harness.page
    page.wait_for_selector(".tagline .noyvj-term")
    assert page.eval_on_selector_all(".tagline .noyvj-term", "n => n.map(x => x.textContent)") == ["Biodiversity"]
    assert page.text_content(".tagline") == "Biodiversity matters. Biodiversity again. emissions"
    page.click(".tagline .noyvj-term")
    assert "variety of living things" in page.text_content("#noyvj-term-pop")
    box = page.evaluate("(() => { const r = document.getElementById('noyvj-term-pop').getBoundingClientRect(); return [r.left, r.right]; })()")
    assert box[0] >= 0 and box[1] <= 360
    page.keyboard.press("Escape")
    assert page.query_selector("#noyvj-term-pop") is None
    page.focus("[data-term='resilience']")
    page.keyboard.press("Enter")
    assert "shock" in page.text_content("#noyvj-term-pop")
    page.click("h1")
    assert page.query_selector("#noyvj-term-pop") is None
    page.click("#howto-toggle-button")                       # text written later is marked too
    page.wait_for_selector("#howto-panel .noyvj-term")
    assert not harness.errors
    harness.close()


def test_switching_off_removes_the_marks(chromium):
    harness = open_demo(chromium, body=BODY)
    page = harness.page
    page.wait_for_selector(".tagline .noyvj-term")
    open_tools(harness)
    page.click("#noyvj-toggle-terms")
    assert page.query_selector(".tagline .noyvj-term") is None
    assert page.text_content(".tagline").startswith("Biodiversity matters.")
    harness.close()


def test_the_glossary_is_one_plain_line_each():
    data = json.loads((ROOT / "shared" / "terms-data.json").read_text(encoding="utf-8"))
    for slug, terms in data.items():
        if slug.startswith("_"):
            continue
        assert slug == "*" or (ROOT / "games" / slug).is_dir(), slug
        for word, definition in terms.items():
            assert word == word.lower() and 10 < len(definition) < 130 and "\n" not in definition, (slug, word)
