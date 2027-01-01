"""Film series and universes for the movie shelf (planning/shelf-plan.md): which sets the owner has started,
what is missing from each, and the spine art of a set's own shelf. No routes. A set's film list comes from
TMDB and is kept in shelf_sets for a week; only films already released count."""

import json
from datetime import timedelta
from typing import Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import shelf_library
import shelf_tmdb
from shelf_models import ShelfArt, ShelfItem, ShelfSet
from shelf_universes import UNIVERSES

SET_DAYS = 7              # a stored film list is asked for again after this
UNIVERSE_PAGES = 8        # 20 films a page
MAX_PARTS = 150           # no more than a bulk add can undo
TOP_DEFAULT = (50.0, 25.0, 1.6)     # across, down, zoom
_PART_KEYS = ("tmdb_id", "title", "year", "release_date", "poster_path", "backdrop_path", "genre_refs",
              "genre_ids", "vote_count", "vote_average", "overview")


def today() -> str:
    return shelf_library.utcnow().date().isoformat()


def released(part: dict, now: Optional[str] = None) -> bool:
    return bool(part.get("release_date")) and part["release_date"] <= (now or today())


def _parts(row: ShelfSet) -> list:
    try:
        value = json.loads(row.parts_json or "[]")
    except ValueError:
        return []
    return value if isinstance(value, list) else []


def movie_items(db: Session) -> dict:
    """{tmdb id: ShelfItem} of every film the shelf knows."""
    rows = db.query(ShelfItem).filter(ShelfItem.media_type == "movie", ShelfItem.source == "tmdb").all()
    return {int(r.source_id): r for r in rows if r.source_id.isdigit()}


def _universe(key: str) -> Optional[dict]:
    return next((u for u in UNIVERSES if "universe-" + u["key"] == key), None)


def wanted_keys(items: dict) -> dict:
    """{set key: name} of the sets worth listing: the series of every seen film, and each universe once
    anything is seen (only its film list can say whether a seen film belongs to it)."""
    seen = [i for i in items.values() if i.status == "seen"]
    out = {}
    if seen:      # universes first, so they are looked up before a long queue of series
        for rule in UNIVERSES:
            out["universe-" + rule["key"]] = rule["name"]
    for item in sorted(seen, key=lambda i: i.id):
        if item.collection_id:
            out["collection-%d" % item.collection_id] = item.collection_name or "Film series"
    return out


def _stored(db: Session) -> dict:
    return {r.key: r for r in db.query(ShelfSet).all()}


def _stale(row: Optional[ShelfSet]) -> bool:
    return row is None or row.fetched_at is None \
        or shelf_library.aware(row.fetched_at) < shelf_library.utcnow() - timedelta(days=SET_DAYS)


def pending_keys(db: Session, items: dict) -> list:
    stored = _stored(db)
    missing = [k for k in wanted_keys(items) if stored.get(k) is None]
    old = [k for k in wanted_keys(items) if stored.get(k) is not None and _stale(stored[k])]
    return missing + old


def _fetch_universe(rule: dict) -> dict:
    params = {"include_adult": "false", "include_video": "false", "language": "en-US",
              "sort_by": "primary_release_date.asc", "primary_release_date.lte": today(),
              "with_companies": "|".join(str(c) for c in rule["company_ids"]),
              "with_runtime.gte": rule["min_runtime"],
              "without_genres": ",".join(str(g) for g in rule["without_genres"])}
    if rule.get("keyword_id"):
        params["with_keywords"] = rule["keyword_id"]
    if rule.get("without_keyword_id"):
        params["without_keywords"] = rule["without_keyword_id"]
    if rule.get("release_types"):
        params["with_release_type"] = "|".join(str(t) for t in rule["release_types"])
        params["region"] = rule["region"]
    found = {c["tmdb_id"]: c for c in shelf_tmdb.discover(params, UNIVERSE_PAGES)}
    # The overrides first, so a long list can never push them off the end.
    parts = []
    for tmdb_id in rule["include"]:
        try:
            parts.append(found.get(tmdb_id) or shelf_tmdb.summary(tmdb_id))
        except shelf_tmdb.TmdbNotFound:
            continue          # an id TMDB has dropped must not empty the whole set
    # The genres are checked here as well, so the rule holds whatever TMDB makes of without_genres.
    unwanted = set(rule["without_genres"])
    skip = set(rule["include"]) | set(rule["exclude"])
    parts += [c for i, c in found.items() if i not in skip and not unwanted.intersection(c.get("genre_ids") or [])]
    return {"name": rule["name"], "backdrop_path": None, "parts": parts}


