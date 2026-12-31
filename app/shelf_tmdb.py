"""The only code that talks to TMDB (the movie shelf, planning/shelf-plan.md). Standard library only.

The key is the server environment variable TMDB_API_KEY: either a v3 API key (sent as ?api_key=) or a v4
"read access token" (sent as a Bearer header). It is read at request time, never logged and never put in
an error message. Without it every call raises TmdbKeyMissing and the rest of the shelf keeps working.

Answers are cached in memory (lists for an hour, details and the genre/service lists for a day). A 429
from TMDB stops further calls until its Retry-After has passed. Tests replace `transport`, so no test
ever reaches TMDB. TMDB's text is data: callers store and send it as plain strings only.
"""

import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from typing import Optional

API = "https://api.themoviedb.org/3"
ENV_VAR = "TMDB_API_KEY"
TIMEOUT_SECONDS = 8
CACHE_MAX_ENTRIES = 600
SUMMARY_MAX_ENTRIES = 4000
LIST_TTL = 60 * 60
DETAIL_TTL = 24 * 60 * 60
REGIONS = ("US", "AU")
_POSTER_PATH = re.compile(r"^/[A-Za-z0-9._-]{1,100}$")

_lock = threading.Lock()
_cache: "OrderedDict[str, tuple]" = OrderedDict()      # key -> (expires_at, parsed JSON)
_summaries: "OrderedDict[int, dict]" = OrderedDict()   # tmdb id -> card, so a swipe needs no second call
_blocked_until = 0.0


class TmdbError(Exception):
    status = 502
    retry_after: Optional[int] = None


class TmdbKeyMissing(TmdbError):
    status = 503

    def __init__(self):
        super().__init__("The TMDB key is not set yet (set TMDB_API_KEY on the backend).")


class TmdbRateLimited(TmdbError):
    status = 429

    def __init__(self, retry_after: int):
        super().__init__("TMDB is asking us to slow down. Try again shortly.")
        self.retry_after = retry_after


class TmdbNotFound(TmdbError):
    status = 404


def key() -> str:
    return os.environ.get(ENV_VAR, "").strip()


def key_set() -> bool:
    return bool(key())


def clear_cache() -> None:
    global _blocked_until
    with _lock:
        _cache.clear()
        _summaries.clear()
        _blocked_until = 0.0


def _is_v4_token(value: str) -> bool:
    # A v3 key is 32 hex characters; a v4 read access token is a long JWT.
    return value.startswith("eyJ") or len(value) > 40


def transport(url: str, headers: dict) -> tuple:
    """GET a URL: (status, response headers with lower-case names, body bytes). Replaced in tests."""
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310 -- fixed https host
            return response.status, {k.lower(): v for k, v in response.headers.items()}, response.read()
    except urllib.error.HTTPError as error:
        return error.code, {k.lower(): v for k, v in (error.headers or {}).items()}, b""


def get(path: str, params: Optional[dict] = None, ttl: int = LIST_TTL):
    """GET /3<path> and return the parsed JSON, cached for `ttl` seconds."""
    global _blocked_until
    secret = key()
    if not secret:
        raise TmdbKeyMissing()
    params = {k: v for k, v in (params or {}).items() if v not in (None, "")}
    cache_key = path + "?" + urllib.parse.urlencode(sorted(params.items()))
    now = time.time()
    with _lock:
        hit = _cache.get(cache_key)
        if hit and hit[0] > now:
            _cache.move_to_end(cache_key)
            return hit[1]
        if _blocked_until > now:
            raise TmdbRateLimited(int(_blocked_until - now) + 1)
    headers = {"Accept": "application/json", "User-Agent": "noyvj-movie-shelf/1.0"}
    query = dict(params)
    if _is_v4_token(secret):
        headers["Authorization"] = "Bearer " + secret
    else:
        query["api_key"] = secret
    url = API + path + ("?" + urllib.parse.urlencode(query) if query else "")
    try:
        status, response_headers, body = transport(url, headers)
    except Exception:  # the error text could carry the URL (and so the key): never pass it on
        raise TmdbError("Could not reach TMDB. Try again.") from None
    if status == 429:
        try:
            wait = max(1, min(int(response_headers.get("retry-after", "10")), 120))
        except ValueError:
            wait = 10
        with _lock:
            _blocked_until = time.time() + wait
        raise TmdbRateLimited(wait)
    if status in (401, 403):
        raise TmdbError("TMDB rejected the key in TMDB_API_KEY.")
    if status == 404:
        raise TmdbNotFound("TMDB has no such entry.")
    if status != 200:
        raise TmdbError(f"TMDB answered with an error ({status}).")
    try:
        data = json.loads(body.decode("utf-8"))
    except ValueError:
        raise TmdbError("TMDB sent an answer that could not be read.") from None
    if not isinstance(data, dict):
        raise TmdbError("TMDB sent an answer that could not be read.")
    with _lock:
        _cache[cache_key] = (time.time() + ttl, data)
        _cache.move_to_end(cache_key)
        while len(_cache) > CACHE_MAX_ENTRIES:
            _cache.popitem(last=False)
    return data


