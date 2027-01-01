"""The shelf's rules: what each swipe does to an item, the hide schedule, undo, what stays out of the feed,
saved filters and presets, and keeping each item's catalogue facts. No routes; the one call to TMDB is
`enrich` (everything else is passed a card)."""

import json
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import shelf_tmdb
from shelf_models import ShelfAction, ShelfCustomEntry, ShelfItem

HIDE_DAYS = (30, 90, 180, 365)   # first hide, second, third, then every later one
UNSURE_DAYS = 30
UNDO_LOG_MAX = 100
ACTIONS = ("seen", "want", "hide", "unsure", "unhide", "remove")
LISTS = ("seen", "want", "unsure", "hidden")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def aware(value: Optional[datetime]) -> Optional[datetime]:
    """sqlite hands times back without a zone; they were all written as UTC."""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def iso(value: Optional[datetime]) -> Optional[str]:
    return aware(value).isoformat() if value is not None else None


def hide_days(hide_count: int) -> int:
    """Days hidden for the `hide_count`-th hide (1, 2, ...). Never forever."""
    return HIDE_DAYS[max(1, min(hide_count, len(HIDE_DAYS))) - 1]


def json_list(text: Optional[str]) -> list:
    try:
        value = json.loads(text) if text else []
    except ValueError:
        return []
    return value if isinstance(value, list) else []


def item_out(item: ShelfItem) -> dict:
    """The compact shape the page's lists use."""
    return {
        "id": item.id,
        "media_type": item.media_type,
        "tmdb_id": int(item.source_id) if item.source == "tmdb" and item.source_id.isdigit() else None,
        "title": item.title,
        "year": item.year,
        "poster_path": item.poster_path,
        "genres": [g["name"] for g in json_list(item.genres_json)],
        "status": item.status,
        "stars": item.stars,
        "status_at": iso(item.status_at),
        "hide_count": item.hide_count,
        "hidden_until": iso(item.hidden_until),
        "unsure_until": iso(item.unsure_until),
        "spine_colour": item.spine_colour,
    }


def item_export(item: ShelfItem) -> dict:
    """Everything kept about an item, for the JSON export."""
    return dict(
        item_out(item), source=item.source, source_id=item.source_id, series=item.series,
        series_number=item.series_number, release_date=item.release_date, runtime=item.runtime,
        backdrop_path=item.backdrop_path, genre_refs=json_list(item.genres_json),
        keywords=json_list(item.keywords_json), directors=json_list(item.directors_json), cast=json_list(item.cast_json),
        production_companies=json_list(item.companies_json),
        collection={"id": item.collection_id, "name": item.collection_name} if item.collection_id else None,
        details_at=iso(item.details_at))


def find_item(db: Session, tmdb_id: int, media_type: str = "movie") -> Optional[ShelfItem]:
    return db.query(ShelfItem).filter(
        ShelfItem.media_type == media_type, ShelfItem.source == "tmdb", ShelfItem.source_id == str(tmdb_id)).first()


def apply_card(item: ShelfItem, card: dict) -> None:
    """Refresh the stored catalogue facts of an item from a TMDB card."""
    item.title = card["title"]
    item.year = card.get("year")
    item.release_date = card.get("release_date")
    item.poster_path = card.get("poster_path")
    if card.get("genre_refs"):
        item.genres_json = json.dumps(card["genre_refs"])


def apply_details(item: ShelfItem, details: dict, now: Optional[datetime] = None) -> None:
    """Store everything from shelf_tmdb.movie_details()."""
    apply_card(item, details)
    item.runtime = details.get("runtime")
    item.backdrop_path = details.get("backdrop_path")
    item.keywords_json = json.dumps(details.get("keyword_refs") or [])
    item.directors_json = json.dumps(details.get("director_refs") or [])
    item.cast_json = json.dumps(details.get("cast_refs") or [])
    item.companies_json = json.dumps(details.get("company_refs") or [])
    collection = details.get("collection") or {}
    item.collection_id, item.collection_name = collection.get("id"), collection.get("name")
    item.details_at = now or utcnow()