def fetch_set(db: Session, key: str, fallback_name: str) -> None:
    """Ask TMDB for one set's films and store them (not committed). A set TMDB no longer has is stored
    empty, so it is not asked for again until next week."""
    try:
        if key.startswith("collection-"):
            data = shelf_tmdb.collection(int(key.split("-", 1)[1]))
        else:
            data = _fetch_universe(_universe(key))
    except shelf_tmdb.TmdbNotFound:
        data = {"name": fallback_name, "backdrop_path": None, "parts": []}
    row = db.query(ShelfSet).filter(ShelfSet.key == key).first()
    if row is None:
        row = ShelfSet(key=key, name=fallback_name)
        try:
            with db.begin_nested():
                row.parts_json = "[]"
                db.add(row)
                db.flush()
        except IntegrityError:
            row = db.query(ShelfSet).filter(ShelfSet.key == key).first()
    row.name = data["name"] or fallback_name
    row.backdrop_path = data["backdrop_path"]
    row.parts_json = json.dumps([{k: p.get(k) for k in _PART_KEYS} for p in data["parts"][:MAX_PARTS]])
    row.fetched_at = shelf_library.utcnow()


def refresh(db: Session, limit: int) -> dict:
    """Fetch up to `limit` missing or old sets, committing each. Raises TmdbKeyMissing without a key."""
    if not shelf_tmdb.key_set():
        raise shelf_tmdb.TmdbKeyMissing()
    items = movie_items(db)
    names = wanted_keys(items)
    fetched, problem = 0, None
    for key in pending_keys(db, items)[:limit]:
        try:
            fetch_set(db, key, names[key])
        except shelf_tmdb.TmdbError as error:
            db.rollback()
            problem = error
            if error.retry_after:
                break
            continue
        db.commit()
        fetched += 1
        if key.startswith("universe-"):
            break     # a universe can take many TMDB calls: one to a request, the page asks again
    return {"fetched": fetched, "pending": len(pending_keys(db, items)), "error": str(problem) if problem else None,
            "retry_after": problem.retry_after if problem else None}


def seen_by_series(items: dict) -> dict:
    """{series id: [tmdb ids seen]}, worked out once for all the sets."""
    out = {}
    for tmdb_id, item in items.items():
        if item.collection_id and item.status == "seen":
            out.setdefault(item.collection_id, []).append(tmdb_id)
    return out


def films_of(row: ShelfSet, items: dict, by_series: Optional[dict] = None) -> tuple:
    """(released films in release order, how many are still to come). A film on the shelf that says it is in
    this series counts even if the stored list is older than it."""
    parts = {p["tmdb_id"]: p for p in _parts(row) if isinstance(p.get("tmdb_id"), int)}
    if row.key.startswith("collection-"):
        number = int(row.key.split("-", 1)[1])
        for tmdb_id in (seen_by_series(items) if by_series is None else by_series).get(number, []):
            if tmdb_id not in parts:
                item = items[tmdb_id]
                parts[tmdb_id] = {"tmdb_id": tmdb_id, "title": item.title, "year": item.year,
                                  "release_date": item.release_date or ("%d-01-01" % item.year if item.year else None),
                                  "poster_path": item.poster_path, "backdrop_path": item.backdrop_path}
    now = today()
    out = sorted((p for p in parts.values() if released(p, now)),
                 key=lambda p: (p["release_date"], p["tmdb_id"]))
    return out, len(parts) - len(out)


def _film(part: dict, item: Optional[ShelfItem]) -> dict:
    return {"tmdb_id": part["tmdb_id"], "title": part["title"], "year": part.get("year"),
            "release_date": part.get("release_date"), "poster_path": part.get("poster_path"),
            "status": item.status if item else None}


def _marvel_tag(parts: list, items: dict, mcu_ids: set, other_ids: set) -> Optional[str]:
    """Where a film series stands: in the MCU, partly, or Marvel but outside it (the Fox X-Men films)."""
    if not mcu_ids:
        return None
    inside = sum(p["tmdb_id"] in mcu_ids for p in parts)
    if inside:
        return "In the MCU" if inside == len(parts) else "Partly in the MCU"
    if any(p["tmdb_id"] in other_ids for p in parts):
        return "Marvel, not MCU"
    for part in parts:
        item = items.get(part["tmdb_id"])
        if item and "marvel" in (item.companies_json or "").casefold():
            return "Marvel, not MCU"
    return None