# --- shaping what comes back ---------------------------------------------------------------


def clean_text(value, limit: int) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""


def poster(value) -> Optional[str]:
    return value if isinstance(value, str) and _POSTER_PATH.match(value) else None


def year_of(release_date) -> Optional[int]:
    text = release_date if isinstance(release_date, str) else ""
    return int(text[:4]) if re.match(r"^\d{4}-", text) else None


def genre_list() -> list:
    """[{id, name}] of TMDB's movie genres."""
    data = get("/genre/movie/list", {"language": "en-US"}, ttl=DETAIL_TTL)
    return [{"id": g["id"], "name": clean_text(g.get("name"), 60)}
            for g in data.get("genres", []) if isinstance(g, dict) and isinstance(g.get("id"), int)]


def _refs(rows, limit: int = 20) -> list:
    """TMDB's [{id, name, ...}] lists cut down to [{id, name}]."""
    out = []
    for row in rows or []:
        if isinstance(row, dict) and isinstance(row.get("id"), int):
            name = clean_text(row.get("name"), 120)
            if name and not any(r["id"] == row["id"] for r in out):
                out.append({"id": row["id"], "name": name})
        if len(out) >= limit:
            break
    return out


def card(movie: dict, genre_names: dict) -> Optional[dict]:
    """A TMDB movie (from a list or the details call) as the small shape the page and the database use."""
    if not isinstance(movie, dict) or not isinstance(movie.get("id"), int):
        return None
    title = clean_text(movie.get("title"), 300)
    if not title:
        return None
    if isinstance(movie.get("genres"), list):
        refs = _refs(movie["genres"])
    else:
        refs = [{"id": i, "name": genre_names[i]} for i in movie.get("genre_ids") or [] if genre_names.get(i)]
    release = clean_text(movie.get("release_date"), 10) or None
    return {
        "tmdb_id": movie["id"],
        "title": title,
        "year": year_of(release),
        "release_date": release,
        "poster_path": poster(movie.get("poster_path")),
        "overview": clean_text(movie.get("overview"), 2000),
        "genres": [g["name"] for g in refs],
        "genre_refs": refs,
    }


def remember(cards: list) -> None:
    with _lock:
        for item in cards:
            _summaries[item["tmdb_id"]] = item
            _summaries.move_to_end(item["tmdb_id"])
        while len(_summaries) > SUMMARY_MAX_ENTRIES:
            _summaries.popitem(last=False)


def cards_of(data: dict) -> list:
    try:
        names = {g["id"]: g["name"] for g in genre_list()}
    except TmdbError:
        names = {}
    cards = [c for c in (card(m, names) for m in data.get("results", []) if not (m or {}).get("adult")) if c]
    remember(cards)
    return cards


