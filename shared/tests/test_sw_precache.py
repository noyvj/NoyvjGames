"""The service worker installs with cache.addAll, which fails as a whole on one duplicate or missing file."""
import collections
import json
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


# --- F-12: every file a hub game loads at boot is precached ------------------------------------------------------
#
# Derived from the pages themselves: each hub game's index.html and pc.html, their <script>/<link> files, and every
# file name those scripts (and theirs) spell out, plus a named folder of data ("content/"). Lazy packs
# (modules.json) are fetched on demand by design and stay out.

TAG_RE = re.compile(r"""<(?:script|link)\b[^>]*?\b(?:src|href)\s*=\s*["']([^"'#?]+)""")
NAME_RE = re.compile(r"""["'`]((?:\.{1,2}/)*(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.(?:js|py|json|css))["'`?]""")
FOLDER_RE = re.compile(r"""["'`](content|data)/["'`]""")


def hub_slugs():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    return sorted(set(re.findall(r'data-game-slug="([a-z0-9-]+)"', html)))


def _resolve(bases, ref):
    for base in bases:
        target = posixpath.normpath(posixpath.join(base, ref))
        if not target.startswith("..") and (ROOT / target).is_file():
            return target
    return None


def boot_files(page):
    base = posixpath.dirname(page)
    found = {page}
    todo = [(page, re.sub(r"<!--.*?-->", "", (ROOT / page).read_text(encoding="utf-8"), flags=re.S))]
    while todo:
        name, text = todo.pop()
        refs = NAME_RE.findall(text) + (TAG_RE.findall(text) if name.endswith(".html") else [])
        for folder in FOLDER_RE.findall(text):
            refs += [f"{folder}/{p.name}" for p in (ROOT / base / folder).glob("*.json")]
        for ref in refs:
            if re.match(r"^[a-z]+:|^//", ref):
                continue
            target = _resolve([base, posixpath.dirname(name)], ref)     # fetches are relative to the page
            if target is None or target == "sw.js" or target in found:
                continue
            found.add(target)
            if target.endswith(".js"):
                code = re.sub(r"/\*.*?\*/", "", (ROOT / target).read_text(encoding="utf-8"), flags=re.S)
                todo.append((target, re.sub(r"(?m)^\s*//.*$", "", code)))
    return found


def lazy_packs(slug):
    manifest = ROOT / "games" / slug / "modules.json"
    if not manifest.is_file():
        return set()
    packs = json.loads(manifest.read_text(encoding="utf-8")).get("packs", [])
    return {posixpath.normpath(f"games/{slug}/{pack['url'].split('?')[0]}") for pack in packs}


def test_every_file_a_hub_game_loads_at_boot_is_precached():
    precached = {posixpath.normpath(url) for url in precache_urls() if url}
    assert len(hub_slugs()) > 40
    missing = {}
    for slug in hub_slugs():
        for name in ("index.html", "pc.html"):
            page = f"games/{slug}/{name}"
            if (ROOT / page).is_file():
                gap = boot_files(page) - precached - lazy_packs(slug)
                if gap:
                    missing.setdefault(slug, set()).update(gap)
    assert not missing, "add these to PRECACHE_URLS in sw.js: " + str({k: sorted(v) for k, v in missing.items()})


def test_the_derivation_sees_through_the_ways_games_name_their_files():
    assert "games/champ-de-mots/champ_leech.py" in boot_files("games/champ-de-mots/index.html")      # a list in boot.js
    assert "games/overclock/content/ships.json" in boot_files("games/overclock/index.html")          # a built name
    assert "shared/offline-status.js" in boot_files("games/herd/pc.html")                            # a script tag


def test_every_cdn_script_a_hub_game_loads_is_fetched_when_the_worker_installs():
    text = (ROOT / "sw.js").read_text(encoding="utf-8")
    base = re.search(r'const PYODIDE_BASE = "([^"]+)"', text).group(1)
    block = re.search(r"const RUNTIME_PRECACHE_URLS = \[(.*?)\]\.map(.*?)\]\);", text, re.S)
    urls = [base + name for name in re.findall(r'"([^"]+)"', block.group(1))]
    urls += re.findall(r'"(https://[^"]+)"', block.group(2))
    used = set()
    for slug in hub_slugs():
        page = (ROOT / "games" / slug / "index.html").read_text(encoding="utf-8")
        used |= set(re.findall(r'<script[^>]*src="(https://cdn\.jsdelivr\.net/[^"]+)"', page))
    assert used and used <= set(urls), used - set(urls)
    assert len(urls) == len(set(urls))


# The hub's own pages, offline. Owner-only extras are left out: they do nothing for anyone else.
OWNER_ONLY = {"owner-playtest.js", "owner-playtest.css", "owner-playtest.json", "shared/owner-links.js"}
LIVE_DOC_DATA = {"game-roadmap-data.json"}      # the roadmap also reads CLAUDE.md, so offline it says it cannot load


def test_every_page_the_hub_links_to_is_precached_with_the_files_it_loads():
    precached = {posixpath.normpath(url) for url in precache_urls() if url}
    precached.add("index.html")                                                    # stored as "./"
    hub = (ROOT / "index.html").read_text(encoding="utf-8")
    pages = sorted(set(re.findall(r'href="([a-z0-9-]+\.html)', hub)) | {"index.html"})
    assert len(pages) > 15
    missing = {}
    for page in pages:
        gap = boot_files(page) - precached - OWNER_ONLY - LIVE_DOC_DATA
        if gap:
            missing[page] = sorted(gap)
    assert not missing, "add these to PRECACHE_URLS in sw.js: " + str(missing)


def test_every_listed_games_source_list_is_precached():
    precached = {posixpath.normpath(url) for url in precache_urls() if url}
    files = [f"games/{slug}/sources.json" for slug in hub_slugs()]
    assert [f for f in files if (ROOT / f).is_file() and f not in precached] == []