def enrich(item: ShelfItem) -> None:
    """Fetch and store an item's full details unless it has them. Raises shelf_tmdb.TmdbError; a film TMDB
    no longer has is marked as looked up, so it is not asked for again."""
    if item.details_at is not None or item.source != "tmdb" or not item.source_id.isdigit():
        return
    try:
        apply_details(item, shelf_tmdb.movie_details(int(item.source_id)))
    except shelf_tmdb.TmdbNotFound:
        item.details_at = utcnow()


def _missing_details(db: Session):
    return db.query(ShelfItem).filter(ShelfItem.source == "tmdb", ShelfItem.status.isnot(None),
                                      ShelfItem.details_at.is_(None))


def details_missing(db: Session) -> int:
    return _missing_details(db).count()


def backfill(db: Session, limit: int) -> dict:
    """Fill in details that could not be fetched when the film was saved, a few per call."""
    if not shelf_tmdb.key_set():
        raise shelf_tmdb.TmdbKeyMissing()
    filled, problem = 0, None
    for item in _missing_details(db).order_by(ShelfItem.id).limit(limit).all():
        try:
            enrich(item)
        except shelf_tmdb.TmdbError as error:
            problem = error
            if error.retry_after:
                break
            continue      # one film TMDB cannot answer for must not block the rest
        db.commit()
        filled += 1
    return {"filled": filled, "remaining": details_missing(db), "error": str(problem) if problem else None,
            "retry_after": problem.retry_after if problem else None}


def create_item(db: Session, card: dict) -> ShelfItem:
    """A new row for a card, flushed (not committed). If another request made it first, that row."""
    item = ShelfItem(media_type="movie", source="tmdb", source_id=str(card["tmdb_id"]), hide_count=0)
    apply_card(item, card)
    try:
        with db.begin_nested():
            db.add(item)
            db.flush()
    except IntegrityError:
        item = find_item(db, card["tmdb_id"])
    return item


def _snapshot(item: ShelfItem) -> str:
    return json.dumps({"status": item.status, "stars": item.stars, "status_at": iso(item.status_at),
                       "hide_count": item.hide_count, "hidden_until": iso(item.hidden_until),
                       "unsure_until": iso(item.unsure_until)})


def apply_action(db: Session, item: ShelfItem, action: str, stars: Optional[float] = None,
                 now: Optional[datetime] = None) -> Optional[ShelfAction]:
    """Do one swipe or button press. Returns the undo entry, or None when there was nothing to do.
    Raises ValueError for an action that does not fit the item."""
    now = now or utcnow()
    previous = _snapshot(item)
    if action == "seen":
        if item.status != "seen":
            item.status_at = now
        elif stars is None:
            return None
        item.status = "seen"
        if stars is not None:
            item.stars = stars
        item.hidden_until = item.unsure_until = None
    elif action == "want":
        if item.status == "want":
            return None
        item.status, item.status_at = "want", now
        item.hidden_until = item.unsure_until = None
    elif action == "hide":
        if item.status == "hidden" and item.hidden_until and aware(item.hidden_until) > now:
            return None   # already hidden: a second press must not lengthen it
        item.hide_count = (item.hide_count or 0) + 1
        item.status, item.status_at = "hidden", now
        item.hidden_until = now + timedelta(days=hide_days(item.hide_count))
        item.unsure_until = None
    elif action == "unsure":
        item.status, item.status_at = "unsure", now
        item.unsure_until = now + timedelta(days=UNSURE_DAYS)
        item.hidden_until = None
    elif action == "unhide":
        if item.status != "hidden":
            raise ValueError("That movie is not hidden.")
        item.status = item.status_at = item.hidden_until = None
    elif action == "remove":
        if item.status is None:
            return None
        item.status = item.status_at = item.hidden_until = item.unsure_until = item.stars = None
        # Gone from the collection, so gone from the hand-arranged shelves too.
        db.query(ShelfCustomEntry).filter(ShelfCustomEntry.item_id == item.id).delete(synchronize_session=False)
    else:
        raise ValueError("Unknown action.")
    entry = ShelfAction(item_id=item.id, action=action, previous_json=previous)
    db.add(entry)
    db.flush()
    stale = db.query(ShelfAction.id).order_by(ShelfAction.id.desc()).offset(UNDO_LOG_MAX).all()
    if stale:
        db.query(ShelfAction).filter(ShelfAction.id.in_([r.id for r in stale])).delete(synchronize_session=False)
    return entry