def summary(tmdb_id: int) -> dict:
    """The card for one movie: from what was already listed, else from TMDB."""
    with _lock:
        hit = _summaries.get(tmdb_id)
    if hit:
        return hit
    found = card(get(f"/movie/{int(tmdb_id)}", {"language": "en-US"}, ttl=DETAIL_TTL), {})
    if not found:
        raise TmdbNotFound("TMDB has no such movie.")
    remember([found])
    return found


def search_movies(query: str, year: Optional[int] = None, primary_year: Optional[int] = None) -> list:
    data = get("/search/movie", {"query": query, "year": year, "primary_release_year": primary_year,
                                 "include_adult": "false", "language": "en-US", "page": 1})
    results = [m for m in data.get("results", []) if isinstance(m, dict)]
    votes = {m.get("id"): (m.get("vote_count") or 0, m.get("popularity") or 0) for m in results}
    originals = {m.get("id"): clean_text(m.get("original_title"), 300) for m in results}
    cards = cards_of(data)
    return [dict(c, vote_count=votes.get(c["tmdb_id"], (0, 0))[0], original_title=originals.get(c["tmdb_id"], ""))
            for c in cards]


def providers(region: str) -> list:
    """[{id, name}] of the streaming services TMDB lists for a region (data from JustWatch)."""
    data = get("/watch/providers/movie", {"watch_region": region, "language": "en-US"}, ttl=DETAIL_TTL)
    rows = [p for p in data.get("results", []) if isinstance(p, dict) and isinstance(p.get("provider_id"), int)]
    rows.sort(key=lambda p: p.get("display_priority") or 9999)
    return [{"id": p["provider_id"], "name": clean_text(p.get("provider_name"), 80)} for p in rows]


def _availability(details: dict) -> dict:
    results = ((details.get("watch/providers") or {}).get("results")) or {}
    out = {}
    for region in REGIONS:
        entry = results.get(region) or {}

        def names(*kinds):
            seen = []
            for kind in kinds:
                for p in entry.get(kind) or []:
                    name = clean_text((p or {}).get("provider_name"), 80)
                    if name and name not in seen:
                        seen.append(name)
            return seen

        link = entry.get("link")
        if not (isinstance(link, str) and link.startswith("https://www.themoviedb.org/")):
            link = None
        out[region] = {"stream": names("flatrate", "free", "ads"), "rent": names("rent"), "buy": names("buy"),
                       "link": link}
    return out


def movie_details(tmdb_id: int) -> dict:
    data = get(f"/movie/{int(tmdb_id)}",
               {"language": "en-US", "append_to_response": "credits,keywords,watch/providers"}, ttl=DETAIL_TTL)
    found = card(data, {})
    if not found:
        raise TmdbNotFound("TMDB has no such movie.")
    remember([found])
    credits = data.get("credits") or {}
    runtime = data.get("runtime")
    collection = data.get("belongs_to_collection")
    directors = _refs([p for p in credits.get("crew") or [] if isinstance(p, dict) and p.get("job") == "Director"], 4)
    cast = _refs(credits.get("cast"), 10)
    return dict(
        found,
        runtime=runtime if isinstance(runtime, int) and runtime > 0 else None,
        directors=[r["name"] for r in directors],
        director_refs=directors,
        cast=[r["name"] for r in cast],
        cast_refs=cast,
        keyword_refs=_refs((data.get("keywords") or {}).get("keywords"), 60),
        company_refs=_refs(data.get("production_companies")),
        collection=({"id": collection["id"], "name": clean_text(collection.get("name"), 200)}
                    if isinstance(collection, dict) and isinstance(collection.get("id"), int) else None),
        backdrop_path=poster(data.get("backdrop_path")),
        availability=_availability(data),
    )


def search_named(kind: str, query: str) -> list:
    """People or companies by name, for custom filters: [{id, name, detail}]."""
    path = {"people": "/search/person", "companies": "/search/company"}[kind]
    data = get(path, {"query": query, "page": 1}, ttl=DETAIL_TTL)
    out = []
    for row in data.get("results", [])[:8]:
        if not isinstance(row, dict) or not isinstance(row.get("id"), int):
            continue
        if kind == "people":
            known = [clean_text(m.get("title") or m.get("name"), 60) for m in row.get("known_for") or []
                     if isinstance(m, dict)]
            detail = ", ".join([x for x in known if x][:2])
        else:
            detail = clean_text(row.get("origin_country"), 4)
        out.append({"id": row["id"], "name": clean_text(row.get("name"), 120), "detail": detail})
    return out