def overview(db: Session) -> dict:
    """"Finish this collection": universes first, then every series of two or more released films with at
    least one seen, closest to complete first; finished sets apart. Each set carries all its films, so the
    page can show it as a shelf with gaps."""
    items = movie_items(db)
    stored = _stored(db)
    by_series = seen_by_series(items)
    def ids_of(key):
        return {p["tmdb_id"] for p in _parts(stored[key])} if key in stored else set()

    mcu_ids, other_ids = ids_of("universe-mcu"), ids_of("universe-marvel-other")
    places = {"universe-" + u["key"]: n for n, u in enumerate(UNIVERSES)}
    open_sets, complete, empty = [], [], []
    for key in wanted_keys(items):
        row = stored.get(key)
        if row is None:
            continue
        universe = key.startswith("universe-")
        parts, upcoming = films_of(row, items, by_series)
        seen = [p for p in parts if p["tmdb_id"] in items and items[p["tmdb_id"]].status == "seen"]
        if universe and not parts:
            empty.append(row.name)
        if len(parts) < 2 or not (seen or universe):
            continue
        films = [_film(p, items.get(p["tmdb_id"])) for p in parts]
        missing = [f for f in films if f["status"] != "seen"]
        entry = {"key": key, "name": row.name, "kind": key.split("-", 1)[0], "seen": len(seen), "total": len(parts),
                 "upcoming": upcoming, "films": films, "missing": missing,
                 "tag": None if universe else _marvel_tag(parts, items, mcu_ids, other_ids)}
        (open_sets if missing else complete).append(entry)
    # Universes first, in the order of shelf_universes (the MCU on top), then the series.
    last = len(places)
    open_sets.sort(key=lambda s: (places.get(s["key"], last), -s["seen"] / s["total"], s["total"] - s["seen"],
                                  s["name"].casefold()))
    complete.sort(key=lambda s: (places.get(s["key"], last), -s["total"], s["name"].casefold()))
    return {"sets": open_sets, "complete": complete, "empty": empty, "pending": len(pending_keys(db, items)),
            "details_missing": shelf_library.details_missing(db)}


# --- one set's own shelf --------------------------------------------------------------------------


def set_row(db: Session, key: str) -> ShelfSet:
    """The stored set, fetching it from TMDB if this is the first time. Raises LookupError for a key that
    names nothing the shelf knows."""
    row = db.query(ShelfSet).filter(ShelfSet.key == key).first()
    if row is not None and not _stale(row):
        return row
    name = row.name if row else wanted_keys(movie_items(db)).get(key)
    if name is None and _universe(key):
        name = _universe(key)["name"]
    if name is None:
        raise LookupError("No such collection.")
    try:
        fetch_set(db, key, name)
    except shelf_tmdb.TmdbError:
        db.rollback()
        if row is None:
            raise
        return db.query(ShelfSet).filter(ShelfSet.key == key).first()     # the older list will do
    db.commit()
    return db.query(ShelfSet).filter(ShelfSet.key == key).first()


def images_of(art: Optional[ShelfArt]) -> dict:
    empty = {"logos": [], "stills": [], "posters": []}
    if art is None or not art.images_json:
        return empty
    try:
        value = json.loads(art.images_json)
    except ValueError:
        return empty
    return dict(empty, **value) if isinstance(value, dict) else empty


def art_out(art: Optional[ShelfArt], poster_path: Optional[str]) -> dict:
    """What a spine should show for one film: the owner's choice, else the defaults."""
    images = images_of(art)
    top = art.top_path if art else None
    logo = art.logo if art else None
    x, y, zoom = TOP_DEFAULT
    if art and art.top_x is not None:
        x, y, zoom = art.top_x, art.top_y, art.top_zoom
    if logo == "none":
        shown = None
    else:
        shown = logo or (images["logos"][0] if images["logos"] else None)
    return {"top_path": top or poster_path, "top_x": x, "top_y": y, "top_zoom": zoom, "logo_path": shown,
            "chosen_top": top, "chosen_logo": logo}


def _art_by_id(db: Session, ids: list) -> dict:
    return {a.tmdb_id: a for a in db.query(ShelfArt).filter(ShelfArt.tmdb_id.in_(ids)).all()} if ids else {}


