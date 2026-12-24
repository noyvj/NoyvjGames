"""QI-58, games with no resume_note() of their own: shared/last-played.js reads the note off the headings the game
shows. It writes nothing for a page nobody touched, nothing when the named element is hidden, and never overrides a
game's own note. A static check keeps every selector's id present in that game's page."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (ROOT / "shared" / "last-played.js").read_text(encoding="utf-8")


def recipes():
    block = re.search(r"const SCREEN = \{\n(.*?)\n  \};", SCRIPT, re.S).group(1)
    out = {}
    for slug, parts in re.findall(r'^    "([a-z0-9-]+)": (\[.*\]),$', block, re.M):
        out[slug] = json.loads(parts)
    assert len(out) == block.count("\n") + 1
    return out


def test_every_recipe_names_a_hub_game_and_an_id_in_its_page():
    hub = set(re.findall(r'data-game-slug="([a-z0-9-]+)"', (ROOT / "index.html").read_text(encoding="utf-8")))
    for slug, parts in recipes().items():
        assert slug in hub, slug
        page = (ROOT / "games" / slug / "index.html").read_text(encoding="utf-8")
        for part in parts:
            wanted = re.match(r"#([a-z0-9-]+)", part[0]).group(1)
            assert f'id="{wanted}"' in page, (slug, wanted)


def test_every_hub_game_has_a_note_source():
    hub = set(re.findall(r'data-game-slug="([a-z0-9-]+)"', (ROOT / "index.html").read_text(encoding="utf-8")))
    own = {s for s in hub if any("def resume_note" in p.read_text(encoding="utf-8") for p in (ROOT / "games" / s).glob("*.py"))}
    assert hub - set(recipes()) - own == set()


def page(body="", slug="zero-g-shift", python="undefined"):
    return ("<!doctype html><html><head><meta charset='utf-8'></head><body>" + body +
            "<script>window.pyodide = {globals: {get() { return " + python + "; }}};</script>"
            f'<script src="/shared/last-played.js" data-game-id="{slug}"></script></body></html>')


def run(harness, html, touch=True, slug="zero-g-shift"):
    h = harness()
    h.pages["/g.html"] = html
    h.goto("/g.html")
    if touch:
        h.page.keyboard.press("Shift")
    h.page.evaluate("window.dispatchEvent(new Event('pagehide')); 0")
    assert h.errors == []
    stored = h.page.evaluate(f"localStorage.getItem('resume-note:{slug}')")
    return json.loads(stored)["text"] if stored else None


def test_reads_the_heading_on_screen(harness):
    assert run(harness, page("<h2 id='bay-heading'> First\n Pallet </h2>")) == "First Pallet"


def test_an_untouched_or_hidden_screen_writes_nothing(harness):
    assert run(harness, page("<h2 id='bay-heading'>First Pallet</h2>"), touch=False) is None
    assert run(harness, page("<div hidden><h2 id='bay-heading'>First Pallet</h2></div>")) is None
    assert run(harness, page("<h2 id='bay-heading'>First Pallet</h2><div id='opening-screen'></div>")) is None


def test_prefix_later_parts_and_length_limit(harness):
    html = page("<p id='level-title'>Straight Through</p><p id='level-chapter'>" + "c" * 70 + "</p>", "logic-gates")
    assert run(harness, html, slug="logic-gates") == "Straight Through"
    html = page("<p id='stat-wave'>4</p><p id='stat-lives'>12/20</p>", "last-line")
    assert run(harness, html, slug="last-line") == "Next wave 4, lives 12/20"


def test_a_games_own_note_wins(harness):
    html = page("<h2 id='bay-heading'>First Pallet</h2>",
                python="() => 'Own words'")
    assert run(harness, html) == "Own words"


def test_the_note_survives_a_later_look_at_a_menu(harness):
    h = harness(init_scripts=["localStorage.setItem('resume-note:zero-g-shift', JSON.stringify({t: 1, text: 'Cold Store'}))"])
    h.pages["/g.html"] = page("<div hidden><h2 id='bay-heading'>First Pallet</h2></div>")
    h.goto("/g.html")
    h.page.keyboard.press("Shift")
    h.page.evaluate("window.dispatchEvent(new Event('pagehide')); 0")
    assert "Cold Store" in h.page.evaluate("localStorage.getItem('resume-note:zero-g-shift')")