# --- sets, pictures and suggestions --------------------------------------------------------------


def _number(value) -> float:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def films(rows) -> list:
    """A TMDB list of movies as cards that also carry genre ids, votes and the backdrop (adult titles left out)."""
    try:
        names = {g["id"]: g["name"] for g in genre_list()}
    except TmdbError:
        names = {}
    out, plain = [], []
    for row in rows or []:
        if not isinstance(row, dict) or row.get("adult"):
            continue
        found = card(row, names)
        if not found:
            continue
        plain.append(found)
        ids = row.get("genre_ids") or [g.get("id") for g in row.get("genres") or [] if isinstance(g, dict)]
        out.append(dict(found, genre_ids=[i for i in ids if isinstance(i, int)],
                        vote_count=int(_number(row.get("vote_count"))), vote_average=_number(row.get("vote_average")),
                        backdrop_path=poster(row.get("backdrop_path"))))
    remember(plain)
    return out


def collection(collection_id: int) -> dict:
    """A TMDB film series: {name, backdrop_path, parts}."""
    data = get(f"/collection/{int(collection_id)}", {"language": "en-US"}, ttl=DETAIL_TTL)
    return {"name": clean_text(data.get("name"), 200), "backdrop_path": poster(data.get("backdrop_path")),
            "parts": films(data.get("parts"))}


def discover(params: dict, max_pages: int = 1) -> list:
    out, page = [], 1
    while page <= max_pages:
        data = get("/discover/movie", dict(params, page=page), ttl=DETAIL_TTL)
        out += films(data.get("results"))
        total = data.get("total_pages")
        if not isinstance(total, int) or page >= total:
            break
        page += 1
    return out


def recommendations(tmdb_id: int) -> list:
    return films(get(f"/movie/{int(tmdb_id)}/recommendations", {"language": "en-US", "page": 1},
                     ttl=DETAIL_TTL).get("results"))


def person_films(person_id: int, role: str) -> list:
    """The films a person directed, or had a main part in (role "director" or "actor")."""
    data = get(f"/person/{int(person_id)}/movie_credits", {"language": "en-US"}, ttl=DETAIL_TTL)
    if role == "director":
        rows = [r for r in data.get("crew") or [] if isinstance(r, dict) and r.get("job") == "Director"]
    else:
        rows = [r for r in data.get("cast") or [] if isinstance(r, dict) and _number(r.get("order")) < 8]
    return films(rows)


def stream_names(tmdb_id: int, region: str) -> list:
    """The services a movie streams on in one region (data from JustWatch)."""
    data = get(f"/movie/{int(tmdb_id)}/watch/providers", ttl=DETAIL_TTL)
    return _availability({"watch/providers": data})[region]["stream"]


def film_images(tmdb_id: int) -> dict:
    """Official title logos, stills and posters of a movie, best first, as image paths."""
    data = get(f"/movie/{int(tmdb_id)}/images", {"include_image_language": "en,null"}, ttl=DETAIL_TTL)

    def paths(kind, order, limit):
        rows = [r for r in data.get(kind) or [] if isinstance(r, dict) and poster(r.get("file_path"))]
        rows.sort(key=order)
        return [r["file_path"] for r in rows[:limit]]

    def liked(r):
        return -_number(r.get("vote_average"))

    return {
        "logos": paths("logos", lambda r: (r["file_path"].endswith(".svg"), r.get("iso_639_1") != "en", liked(r)), 6),
        "stills": paths("backdrops", lambda r: (r.get("iso_639_1") is not None, liked(r)), 12),   # textless first
        "posters": paths("posters", lambda r: (r.get("iso_639_1") != "en", liked(r)), 8),
    }
