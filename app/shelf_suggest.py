"""What to watch next, worked out from the films marked seen and their stars (planning/shelf-plan.md).
Plain scoring, no AI service: films TMDB recommends for the ones rated highest, the next films of series
under way, and more from the directors, actors, keywords and genres that come up in what was liked. Every
suggestion says why. TMDB calls are few and cached: about twenty, plus one per film checked against a
streaming service."""

import json
from typing import Optional

from sqlalchemy.orm import Session

import shelf_library
import shelf_sets
import shelf_tmdb
from shelf_models import ShelfSet
from shelf_universes import UNIVERSES

LIMIT = 30
SEEDS = 8                 # seen films whose TMDB recommendations are asked for
PROVIDER_CHECKS = 40      # films looked up one by one for "only on my service"
PER_SERIES = 3
FEW_SEEN = 5
# Keywords that say nothing about taste.
DULL_KEYWORDS = {"sequel", "aftercreditsstinger", "duringcreditsstinger", "woman director", "based on novel or book",
                 "based on comic", "based on a true story", "remake"}


def weight(stars: Optional[float]) -> float:
    """How much one seen film says "more like this": 5 stars 2.0, 3 stars 0.4, 1 star -1.2. No stars: 0.7."""
    return 0.7 if stars is None else (stars - 2.5) / 1.25


def _refs(text: Optional[str]) -> list:
    try:
        value = json.loads(text) if text else []
    except ValueError:
        return []
    return [r for r in value if isinstance(r, dict) and isinstance(r.get("id"), int)] if isinstance(value, list) else []


def taste(seen: list) -> dict:
    """{genres|directors|cast|keywords: {id: {name, score, count, best}}} from the seen films."""
    out = {"genres": {}, "directors": {}, "cast": {}, "keywords": {}}
    for item in seen:
        value = weight(item.stars)
        for kind, text in (("genres", item.genres_json), ("directors", item.directors_json),
                           ("cast", item.cast_json), ("keywords", item.keywords_json)):
            refs = _refs(text)
            for ref in refs[:5] if kind == "cast" else refs:
                if kind == "keywords" and str(ref.get("name", "")).casefold() in DULL_KEYWORDS:
                    continue
                entry = out[kind].setdefault(ref["id"], {"name": ref.get("name", ""), "score": 0.0, "count": 0,
                                                         "best": (value, item.title, item.stars)})
                entry["score"] += value
                entry["count"] += 1
                if value > entry["best"][0]:
                    entry["best"] = (value, item.title, item.stars)
    return out


def _top(table: dict, how_many: int, min_count: int = 1) -> list:
    rows = [(i, e) for i, e in table.items() if e["count"] >= min_count and e["score"] > 0.5]
    rows.sort(key=lambda r: (-r[1]["score"], -r[1]["count"], r[0]))
    return rows[:how_many]


def _stars_text(stars: Optional[float]) -> str:
    return "" if stars is None else "%g stars" % stars


def _because(title: str, stars: Optional[float]) -> str:
    if stars is not None and stars >= 3.5:
        return "Because you gave %s %s" % (title, _stars_text(stars))
    return "Because you watched %s" % title


class _Pool:
    def __init__(self, excluded: set):
        self.excluded, self.today, self.films = excluded, shelf_sets.today(), {}

    def add(self, film: dict, points: float, why: str, kind: str, on_service: bool = False, series: str = ""):
        if film["tmdb_id"] in self.excluded or not shelf_sets.released(film, self.today) or points <= 0:
            return
        entry = self.films.get(film["tmdb_id"])
        if entry is None:
            entry = self.films[film["tmdb_id"]] = {"film": film, "points": {}, "why": {}, "on_service": False,
                                                   "series": ""}
        # Several reasons of one kind add less each time, so one big group cannot bury the rest.
        had = entry["points"].get(kind, 0.0)
        entry["points"][kind] = max(had, points) + min(had, points) * 0.3
        if points >= entry["why"].get(kind, (0, ""))[0]:
            entry["why"][kind] = (points, why)
        entry["on_service"] = entry["on_service"] or on_service
        entry["series"] = entry["series"] or series


