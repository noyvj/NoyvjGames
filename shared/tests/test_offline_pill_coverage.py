"""F-12: every page that shows how other players did also has the "offline, community stats paused" pill
(shared/offline-status.js). The hub is the exception: its own offline banner says it, so the pill stays away."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHOWS = re.compile(r'<script src="[^"]*(?:shared/(?:community-index|community-pool|leaderboard|achievement-stats|social)|'
                   r'community-(?:compare|rival|resilience|coastline)|game-page)\.js"')


def test_pages_that_show_community_stats_load_the_pill():
    pages = [*ROOT.glob("*.html"), *ROOT.glob("games/*/index.html"), *ROOT.glob("games/*/pc.html"), *ROOT.glob("game/*/index.html")]
    pages.append(ROOT / "achievements.html")    # fetches the rarity figures from its own inline script
    missing = []
    for page in pages:
        html = page.read_text(encoding="utf-8")
        shows = SHOWS.search(html) or page.name == "achievements.html"
        if not shows or "shared/offline-status.js" in html:
            continue
        if "shared/achievement-stats.js" in html:   # it brings the pill with it (Trade Empire)
            continue
        missing.append(str(page.relative_to(ROOT)))
    assert missing == []


def test_achievement_stats_brings_the_pill_and_the_hub_banner_says_it():
    assert "offline-status.js" in (ROOT / "shared/achievement-stats.js").read_text(encoding="utf-8")
    assert "Community stats are paused." in (ROOT / "hub-status.js").read_text(encoding="utf-8")
