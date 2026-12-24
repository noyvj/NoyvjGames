"""shared/sfx-cues.js (planning/TODO.md AU-3): the one shared hook that turns "an achievement was announced" and
"a level was newly solved" into two short cues. Checked here: which page changes count as a signal, that nothing
plays while sound is off or before a tap, that signals arriving together are ordered, and that every game page
that loads the hook also loads the synthesizer first and points at elements that exist. Uses the stubbed
AudioContext from the sfx tests. Skipped when Playwright or Chromium is not installed (see conftest.py)."""

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from conftest import page_html  # noqa: E402
from test_sfx_browser import SOUND_ON, STUB  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SPY = """
document.addEventListener("DOMContentLoaded", () => {
  window.__played = [];
  const real = NoyvjSfx.play;
  NoyvjSfx.play = (name, opts) => { __played.push([name, (opts && opts.delay) || 0]); return real(name, opts); };
});
"""
BODY = ('<button id="btn">Press</button><div id="toast"></div><div id="achievement-toast"><span></span></div>'
        '<div id="notice-toast"></div><span id="stat-cleared">0</span><div id="summary" hidden>Day done</div>'
        '<script src="/shared/sfx.js"></script><script src="/shared/sfx-cues.js" data-game-id="{slug}"></script>')


def load(harness, slug="mirror-lab", sound=True):
    h = harness(init_scripts=[STUB, SPY] + ([SOUND_ON] if sound else []))
    h.pages["/t.html"] = page_html("", BODY.replace("{slug}", slug))
    page = h.goto()
    page.wait_for_function("window.NoyvjCues && window.__played")
    page.click("#btn")
    return h, page


def set_text(page, selector, text):
    page.evaluate("([s, t]) => { document.querySelector(s).textContent = t; }", [selector, text])
    page.wait_for_timeout(90)


def played(page):
    return [name for name, _ in page.evaluate("__played")]


def test_an_achievement_toast_plays_unlock_once(harness):
    h, page = load(harness)
    set_text(page, "#toast", "Saved.")
    set_text(page, "#toast", "Achievement unlocked: First Light.")
    set_text(page, "#toast", "Achievement unlocked: First Light.")        # the same words written again
    set_text(page, "#achievement-toast span", "\U0001F3C6 2 achievements unlocked: A, B")
    assert played(page) == ["unlock", "unlock"]
    set_text(page, "#toast", "3 achievements earned.")                     # a count, not an announcement
    assert played(page) == ["unlock", "unlock"]
    assert h.errors == []


def test_the_counter_plays_level_complete_only_for_one_more_solved(harness):
    h, page = load(harness)
    set_text(page, "#stat-cleared", "3/40")          # first render: baseline, no sound
    set_text(page, "#stat-cleared", "3/40")
    assert played(page) == []
    set_text(page, "#stat-cleared", "4/40")
    assert played(page) == ["level_complete"]
    set_text(page, "#stat-cleared", "12/40")         # a loaded save
    set_text(page, "#stat-cleared", "0/40")          # a reset
    assert played(page) == ["level_complete"]
    assert h.errors == []


def test_level_toasts_the_shared_event_and_the_day_card(harness):
    h, page = load(harness, slug="pocket-bazaar")
    set_text(page, "#notice-toast", "Trade Guild contract complete: +5 credits.")
    assert played(page) == ["level_complete"]
    page.evaluate("document.dispatchEvent(new CustomEvent('noyvj-level-complete'))")
    page.wait_for_timeout(90)
    page.evaluate("document.getElementById('summary').hidden = false")
    page.wait_for_timeout(90)
    assert played(page) == ["level_complete"] * 3
    assert h.errors == []


def test_an_achievement_earned_by_a_level_follows_it(harness):
    h, page = load(harness)
    set_text(page, "#stat-cleared", "0/40")
    page.evaluate("document.getElementById('toast').textContent = 'Achievement unlocked: X.';"
                  "document.getElementById('stat-cleared').textContent = '1/40';")
    page.wait_for_timeout(90)
    calls = page.evaluate("__played")
    assert [c[0] for c in calls] == ["level_complete", "unlock"] and calls[1][1] >= 0.9
    assert h.errors == []


def test_nothing_is_made_while_sound_is_off(harness):
    h, page = load(harness, sound=False)
    set_text(page, "#toast", "Achievement unlocked: First Light.")
    page.evaluate("document.dispatchEvent(new CustomEvent('noyvj-level-complete'))")
    page.wait_for_timeout(90)
    assert page.evaluate("__audio.contexts") == 0 and page.evaluate("__audio.oscillators.length") == 0
    assert h.errors == []


PAGES = sorted(p for p in (ROOT / "games").glob("*/*.html")
               if p.name in ("index.html", "pc.html") and "shared/sfx-cues.js" in p.read_text(encoding="utf-8"))


def test_the_rollout_reaches_the_games():
    slugs = {p.parent.name for p in PAGES}
    assert len(slugs) >= 30


@pytest.mark.parametrize("path", PAGES, ids=[f"{p.parent.name}-{p.name}" for p in PAGES])
def test_each_page_loads_the_synth_first_and_the_watched_elements_exist(path):
    html = path.read_text(encoding="utf-8")
    slug = path.parent.name
    assert html.count('shared/sfx.js"') == 1 and html.count("shared/sfx-cues.js") == 1
    assert html.index('shared/sfx.js"') < html.index("shared/sfx-cues.js")
    assert f'shared/sfx-cues.js" data-game-id="{slug}"' in html
    hook = (ROOT / "shared" / "sfx-cues.js").read_text(encoding="utf-8")
    for name, table in (("COUNTERS", r"var COUNTERS = \{(.*?)\};"), ("SHOWN", r"var SHOWN = \{(.*?)\};")):
        entries = dict((a or b, c) for a, b, c in re.findall(r'(?:"([a-z-]+)"|([a-z]+)): "([a-z-]+)"', re.search(table, hook, re.S).group(1)))
        assert entries, name
        if slug in entries:
            assert f'id="{entries[slug]}"' in html, (name, entries[slug])
    if (path.parent / "sources.json").exists():
        sources = json.loads((path.parent / "sources.json").read_text(encoding="utf-8"))
        assert [o for o in sources["other"] if o["title"] == "Generated sound (Web Audio)"], "Sources says the sound is generated"
    else:                                       # Chronicle keeps its sources on its own About page
        assert "Web Audio API" in html


def test_the_hook_is_precached():
    assert '"shared/sfx-cues.js"' in (ROOT / "sw.js").read_text(encoding="utf-8")