def _series(db: Session, pool: _Pool, items: dict) -> None:
    by_series = shelf_sets.seen_by_series(items)
    # A universe that gathers unrelated runs has no "next film".
    gathered = {"universe-" + u["key"] for u in UNIVERSES if not u.get("in_order")}
    for row in db.query(ShelfSet).all():
        if row.key in gathered:
            continue
        parts, _ = shelf_sets.films_of(row, items, by_series)
        seen = [items[p["tmdb_id"]] for p in parts if p["tmdb_id"] in items and items[p["tmdb_id"]].status == "seen"]
        if not seen:
            continue
        liking = sum(weight(i.stars) for i in seen) / len(seen)
        if liking <= 0:
            continue
        missing = [p for p in parts if not (p["tmdb_id"] in items and items[p["tmdb_id"]].status == "seen")]
        missing = [p for p in missing if p["tmdb_id"] not in pool.excluded]
        for place, part in enumerate(missing):
            points = (1.5 + min(liking, 2.0)) * (1.0 if place == 0 else 0.55)
            pool.add(part, points, "%s in %s: you have seen %d of %d" % (
                "Next" if place == 0 else "Also missing", row.name, len(seen), len(parts)), "series", series=row.key)


def _seeds(seen: list) -> list:
    ranked = sorted(seen, key=lambda i: (-weight(i.stars), -(shelf_library.aware(i.status_at).timestamp()
                                                              if i.status_at else 0), i.id))
    out, series = [], set()
    for item in ranked:
        if weight(item.stars) <= 0 or item.source != "tmdb" or not item.source_id.isdigit():
            continue
        if item.collection_id and item.collection_id in series:
            continue
        series.add(item.collection_id)
        out.append(item)
        if len(out) >= SEEDS:
            break
    return out


