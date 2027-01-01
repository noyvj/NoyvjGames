"""The movie shelf's hand-arranged shelves and their decorations (planning/shelf-plan.md): making and
ordering shelves, putting titles and decorations on them, and what has been unlocked. No routes. Nothing
here calls TMDB; the router does that for a film the shelf does not know yet."""

from typing import Optional

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import shelf_library
import shelf_sets
from shelf_decor import BY_KEY, DECORATIONS
from shelf_models import ShelfCustom, ShelfCustomEntry, ShelfItem, ShelfSet, ShelfUnlock
from shelf_universes import UNIVERSES

MAX_SHELVES = 60
MAX_ENTRIES = 600          # titles and decorations on one shelf
HORROR, SCIFI = 27, 878


class Full(ValueError):
    """A shelf, or the set of shelves, has as much on it as it takes."""


def shelves(db: Session) -> list:
    return db.query(ShelfCustom).order_by(ShelfCustom.place, ShelfCustom.id).all()


def get(db: Session, shelf_id: int) -> ShelfCustom:
    row = db.get(ShelfCustom, shelf_id)
    if row is None:
        raise LookupError("No such shelf.")
    return row


def _entries(db: Session, shelf_id: int) -> list:
    return db.query(ShelfCustomEntry).filter(ShelfCustomEntry.shelf_id == shelf_id).order_by(
        ShelfCustomEntry.place, ShelfCustomEntry.id).all()


def create(db: Session, name: str) -> ShelfCustom:
    if db.query(ShelfCustom).count() >= MAX_SHELVES:
        raise Full("That is a lot of shelves. Delete one first.")
    last = db.query(func.max(ShelfCustom.place)).scalar()
    row = ShelfCustom(name=name, place=0 if last is None else last + 1)
    db.add(row)
    db.flush()
    return row


def delete(db: Session, shelf_id: int) -> None:
    row = get(db, shelf_id)
    db.query(ShelfCustomEntry).filter(ShelfCustomEntry.shelf_id == row.id).delete(synchronize_session=False)
    db.delete(row)


def _arranged(rows: list, wanted: list) -> list:
    """`rows` in the order of the ids in `wanted`; anything not named keeps its order after them, and ids
    that are not there are ignored, so a list that is slightly out of date still does no harm."""
    by_id = {r.id: r for r in rows}
    first = [by_id.pop(i) for i in dict.fromkeys(wanted) if i in by_id]
    return first + [r for r in rows if r.id in by_id]


def reorder_shelves(db: Session, ids: list) -> None:
    for place, row in enumerate(_arranged(shelves(db), ids)):
        row.place = place


def reorder_entries(db: Session, shelf_id: int, ids: list) -> None:
    get(db, shelf_id)
    for place, row in enumerate(_arranged(_entries(db, shelf_id), ids)):
        row.place = place


def _append(db: Session, shelf_id: int, item_id: Optional[int] = None,
            decoration: Optional[str] = None) -> ShelfCustomEntry:
    count, last = db.query(func.count(ShelfCustomEntry.id), func.max(ShelfCustomEntry.place)).filter(
        ShelfCustomEntry.shelf_id == shelf_id).one()
    if count >= MAX_ENTRIES:
        raise Full("That shelf is full.")
    return ShelfCustomEntry(shelf_id=shelf_id, item_id=item_id, decoration=decoration,
                            place=0 if last is None else last + 1)


def add_item(db: Session, shelf_id: int, item: ShelfItem) -> ShelfCustomEntry:
    """Stand a title at the end of a shelf. One already there stays where it is."""
    get(db, shelf_id)

    def there():
        return db.query(ShelfCustomEntry).filter(ShelfCustomEntry.shelf_id == shelf_id,
                                                 ShelfCustomEntry.item_id == item.id).first()

    entry = there()
    if entry is None:
        entry = _append(db, shelf_id, item_id=item.id)
        try:
            with db.begin_nested():
                db.add(entry)
                db.flush()
        except IntegrityError:
            entry = there()
    return entry