def detail(db: Session, key: str) -> dict:
    row = set_row(db, key)
    items = movie_items(db)
    parts, upcoming = films_of(row, items)
    art = _art_by_id(db, [p["tmdb_id"] for p in parts])
    films, choices, art_pending = [], [], 0

    def offer(path):
        if path and path not in choices:
            choices.append(path)

    offer(row.backdrop_path)
    for part in parts:
        item = items.get(part["tmdb_id"])
        row_art = art.get(part["tmdb_id"])
        seen = bool(item and item.status == "seen")
        if seen and (row_art is None or row_art.images_at is None):
            art_pending += 1
        offer(part.get("backdrop_path") or (item.backdrop_path if item else None))
        films.append(dict(_film(part, item), seen=seen, item=shelf_library.item_out(item) if item else None,
                          art=art_out(row_art, part.get("poster_path"))))
    for part in parts:
        for path in images_of(art.get(part["tmdb_id"]))["stills"][:4]:
            offer(path)
    return {
        "key": row.key, "name": row.name, "kind": row.key.split("-", 1)[0],
        "seen": sum(1 for f in films if f["seen"]), "total": len(films), "upcoming": upcoming,
        "art_pending": art_pending,
        "mural": {"path": row.mural_path or (choices[0] if choices else None),
                  "y": row.mural_y if row.mural_y is not None else 50.0,
                  "chosen": row.mural_path, "choices": choices[:60]},
        # One shelf per kind of media, films first; shows and the rest are later steps.
        "shelves": [{"media_type": "movie", "label": "Films", "films": films}],
    }


def fetch_images(db: Session, tmdb_id: int) -> ShelfArt:
    """Store the pictures TMDB has for one film (not committed). Raises shelf_tmdb.TmdbError."""
    try:
        images = shelf_tmdb.film_images(tmdb_id)
    except shelf_tmdb.TmdbNotFound:
        images = {"logos": [], "stills": [], "posters": []}
    art = art_row(db, tmdb_id)
    art.images_json, art.images_at = json.dumps(images), shelf_library.utcnow()
    return art


def art_row(db: Session, tmdb_id: int) -> ShelfArt:
    art = db.query(ShelfArt).filter(ShelfArt.tmdb_id == tmdb_id).first()
    if art is None:
        art = ShelfArt(tmdb_id=tmdb_id)
        try:
            with db.begin_nested():
                db.add(art)
                db.flush()
        except IntegrityError:
            art = db.query(ShelfArt).filter(ShelfArt.tmdb_id == tmdb_id).first()
    return art


def fetch_set_images(db: Session, key: str, limit: int) -> dict:
    """Fetch pictures for up to `limit` seen films of a set that have none yet (unseen films are gaps)."""
    if not shelf_tmdb.key_set():
        raise shelf_tmdb.TmdbKeyMissing()
    items = movie_items(db)
    parts, _ = films_of(set_row(db, key), items)
    seen = [p["tmdb_id"] for p in parts if p["tmdb_id"] in items and items[p["tmdb_id"]].status == "seen"]
    art = _art_by_id(db, seen)
    wanted = [i for i in seen if i not in art or art[i].images_at is None]
    fetched, problem = 0, None
    for tmdb_id in wanted[:limit]:
        try:
            fetch_images(db, tmdb_id)
        except shelf_tmdb.TmdbError as error:
            db.rollback()
            problem = error
            break
        db.commit()
        fetched += 1
    return {"fetched": fetched, "pending": len(wanted) - fetched, "error": str(problem) if problem else None,
            "retry_after": problem.retry_after if problem else None}


def add_missing(db: Session, key: str, action: str, only: Optional[list] = None) -> dict:
    """Put a set's missing films on the to-watch list, or mark them seen. Each one can be undone."""
    items = movie_items(db)
    parts, _ = films_of(set_row(db, key), items)
    action_ids = []
    for part in parts:
        tmdb_id = part["tmdb_id"]
        item = items.get(tmdb_id)
        if (only is not None and tmdb_id not in only) or (item and item.status in ("seen", action)):
            continue
        if item is None:
            item = shelf_library.create_item(db, part)
        entry = shelf_library.apply_action(db, item, action)
        if entry:
            action_ids.append(entry.id)
    db.commit()
    return {"changed": len(action_ids), "action_ids": action_ids}