def undo(db: Session, action_id: int) -> ShelfItem:
    """Put an item back as it was before one action. Only the item's latest action can be undone."""
    entry = db.get(ShelfAction, action_id)
    if entry is None:
        raise LookupError("There is nothing to undo there.")
    newer = db.query(ShelfAction.id).filter(ShelfAction.item_id == entry.item_id, ShelfAction.id > entry.id).first()
    if newer:
        raise ValueError("Something newer happened to that movie, so this can no longer be undone.")
    item = db.get(ShelfItem, entry.item_id)
    before = json.loads(entry.previous_json)

    def when(value):
        return datetime.fromisoformat(value) if value else None

    item.status, item.stars, item.hide_count = before["status"], before["stars"], before["hide_count"]
    item.status_at = when(before["status_at"])
    item.hidden_until = when(before["hidden_until"])
    item.unsure_until = when(before["unsure_until"])
    db.delete(entry)
    return item


def feed_excluded(db: Session, now: Optional[datetime] = None) -> set:
    """TMDB ids the feed must leave out: seen, to watch, still hidden, still "not sure"."""
    now = now or utcnow()
    rows = db.query(ShelfItem.source_id, ShelfItem.status, ShelfItem.hidden_until, ShelfItem.unsure_until).filter(
        ShelfItem.media_type == "movie", ShelfItem.source == "tmdb", ShelfItem.status.isnot(None)).all()
    out = set()
    for source_id, status, hidden_until, unsure_until in rows:
        if status in ("seen", "want") \
                or (status == "hidden" and hidden_until and aware(hidden_until) > now) \
                or (status == "unsure" and unsure_until and aware(unsure_until) > now):
            if source_id.isdigit():
                out.add(int(source_id))
    return out


def counts(db: Session) -> dict:
    out = {name: 0 for name in LISTS}
    for (status,) in db.query(ShelfItem.status).filter(ShelfItem.status.isnot(None)).all():
        if status in out:
            out[status] += 1
    return out


# --- filters -------------------------------------------------------------------------------------
# TMDB ids used by the presets: genres 27 horror, 35 comedy, 16 animation, 878 science fiction;
# companies 420 Marvel Studios, 3 Pixar, 10342 Studio Ghibli, 41077 A24. Streaming services are named,
# not numbered, because TMDB numbers them per region.


def _decade(start: int) -> dict:
    return {"id": f"decade-{start}", "name": f"{start}s", "filters": {"year_from": start, "year_to": start + 9}}


