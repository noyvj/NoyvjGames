"""Y-6: the generated per-game info pages (game/<slug>/). Static checks, plus a short browser pass with the backend
answering, silent and unreachable. Run from the repo root:  python3 -m pytest -q scripts/tests/test_game_pages.py
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "shared" / "tests"))
import sitedata  # noqa: E402
from conftest import Harness  # noqa: E402

GAMES = sitedata.load_games()


@pytest.mark.parametrize("slug", [g["slug"] for g in GAMES])
def test_page_has_its_own_title_card_and_play_button(slug):
    html = (ROOT / "game" / slug / "index.html").read_text(encoding="utf-8")
    head = html[: html.index("</head>")]
    assert re.search(r"<title>About [^<]+ - NoyvjGames</title>", head)
    assert f'<link rel="canonical" href="{sitedata.info_url(slug)}">' in head
    assert f'property="og:image" content="{sitedata.BASE_URL}share/{slug}.png"' in head
    assert head.count('name="description"') == 1
    assert f'href="../../games/{slug}/index.html">Play ' in html
    data = json.loads(re.search(r'<script type="application/json" id="game-data">(.*?)</script>', html, re.S)
                      .group(1).replace("<\\/", "</"))
    catalog = json.loads((ROOT / "games" / slug / "achievements.json").read_text(encoding="utf-8"))
    catalog = catalog["achievements"] if isinstance(catalog, dict) else catalog
    assert [a["id"] for a in data["achievements"]] == [a["id"] for a in catalog]
    for ref in re.findall(r'(?:src|href)="(\.\./\.\./[^"#?]+)', html):
        target = (ROOT / "game" / slug / ref).resolve()
        assert target.exists(), ref
    assert f"<loc>{sitedata.info_url(slug)}</loc>" in (ROOT / "sitemap.xml").read_text(encoding="utf-8")


def test_the_pages_are_up_to_date_and_none_is_left_over():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "generate-game-pages.py"), "--check"],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


# ---- browser ------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def chromium():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:  # no browser binary
            pytest.skip(f"Chromium unavailable: {exc}")
        yield browser
        browser.close()


SLUG = "sol"
IDS = [a["id"] for a in json.loads((ROOT / "games" / SLUG / "achievements.json").read_text(encoding="utf-8"))["achievements"]]


def open_page(chromium, responses=None, token=False, size=(1440, 900), theme=None):
    init = []
    if token:
        init.append("localStorage.setItem('hub_bearer_token', 't')")
    if theme:
        init.append("localStorage.setItem('theme', '%s')" % theme)
    h = Harness(chromium, size=size, init_scripts=init)
    h.api_responses = responses or {}
    h.pages["/game/%s/" % SLUG] = (ROOT / "game" / SLUG / "index.html").read_text(encoding="utf-8")
    h.goto("/game/%s/" % SLUG)
    return h


def text(h, selector):
    return h.page.inner_text(selector).strip()


def test_with_the_backend_it_shows_rating_progress_and_most_earned(chromium):
    h = open_page(chromium, token=True, responses={
        ("GET", "/ratings-summary"): (200, {"games": {SLUG: {"average": 4.25, "count": 4}}}),
        ("GET", "/stats/games/" + SLUG): (200, {"suppressed": False, "achievements": {
            IDS[3]: {"earned_pct": 80.0}, IDS[1]: {"earned_pct": 40.0}}}),
        ("GET", "/users/me/saves"): (200, [
            {"game_id": SLUG, "updated_at": "2026-01-01T00:00:00Z", "save_data": {"achievements_earned": []}},
            {"game_id": SLUG, "updated_at": "2026-02-01T00:00:00Z",
             "save_data": {"achievements_earned": [IDS[3], IDS[0], "gone"]}},
        ]),
    })
    h.page.wait_for_function("document.querySelector('#game-progress').textContent.startsWith('You have')")
    h.page.wait_for_function("document.querySelector('#game-rating').textContent.startsWith('★')")
    h.page.wait_for_selector("#game-top .game-page-earned")
    assert "4.3 out of 5, from 4 ratings" in text(h, "#game-rating") or "4.2 out of 5" in text(h, "#game-rating")
    assert text(h, "#game-progress") == "You have completed %d%%: 2 of %d achievements." % (200 // len(IDS), len(IDS))
    first = h.page.eval_on_selector_all("#game-top li", "els => els.map(e => e.dataset.achievementId)")
    assert first[:2] == [IDS[3], IDS[1]] and len(first) == 5
    assert "80% of saves" in text(h, "#game-top li:first-child")
    assert h.errors == []
    h.close()


@pytest.mark.parametrize("size", [(1440, 900), (360, 740)])
@pytest.mark.parametrize("theme", ["dark", "light"])
def test_with_the_backend_unreachable_it_still_reads_well(chromium, size, theme):
    h = open_page(chromium, size=size, theme=theme)        # every API call answers 404
    h.page.wait_for_function("!document.querySelector('#game-rating').textContent.startsWith('Loading')")
    assert text(h, "#game-rating") == "The rating is not available right now."
    assert "Sign in on the" in text(h, "#game-progress")
    assert h.page.locator("#game-top li").count() == 5
    assert h.page.is_visible("a.game-page-play")
    assert h.page.evaluate("document.documentElement.scrollWidth") <= size[0]
    assert h.errors == []
    h.close()