def suggest(db: Session, region: str, provider: str = "") -> dict:
    """{suggestions, note, notice, seen}. Raises shelf_tmdb.TmdbError when TMDB cannot be used at all."""
    if not shelf_tmdb.key_set():
        raise shelf_tmdb.TmdbKeyMissing()
    items = shelf_sets.movie_items(db)
    seen = [i for i in items.values() if i.status == "seen"]
    pool = _Pool(shelf_library.feed_excluded(db))
    profile = taste(seen)
    problems = []

    base = {"include_adult": "false", "include_video": "false", "language": "en-US",
            "primary_release_date.lte": pool.today}
    provider_id = None
    if provider:
        provider_id = next((p["id"] for p in shelf_tmdb.providers(region)
                            if p["name"].casefold() == provider.casefold()), None)
        if provider_id is None:
            return {"suggestions": [], "seen": len(seen), "notice": None,
                    "note": "%s is not listed as a streaming service in %s." % (provider, region)}
        base.update({"with_watch_providers": provider_id, "watch_region": region,
                     "with_watch_monetization_types": "flatrate|free|ads"})
    on_service = bool(provider_id)

    def attempt(work):
        if problems and problems[-1].retry_after:
            return
        try:
            work()
        except shelf_tmdb.TmdbError as error:
            problems.append(error)

    def from_seed(item):
        value = weight(item.stars)
        for place, film in enumerate(shelf_tmdb.recommendations(int(item.source_id))[:20]):
            pool.add(film, (0.8 + min(value, 2.0)) * (1 - place / 40), _because(item.title, item.stars), "like")

    def from_person(person_id, entry, role):
        films = shelf_tmdb.person_films(person_id, role)
        films.sort(key=lambda f: -f["vote_count"])
        best_title, best_stars = entry["best"][1], entry["best"][2]
        if role == "director":
            why = "Directed by %s, who made %s%s" % (
                entry["name"], best_title, " (%s)" % _stars_text(best_stars) if best_stars else "")
            points = 1.0 + min(entry["score"], 4) * 0.4
        else:
            why = "With %s, in %d %s you have seen" % (entry["name"], entry["count"],
                                                     "film" if entry["count"] == 1 else "films")
            points = 0.5 + min(entry["score"], 5) * 0.2
        for film in films[:15]:
            pool.add(film, points, why, role)

    def from_keyword(keyword_id, entry):
        found = shelf_tmdb.discover(dict(base, with_keywords=keyword_id, sort_by="vote_count.desc"))
        for film in found[:15]:
            pool.add(film, 0.4 + min(entry["score"], 5) * 0.15,
                     "About \"%s\", like %s" % (entry["name"], entry["best"][1]), "keyword", on_service)

    def from_genre(genre_id, entry):
        found = shelf_tmdb.discover(dict(base, with_genres=genre_id, sort_by="vote_average.desc",
                                         **{"vote_count.gte": 500}))
        for film in found[:20]:
            pool.add(film, 0.6, "Well rated %s, which you watch a lot" % entry["name"], "genre", on_service)

    def popular():
        for sort, why, extra in (("popularity.desc", "Popular right now", {}),
                                 ("vote_average.desc", "Highly rated by many people", {"vote_count.gte": 3000})):
            for film in shelf_tmdb.discover(dict(base, sort_by=sort, **extra)):
                pool.add(film, 0.3, why, "popular", on_service)

    _series(db, pool, items)
    # Everything needed from the database has been read: give the connection back before the TMDB calls,
    # so a swipe being saved at the same time never waits for one.
    db.close()
    for item in _seeds(seen):
        attempt(lambda: from_seed(item))
    for person_id, entry in _top(profile["directors"], 2):
        attempt(lambda: from_person(person_id, entry, "director"))
    for person_id, entry in _top(profile["cast"], 3, min_count=2):
        attempt(lambda: from_person(person_id, entry, "actor"))
    for keyword_id, entry in _top(profile["keywords"], 3, min_count=2):
        attempt(lambda: from_keyword(keyword_id, entry))
    for genre_id, entry in _top(profile["genres"], 3):
        attempt(lambda: from_genre(genre_id, entry))
    if len(seen) < FEW_SEEN or len(pool.films) < LIMIT:
        attempt(popular)
    if not pool.films and problems:
        raise problems[0]

    biggest = max((abs(e["score"]) for e in profile["genres"].values()), default=0) or 1

    def score(entry):
        film = entry["film"]
        likes = [profile["genres"].get(g, {}).get("score", 0) / biggest for g in film.get("genre_ids") or []]
        genre = sum(likes) / len(likes) * 1.5 if likes else 0
        votes = film.get("vote_count") or 0
        quality = ((film.get("vote_average") or 0) - 6) * 0.25 if votes >= 100 else -0.5 if "series" not in entry["points"] else 0
        return sum(entry["points"].values()) + genre + quality

    ranked = sorted(pool.films.values(), key=lambda e: (-score(e), -(e["film"].get("vote_count") or 0),
                                                        e["film"]["tmdb_id"]))
    out, per_series, checks = [], {}, 0
    for entry in ranked:
        if len(out) >= LIMIT:
            break
        film = entry["film"]
        series = entry["series"]
        if series and per_series.get(series, 0) >= PER_SERIES:
            continue
        if provider_id and not entry["on_service"]:
            if checks >= PROVIDER_CHECKS or (problems and problems[-1].retry_after):
                continue
            checks += 1
            try:
                names = shelf_tmdb.stream_names(film["tmdb_id"], region)
            except shelf_tmdb.TmdbError as error:
                problems.append(error)
                continue
            if provider.casefold() not in {n.casefold() for n in names}:
                continue
        if series:
            per_series[series] = per_series.get(series, 0) + 1
        why = [text for _, text in sorted(entry["why"].values(), key=lambda w: -w[0])][:2]
        item = items.get(film["tmdb_id"])
        out.append({"tmdb_id": film["tmdb_id"], "title": film["title"], "year": film.get("year"),
                    "poster_path": film.get("poster_path"), "genres": film.get("genres") or [],
                    "overview": film.get("overview") or "", "why": why, "status": item.status if item else None})

    note = None
    if not seen:
        note = "Nothing is marked seen yet, so these are just popular and well rated films. Swipe a few, or import your history."
    elif len(seen) < FEW_SEEN:
        note = "Only %d seen so far, so these are rough. They get better as the shelf fills." % len(seen)
    return {"suggestions": out, "seen": len(seen), "note": note,
            "notice": str(problems[0]) if problems else None}