def add_decoration(db: Session, shelf_id: int, key: str) -> ShelfCustomEntry:
    """Raises KeyError for no such decoration and PermissionError for one not yet unlocked."""
    get(db, shelf_id)
    decoration = BY_KEY[key]
    if decoration["count"] is not None and key not in refresh_unlocks(db)[0]:
        raise PermissionError("Not unlocked yet. " + decoration["how"] + ".")
    entry = _append(db, shelf_id, decoration=key)
    db.add(entry)
    db.flush()
    return entry


def remove_entry(db: Session, shelf_id: int, entry_id: int) -> None:
    entry = db.get(ShelfCustomEntry, entry_id)
    if entry is None or entry.shelf_id != shelf_id:
        raise LookupError("That is not on the shelf.")
    db.delete(entry)


# --- adding a whole set or genre at once ------------------------------------------------------------
# Nothing here asks TMDB: a set's films are the list Collections stored, a genre's are films already kept.


def _listed(db: Session, include_want: bool) -> list:
    statuses = ("seen", "want") if include_want else ("seen",)
    return db.query(ShelfItem).filter(ShelfItem.media_type == "movie", ShelfItem.status.in_(statuses)).all()


def _genres_of(item: ShelfItem) -> dict:
    return {g["id"]: g.get("name") for g in shelf_library.json_list(item.genres_json)
            if isinstance(g, dict) and isinstance(g.get("id"), int)}


def _release_order(item: ShelfItem) -> tuple:
    date = item.release_date or ("%d-01-01" % item.year if item.year else "9999")
    return date, item.title.casefold(), item.id


def bulk_options(db: Session) -> dict:
    """What can be added at once: every set Collections knows, and every genre of the films listed."""
    overview = shelf_sets.overview(db)
    sets = [{k: s[k] for k in ("key", "name", "kind", "seen", "total")}
            for s in overview["sets"] + overview["complete"]]
    places = {"universe-" + u["key"]: n for n, u in enumerate(UNIVERSES)}
    sets.sort(key=lambda s: (places.get(s["key"], len(places)), s["name"].casefold()))
    genres, unsorted = {}, {"seen": 0, "want": 0}
    for item in _listed(db, True):
        mine = _genres_of(item)
        if not mine:
            unsorted[item.status] += 1
        for number, name in mine.items():
            entry = genres.setdefault(number, {"id": number, "name": name or "Genre", "seen": 0, "want": 0})
            entry[item.status] += 1
    return {"sets": sets, "genres": sorted(genres.values(), key=lambda g: g["name"].casefold()),
            "no_genre": unsorted, "pending": overview["pending"]}


def _set_films(db: Session, key: str, seen_only: bool) -> tuple:
    """([(item or None, stored film)] in release order, how many are not out yet)."""
    row = db.query(ShelfSet).filter(ShelfSet.key == key).first()
    if row is None:
        raise LookupError("That set has not been looked up yet. Open Collections first.")
    items = shelf_sets.movie_items(db)
    parts, upcoming = shelf_sets.films_of(row, items)
    films = [(items.get(p["tmdb_id"]), p) for p in parts]
    if seen_only:
        films = [(i, p) for i, p in films if i is not None and i.status == "seen"]
    return films, upcoming


