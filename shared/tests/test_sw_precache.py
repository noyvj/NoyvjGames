"""The service worker installs with cache.addAll, which fails as a whole on one duplicate or missing file."""
import collections
import pathlib
import posixpath
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]


def precache_urls():
    text = (ROOT / "sw.js").read_text(encoding="utf-8")
    block = re.search(r"const PRECACHE_URLS = \[(.*?)\n\];", text, re.S).group(1)
    return re.findall(r'^\s*"([^"]*)"', block, re.M)


def test_no_url_is_precached_twice():
    # compare resolved paths: "games/x/../../shared/y.py" is the same request as "shared/y.py"
    counts = collections.Counter(posixpath.normpath(url) if url else url for url in precache_urls())
    assert [url for url, n in counts.items() if n > 1] == []


def test_every_precached_file_exists():
    urls = precache_urls()
    assert len(urls) > 100
    missing = [u for u in urls if u not in ("", "./") and not u.startswith("http")
               and not (ROOT / u.split("?")[0]).exists()]
    assert missing == []
