"""R4-XG-11: the Plain words setting."""

import json
import re

from conftest import ROOT
from extras_support import open_demo, open_tools

BODY = '<p class="tagline">Utilise approximately two <b>additional</b> turns in order to finish.</p>' \
       '<p class="context-blurb" data-plain="Short one.">A <em>much</em> longer explanation.</p>'


def test_on_swaps_the_words_and_off_puts_them_back(chromium):
    harness = open_demo(chromium, body=BODY)
    page = harness.page
    original = page.inner_html("#game .tagline")
    open_tools(harness)
    page.click("#noyvj-toggle-plain")
    page.click("dialog .noyvj-close")
    page.wait_for_function("document.querySelector('.context-blurb').textContent === 'Short one.'")
    assert page.text_content(".tagline") == "Use about two extra turns to finish."
    page.evaluate("document.querySelector('.tagline').textContent = 'Numerous ships.'")      # the game rewrites it
    page.wait_for_function("document.querySelector('.tagline').textContent === 'Many ships.'")
    page.reload()                                                                            # remembered
    page.wait_for_function("document.querySelector('.context-blurb').textContent === 'Short one.'")
    open_tools(harness)
    page.click("#noyvj-toggle-plain")
    assert page.inner_html("#game .tagline") == original
    assert page.inner_html(".context-blurb") == "A <em>much</em> longer explanation."
    assert not harness.errors
    harness.close()


def test_every_game_entry_matches_its_page_and_no_swap_feeds_itself():
    data = json.loads((ROOT / "shared" / "plain-words.json").read_text(encoding="utf-8"))
    for source in data["words"]:
        for plain in data["words"].values():
            assert not re.search(rf"(?<![\w-]){re.escape(source)}(?![\w-])", plain), (source, plain)
    for slug, entries in data["games"].items():
        html = (ROOT / "games" / slug / "index.html").read_text(encoding="utf-8")
        for selector in entries:
            for name in re.findall(r"(?<!not\()\.([a-z-]+)", selector.split(":")[0]):
                assert re.search(rf'class="[^"]*\b{name}\b', html), (slug, selector)