def bulk_add(db: Session, *, shelf_id: Optional[int], name: Optional[str], set_key: Optional[str],
             genre: Optional[int], seen_only: bool, include_want: bool, dry_run: bool) -> dict:
    """Stand every film of one set, or of one genre, at the end of a shelf in release order. Films already
    on it are skipped, and what does not fit is counted in `left_out`. With `dry_run` only the counts are
    worked out. Without a shelf_id a new shelf called `name` is made, but only if there is something to
    put on it. Raises LookupError and Full."""
    shelf = get(db, shelf_id) if shelf_id is not None else None
    upcoming = no_genre = 0
    if set_key is not None:
        films, upcoming = _set_films(db, set_key, seen_only)
    else:
        listed = _listed(db, include_want)
        no_genre = sum(not _genres_of(i) for i in listed)
        films = [(i, None) for i in sorted((i for i in listed if genre in _genres_of(i)), key=_release_order)]
    entries = _entries(db, shelf.id) if shelf else []
    on = {e.item_id for e in entries if e.item_id}
    fresh = [(i, p) for i, p in films if i is None or i.id not in on]
    taking = fresh[:max(0, MAX_ENTRIES - len(entries))]
    out = {"matching": len(films), "already": len(films) - len(fresh), "adding": len(taking),
           "left_out": len(fresh) - len(taking), "limit": MAX_ENTRIES, "upcoming": upcoming, "no_genre": no_genre,
           "unseen": sum(1 for i, _ in taking if i is None or i.status != "seen")}
    if dry_run:
        return out
    created = shelf is None and bool(taking)
    if created:
        shelf = create(db, name)
    made = []
    if taking:
        try:
            with db.begin_nested():
                ready = []
                for item, part in taking:
                    if item is None:      # on no list: kept so it can stand here, as from search
                        item = ShelfItem(media_type="movie", source="tmdb", source_id=str(part["tmdb_id"]),
                                         hide_count=0)
                        shelf_library.apply_card(item, part)
                        db.add(item)
                    ready.append(item)
                db.flush()
                start = max((e.place for e in entries), default=-1) + 1
                made = [ShelfCustomEntry(shelf_id=shelf.id, item_id=item.id, place=start + n)
                        for n, item in enumerate(ready)]
                db.add_all(made)
                db.flush()
        except IntegrityError:
            raise Full("Something else changed while adding. Try again.")
    out.update(shelf={"id": shelf.id, "name": shelf.name} if shelf else None, created=created,
               entry_ids=[e.id for e in made])
    return out


def bulk_undo(db: Session, shelf_id: int, entry_ids: list, delete_shelf: bool) -> dict:
    """Take the films one bulk add put on a shelf off it again; the rest of the shelf stays as it is.
    `delete_shelf` also removes the shelf (one the bulk add made) if that leaves nothing on it."""
    shelf = get(db, shelf_id)
    removed = db.query(ShelfCustomEntry).filter(
        ShelfCustomEntry.shelf_id == shelf.id, ShelfCustomEntry.item_id.isnot(None),
        ShelfCustomEntry.id.in_(entry_ids)).delete(synchronize_session=False)
    gone = delete_shelf and not db.query(ShelfCustomEntry.id).filter(ShelfCustomEntry.shelf_id == shelf.id).first()
    if gone:
        db.delete(shelf)
    return {"removed": removed, "deleted_shelf": bool(gone)}


# --- decorations ----------------------------------------------------------------------------------