PRESETS = [
    {"id": "popular", "name": "Popular", "filters": {}},
    {"id": "most-voted", "name": "Big ones", "filters": {"sort": "most_voted"}},
    {"id": "marvel", "name": "Marvel", "filters": {"company": {"id": 420, "name": "Marvel Studios"}}},
    {"id": "horror", "name": "Horror", "filters": {"genres": [27]}},
    {"id": "comedy", "name": "Comedy", "filters": {"genres": [35]}},
    {"id": "scifi", "name": "Sci-fi", "filters": {"genres": [878]}},
    {"id": "animation", "name": "Animation", "filters": {"genres": [16]}},
    {"id": "pixar", "name": "Pixar", "filters": {"company": {"id": 3, "name": "Pixar"}}},
    {"id": "ghibli", "name": "Studio Ghibli", "filters": {"company": {"id": 10342, "name": "Studio Ghibli"}}},
    {"id": "a24", "name": "A24", "filters": {"company": {"id": 41077, "name": "A24"}}},
    {"id": "netflix", "name": "On Netflix", "filters": {"provider": "Netflix"}},
    {"id": "prime", "name": "On Prime Video", "filters": {"provider": "Amazon Prime Video"}},
    {"id": "disney", "name": "On Disney+", "filters": {"provider": "Disney Plus"}},
    {"id": "stan", "name": "On Stan", "filters": {"provider": "Stan"}, "regions": ["AU"]},
    {"id": "hulu", "name": "On Hulu", "filters": {"provider": "Hulu"}, "regions": ["US"]},
    _decade(2020), _decade(2010), _decade(2000), _decade(1990), _decade(1980), _decade(1970),
]


def _more(group: str, preset_id: str, name: str, **filters) -> dict:
    """A preset kept behind the page's "More filters" chip, so the chip row does not grow."""
    return {"id": preset_id, "name": name, "group": group, "filters": filters}


PRESETS += [_more("Genres", f"genre-{number}", name, genres=[number]) for number, name in (
    (28, "Action"), (12, "Adventure"), (80, "Crime"), (99, "Documentary"), (18, "Drama"), (10751, "Family"),
    (14, "Fantasy"), (36, "History"), (10402, "Music"), (9648, "Mystery"), (10749, "Romance"), (53, "Thriller"),
    (10752, "War"), (37, "Western"))]
PRESETS += [
    _more("Older films", "decade-1960", "1960s", year_from=1960, year_to=1969),
    _more("Older films", "decade-1950", "1950s", year_from=1950, year_to=1959),
    _more("Older films", "before-1950", "Before 1950", year_to=1949),
    _more("Older films", "classics", "Classics (top rated, before 1980)", year_to=1979, sort="top_rated"),
    _more("Picks", "top-rated", "Top rated", sort="top_rated"),
    _more("Picks", "newest", "Newest", sort="newest"),
    _more("Picks", "animated-family", "Animated family", genres=[16, 10751]),
    _more("Picks", "horror-comedy", "Horror comedy", genres=[27, 35]),
    _more("Picks", "rom-com", "Romantic comedy", genres=[10749, 35]),
]
SORTS = {"popular": "popularity.desc", "most_voted": "vote_count.desc", "top_rated": "vote_average.desc",
         "newest": "primary_release_date.desc"}


def discover_params(filters: dict, provider_id: Optional[int], region: str, today: str) -> dict:
    """The /discover/movie parameters for a filter."""
    sort = filters.get("sort") or "popular"
    params = {"include_adult": "false", "include_video": "false", "language": "en-US",
              "sort_by": SORTS.get(sort, SORTS["popular"]), "primary_release_date.lte": today}
    if sort == "top_rated":
        params["vote_count.gte"] = 200
    elif sort == "newest":
        params["vote_count.gte"] = 20
    if filters.get("genres"):
        params["with_genres"] = ",".join(str(int(g)) for g in filters["genres"])
    if filters.get("year_from"):
        params["primary_release_date.gte"] = f"{int(filters['year_from'])}-01-01"
    if filters.get("year_to"):
        params["primary_release_date.lte"] = min(today, f"{int(filters['year_to'])}-12-31")
    if filters.get("person"):
        params["with_people"] = int(filters["person"]["id"])
    if filters.get("company"):
        params["with_companies"] = int(filters["company"]["id"])
    if provider_id:
        params["with_watch_providers"] = provider_id
        params["watch_region"] = region
        params["with_watch_monetization_types"] = "flatrate|free|ads"
    return params