def counts(db: Session) -> dict:
    """The numbers the milestones are measured in, from the films seen."""
    rows = db.query(ShelfItem.stars, ShelfItem.year, ShelfItem.genres_json, ShelfItem.directors_json).filter(
        ShelfItem.media_type == "movie", ShelfItem.status == "seen").all()
    out = {"seen": len(rows), "rated": 0, "five": 0, "horror": 0, "scifi": 0}
    decades, directors = set(), set()
    for stars, year, genres_json, directors_json in rows:
        if stars is not None:
            out["rated"] += 1
            out["five"] += stars >= 5
        if year:
            decades.add(year // 10)
        genres = {g.get("id") for g in shelf_library.json_list(genres_json) if isinstance(g, dict)}
        out["horror"] += HORROR in genres
        out["scifi"] += SCIFI in genres
        directors.update(d.get("id") for d in shelf_library.json_list(directors_json) if isinstance(d, dict))
    out.update(decades=len(decades), directors=len(directors))
    # Finished collections, from the series lists already stored (never asks TMDB).
    out["sets"] = len(shelf_sets.overview(db)["complete"])
    return out


def unlocked_keys(db: Session) -> set:
    return {r.decoration for r in db.query(ShelfUnlock.decoration).all()}


def refresh_unlocks(db: Session) -> tuple:
    """Record every milestone reached. Returns (unlocked keys, the ones new just now, the counts)."""
    have = unlocked_keys(db)
    numbers = counts(db)
    new = [d["key"] for d in DECORATIONS
           if d["count"] is not None and d["key"] not in have and numbers[d["count"]] >= d["goal"]]
    for key in new:
        try:
            with db.begin_nested():
                db.add(ShelfUnlock(decoration=key))
                db.flush()
        except IntegrityError:
            pass
    return have.union(new), new, numbers


# --- what the page is sent ------------------------------------------------------------------------


def _items_for(db: Session, entries: list) -> dict:
    ids = {e.item_id for e in entries if e.item_id}
    return {i.id: i for i in db.query(ShelfItem).filter(ShelfItem.id.in_(ids)).all()} if ids else {}


def _entry_out(entry: ShelfCustomEntry, items: dict) -> Optional[dict]:
    if entry.decoration:
        return {"id": entry.id, "decoration": entry.decoration} if entry.decoration in BY_KEY else None
    item = items.get(entry.item_id)
    return {"id": entry.id, "item": shelf_library.item_out(item)} if item else None


def overview(db: Session) -> dict:
    """Every shelf with what stands on it, and every decoration with where its milestone stands.
    Commit afterwards: it records the milestones reached."""
    have, new, numbers = refresh_unlocks(db)
    rows = shelves(db)
    entries = db.query(ShelfCustomEntry).order_by(ShelfCustomEntry.place, ShelfCustomEntry.id).all()
    items = _items_for(db, entries)
    standing = {row.id: [] for row in rows}
    for entry in entries:
        out = _entry_out(entry, items)
        if out and entry.shelf_id in standing:
            standing[entry.shelf_id].append(out)
    decorations = []
    for d in DECORATIONS:
        unlocked = d["count"] is None or d["key"] in have
        decorations.append({"key": d["key"], "name": d["name"], "unlocked": unlocked, "how": d["how"],
                            "goal": d["goal"], "new": d["key"] in new,
                            "progress": d["goal"] if unlocked else min(numbers[d["count"]], d["goal"])})
    return {"shelves": [{"id": r.id, "name": r.name, "entries": standing[r.id]} for r in rows],
            "decorations": decorations}


def membership(db: Session, item: Optional[ShelfItem]) -> list:
    """Every shelf, and where on it this title stands (for "put on a shelf")."""
    sizes = dict(db.query(ShelfCustomEntry.shelf_id, func.count(ShelfCustomEntry.item_id)).group_by(
        ShelfCustomEntry.shelf_id).all())
    mine = dict(db.query(ShelfCustomEntry.shelf_id, ShelfCustomEntry.id).filter(
        ShelfCustomEntry.item_id == item.id).all()) if item is not None else {}
    return [{"id": r.id, "name": r.name, "films": sizes.get(r.id, 0), "entry_id": mine.get(r.id)}
            for r in shelves(db)]


def export(db: Session) -> dict:
    have = db.query(ShelfUnlock).order_by(ShelfUnlock.id).all()
    out = []
    entries = db.query(ShelfCustomEntry).order_by(ShelfCustomEntry.place, ShelfCustomEntry.id).all()
    items = _items_for(db, entries)
    for row in shelves(db):
        standing = []
        for entry in entries:
            if entry.shelf_id != row.id:
                continue
            item = items.get(entry.item_id)
            if entry.decoration:
                standing.append({"decoration": entry.decoration})
            elif item:
                standing.append({"item_id": item.id, "media_type": item.media_type, "source": item.source,
                                 "source_id": item.source_id, "title": item.title})
        out.append({"name": row.name, "entries": standing})
    return {"custom_shelves": out,
            "unlocked_decorations": [{"key": u.decoration, "unlocked_at": shelf_library.iso(u.unlocked_at)}
                                     for u in have]}
