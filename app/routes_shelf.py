"""The owner-only movie shelf, everything under /shelf (planning/shelf-plan.md; the page is shelf/index.html).

EVERY route needs the owner account: the router itself carries the require_owner dependency, so a route
added here cannot forget it. The repo is public and the page's gate only hides the page.
TMDB is only called from here (through shelf_tmdb) and only for the owner.
"""

import json
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import shelf_custom
import shelf_import
import shelf_library
import shelf_tmdb
from auth import require_owner
from database import get_db
from shelf_http import MAX_ID, check_region, fail, no_store
from shelf_models import ShelfArt, ShelfFilter, ShelfImportRow, ShelfItem, ShelfSet

router = APIRouter(prefix="/shelf", dependencies=[Depends(require_owner)])

FEED_WANTED = 10          # unseen movies to gather per feed request
FEED_MAX_PAGES = 5        # TMDB pages looked through per request
TMDB_LAST_PAGE = 500
MAX_SAVED_FILTERS = 40
MAX_UPLOAD_BYTES = 5_000_000


def _check_stars(stars: Optional[float]) -> Optional[float]:
    if stars is not None and stars * 2 != int(stars * 2):
        raise HTTPException(status_code=422, detail="Stars go in halves")
    return stars


def _try_enrich(db: Session, item: ShelfItem) -> None:
    """Keep the full details of a film that was just saved. Best effort: the save already happened, and
    /shelf/enrich picks up anything missed."""
    try:
        shelf_library.enrich(item)
        db.commit()
    except shelf_tmdb.TmdbError:
        db.rollback()


def _enrich_later(bind, item_id: int) -> None:
    """_try_enrich in a session of its own, for running after the response has gone."""
    with Session(bind=bind) as db:
        item = db.get(ShelfItem, item_id)
        if item is not None and item.status is not None:
            _try_enrich(db, item)


def _item_or_404(db: Session, item_id: int) -> ShelfItem:
    item = db.get(ShelfItem, item_id) if 0 < item_id <= MAX_ID else None
    if item is None:
        raise HTTPException(status_code=404, detail="Not on the shelf")
    return item


# --- status, lists, export -------------------------------------------------------------------


@router.get("/status")
def shelf_status(response: Response, db: Session = Depends(get_db)):
    no_store(response)
    return {"tmdb_key_set": shelf_tmdb.key_set(), "counts": shelf_library.counts(db),
            "import": shelf_import.progress(db), "details_missing": shelf_library.details_missing(db),
            "regions": list(shelf_tmdb.REGIONS)}


@router.get("/items")
def shelf_items(response: Response, list_name: str = Query("seen", alias="list"), db: Session = Depends(get_db)):
    no_store(response)
    if list_name not in shelf_library.LISTS:
        raise HTTPException(status_code=422, detail="Unknown list")
    rows = db.query(ShelfItem).filter(ShelfItem.status == list_name).order_by(ShelfItem.title, ShelfItem.id).all()
    return {"list": list_name, "items": [shelf_library.item_out(r) for r in rows]}


@router.get("/export")
def shelf_export(response: Response, db: Session = Depends(get_db)):
    no_store(response)
    response.headers["Content-Disposition"] = 'attachment; filename="movie-shelf.json"'
    items = db.query(ShelfItem).order_by(ShelfItem.id).all()
    filters = db.query(ShelfFilter).order_by(ShelfFilter.id).all()
    rows = db.query(ShelfImportRow).order_by(ShelfImportRow.id).all()
    return {
        "format": 1,
        "exported_at": shelf_library.utcnow().isoformat(),
        "items": [shelf_library.item_export(i) for i in items],
        "saved_filters": [{"name": f.name, "media_type": f.media_type, "filters": json.loads(f.filters_json)}
                          for f in filters],
        "import_rows": [{"source": r.source, "name": r.name, "year": r.year, "in_seen": r.in_seen,
                         "in_watchlist": r.in_watchlist, "stars": r.stars, "seen_date": r.seen_date,
                         "watchlist_date": r.watchlist_date, "state": r.state, "item_id": r.item_id}
                        for r in rows],
        "spine_art": [{"tmdb_id": a.tmdb_id, "top_path": a.top_path, "top_x": a.top_x, "top_y": a.top_y,
                       "top_zoom": a.top_zoom, "logo": a.logo}
                      for a in db.query(ShelfArt).order_by(ShelfArt.tmdb_id).all()
                      if a.top_path or a.logo or a.top_x is not None],
        "set_murals": [{"key": r.key, "name": r.name, "mural_path": r.mural_path, "mural_y": r.mural_y}
                       for r in db.query(ShelfSet).order_by(ShelfSet.key).all()
                       if r.mural_path or r.mural_y is not None],
        **shelf_custom.export(db),
    }


# --- swipes, buttons, undo -------------------------------------------------------------------


class ActionIn(BaseModel):
    action: str = Field(max_length=10)
    tmdb_id: Optional[StrictInt] = Field(None, gt=0, le=MAX_ID)
    item_id: Optional[StrictInt] = Field(None, gt=0, le=MAX_ID)
    stars: Optional[float] = Field(None, ge=0.5, le=5)


@router.post("/actions")
def shelf_action(payload: ActionIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    if payload.action not in shelf_library.ACTIONS:
        raise HTTPException(status_code=422, detail="Unknown action")
    _check_stars(payload.stars)
    if payload.item_id is not None:
        item = _item_or_404(db, payload.item_id)
    elif payload.tmdb_id is not None:
        item = shelf_library.find_item(db, payload.tmdb_id)
        if item is None:
            if payload.action in ("unhide", "remove"):
                raise HTTPException(status_code=404, detail="Not on the shelf")
            try:
                card = shelf_tmdb.summary(payload.tmdb_id)
            except shelf_tmdb.TmdbError as error:
                fail(error)
            item = shelf_library.create_item(db, card)
    else:
        raise HTTPException(status_code=422, detail="Which movie? Send tmdb_id or item_id")
    try:
        entry = shelf_library.apply_action(db, item, payload.action, payload.stars)
    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(error))
    db.commit()
    # The details come from a second TMDB call, made after the answer is sent so swiping never waits for it.
    if item.status is not None and item.details_at is None:
        background.add_task(_enrich_later, db.get_bind(), item.id)
    return {"item": shelf_library.item_out(item), "action_id": entry.id if entry else None,
            "hidden_days": shelf_library.hide_days(item.hide_count) if payload.action == "hide" else None}


class UndoIn(BaseModel):
    action_id: StrictInt = Field(gt=0, le=MAX_ID)


@router.post("/undo")
def shelf_undo(payload: UndoIn, db: Session = Depends(get_db)):
    try:
        item = shelf_library.undo(db, payload.action_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    db.commit()
    return {"item": shelf_library.item_out(item)}


class StarsIn(BaseModel):
    stars: Optional[float] = Field(None, ge=0.5, le=5)


@router.patch("/items/{item_id}")
def shelf_set_stars(item_id: int, payload: StarsIn, db: Session = Depends(get_db)):
    item = _item_or_404(db, item_id)
    item.stars = _check_stars(payload.stars)
    db.commit()
    return {"item": shelf_library.item_out(item)}


class ColoursIn(BaseModel):
    colours: dict = Field(max_length=300)


@router.post("/colours")
def shelf_colours(payload: ColoursIn, db: Session = Depends(get_db)):
    """Spine colours the page worked out from the posters, kept so each is worked out once."""
    wanted = {}
    for item_id, colour in payload.colours.items():
        if str(item_id).isdigit() and 0 < int(item_id) <= MAX_ID and isinstance(colour, str) and len(colour) == 7 \
                and colour[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in colour[1:]):
            wanted[int(item_id)] = colour.lower()
    saved = 0
    if wanted:
        for item in db.query(ShelfItem).filter(ShelfItem.id.in_(list(wanted))).all():
            item.spine_colour = wanted[item.id]
            saved += 1
        db.commit()
    return {"saved": saved}


class EnrichIn(BaseModel):
    limit: StrictInt = Field(8, ge=1, le=25)


@router.post("/enrich")
def shelf_enrich(payload: EnrichIn, db: Session = Depends(get_db)):
    try:
        return shelf_library.backfill(db, payload.limit)
    except shelf_tmdb.TmdbError as error:
        fail(error)


# --- the feed, search and one movie ----------------------------------------------------------


def _ids(text: str) -> list:
    parts = [p for p in text.split(",") if p]
    if len(parts) > 10 or not all(p.isdigit() and len(p) < 10 for p in parts):
        raise HTTPException(status_code=422, detail="Bad genre list")
    return [int(p) for p in parts]


@router.get("/feed")
def shelf_feed(
    response: Response,
    region: str = Query("US", max_length=2),
    page: int = Query(1, ge=1, le=TMDB_LAST_PAGE),
    genres: str = Query("", max_length=100),
    year_from: Optional[int] = Query(None, ge=1870, le=2200),
    year_to: Optional[int] = Query(None, ge=1870, le=2200),
    person: Optional[int] = Query(None, gt=0, le=MAX_ID),
    company: Optional[int] = Query(None, gt=0, le=MAX_ID),
    provider: str = Query("", max_length=80),
    sort: str = Query("popular", max_length=20),
    db: Session = Depends(get_db),
):
    no_store(response)
    region = check_region(region)
    if sort not in shelf_library.SORTS:
        raise HTTPException(status_code=422, detail="Unknown sort")
    filters = {"genres": _ids(genres), "year_from": year_from, "year_to": year_to, "sort": sort,
               "person": {"id": person} if person else None, "company": {"id": company} if company else None}
    excluded = shelf_library.feed_excluded(db)
    today = shelf_library.utcnow().date().isoformat()
    movies, seen_ids, next_page, left_out, notice = [], set(), page, 0, None
    try:
        provider_id = None
        if provider:
            provider_id = next((p["id"] for p in shelf_tmdb.providers(region)
                                if p["name"].casefold() == provider.casefold()), None)
            if provider_id is None:
                return {"movies": [], "next_page": None, "left_out": 0,
                        "notice": f"{provider} is not listed as a streaming service in {region}."}
        params = shelf_library.discover_params(filters, provider_id, region, today)
        for _ in range(FEED_MAX_PAGES):
            data = shelf_tmdb.get("/discover/movie", dict(params, page=next_page))
            for card in shelf_tmdb.cards_of(data):
                if card["tmdb_id"] in excluded:
                    left_out += 1
                elif card["tmdb_id"] not in seen_ids:
                    seen_ids.add(card["tmdb_id"])
                    movies.append(card)
            total = data.get("total_pages")
            total = min(total, TMDB_LAST_PAGE) if isinstance(total, int) else 1
            next_page = next_page + 1 if next_page < total else None
            if next_page is None or len(movies) >= FEED_WANTED:
                break
    except shelf_tmdb.TmdbError as error:
        if not movies:
            fail(error)
        notice = str(error)
    return {"movies": movies, "next_page": next_page, "left_out": left_out, "notice": notice}


@router.get("/search")
def shelf_search(
    response: Response,
    q: str = Query(min_length=1, max_length=200),
    year: Optional[int] = Query(None, ge=1870, le=2200),
    db: Session = Depends(get_db),
):
    no_store(response)
    try:
        found = shelf_tmdb.search_movies(q.strip(), year=year)
    except shelf_tmdb.TmdbError as error:
        fail(error)
    ids = [str(c["tmdb_id"]) for c in found]
    mine = {r.source_id: shelf_library.item_out(r) for r in db.query(ShelfItem).filter(
        ShelfItem.media_type == "movie", ShelfItem.source == "tmdb", ShelfItem.source_id.in_(ids))} if ids else {}
    return {"movies": [dict(c, item=mine.get(str(c["tmdb_id"]))) for c in found]}


@router.get("/movie/{tmdb_id}")
def shelf_movie(tmdb_id: int, response: Response, db: Session = Depends(get_db)):
    """One movie's details with where to watch it in both regions (data from JustWatch through TMDB)."""
    no_store(response)
    if not 0 < tmdb_id <= MAX_ID:
        raise HTTPException(status_code=422, detail="Bad movie id")
    try:
        details = shelf_tmdb.movie_details(tmdb_id)
    except shelf_tmdb.TmdbError as error:
        fail(error)
    item = shelf_library.find_item(db, tmdb_id)
    if item is not None:
        shelf_library.apply_details(item, details)   # keeps the stored facts fresh
        db.commit()
    return {"movie": details, "item": shelf_library.item_out(item) if item else None}


@router.get("/lookup/{kind}")
def shelf_lookup(kind: str, response: Response, q: str = Query("", max_length=100),
                 region: str = Query("US", max_length=2)):
    """Choices for custom filters: genres, streaming services (per region), people, studios."""
    no_store(response)
    try:
        if kind == "genres":
            return {"results": shelf_tmdb.genre_list()}
        if kind == "providers":
            return {"results": shelf_tmdb.providers(check_region(region))}
        if kind in ("people", "companies"):
            return {"results": shelf_tmdb.search_named(kind, q.strip()) if q.strip() else []}
    except shelf_tmdb.TmdbError as error:
        fail(error)
    raise HTTPException(status_code=404, detail="Unknown lookup")


# --- presets and saved filters ---------------------------------------------------------------


class NamedRef(BaseModel):
    id: StrictInt = Field(gt=0, le=MAX_ID)
    name: str = Field(max_length=120)


class FilterSpec(BaseModel):
    genres: List[StrictInt] = Field(default_factory=list, max_length=10)
    year_from: Optional[StrictInt] = Field(None, ge=1870, le=2200)
    year_to: Optional[StrictInt] = Field(None, ge=1870, le=2200)
    person: Optional[NamedRef] = None
    company: Optional[NamedRef] = None
    provider: Optional[str] = Field(None, max_length=80)
    sort: Optional[str] = Field(None, max_length=20)


class FilterIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    filters: FilterSpec


def _filter_out(row: ShelfFilter) -> dict:
    return {"id": row.id, "name": row.name, "filters": json.loads(row.filters_json)}


@router.get("/filters")
def shelf_filters(response: Response, db: Session = Depends(get_db)):
    no_store(response)
    saved = db.query(ShelfFilter).order_by(ShelfFilter.id).all()
    return {"presets": shelf_library.PRESETS, "saved": [_filter_out(r) for r in saved]}


@router.post("/filters")
def shelf_save_filter(payload: FilterIn, db: Session = Depends(get_db)):
    """Saving under a name that exists replaces it."""
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Give the filter a name")
    spec = payload.filters.model_dump(exclude_none=True)
    if not spec.get("genres"):
        spec.pop("genres", None)
    row = db.query(ShelfFilter).filter(ShelfFilter.media_type == "movie", ShelfFilter.name == name).first()
    if row is None:
        if db.query(ShelfFilter).count() >= MAX_SAVED_FILTERS:
            raise HTTPException(status_code=409, detail="That is a lot of saved filters. Delete one first.")
        row = ShelfFilter(media_type="movie", name=name)
        db.add(row)
    row.filters_json = json.dumps(spec)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="That name was just saved. Try again.")
    return _filter_out(row)


@router.delete("/filters/{filter_id}")
def shelf_delete_filter(filter_id: int, db: Session = Depends(get_db)):
    row = db.get(ShelfFilter, filter_id) if 0 < filter_id <= MAX_ID else None
    if row is None:
        raise HTTPException(status_code=404, detail="No such filter")
    db.delete(row)
    db.commit()
    return {"deleted": True}


# --- Letterboxd import -----------------------------------------------------------------------


async def _raw_body(request: Request) -> bytes:
    """The request body as it came, whatever its Content-Type says."""
    return await request.body()


@router.post("/import/letterboxd")
def shelf_import_upload(
    data: bytes = Depends(_raw_body),
    filename: str = Query("export.zip", max_length=200),
    db: Session = Depends(get_db),
):
    """The file itself is the request body. Works without a TMDB key: matching is a separate step."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="That file is too big")
    try:
        return shelf_import.store(db, shelf_import.read_upload(data, filename))
    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(error))


class StepIn(BaseModel):
    limit: StrictInt = Field(10, ge=1, le=25)


@router.post("/import/step")
def shelf_import_step(payload: StepIn, db: Session = Depends(get_db)):
    try:
        return shelf_import.step(db, payload.limit)
    except shelf_tmdb.TmdbError as error:
        fail(error)


@router.get("/import")
def shelf_import_state(response: Response, db: Session = Depends(get_db)):
    no_store(response)
    rows = db.query(ShelfImportRow).filter(ShelfImportRow.state == "unmatched").order_by(
        ShelfImportRow.name, ShelfImportRow.id).all()
    return {**shelf_import.progress(db), "rows": [
        {"id": r.id, "name": r.name, "year": r.year, "note": r.note, "stars": r.stars,
         "list": "seen" if r.in_seen else "to watch"} for r in rows]}


class MatchIn(BaseModel):
    tmdb_id: StrictInt = Field(gt=0, le=MAX_ID)


def _import_row_or_404(db: Session, row_id: int) -> ShelfImportRow:
    row = db.get(ShelfImportRow, row_id) if 0 < row_id <= MAX_ID else None
    if row is None:
        raise HTTPException(status_code=404, detail="No such import row")
    return row


@router.post("/import/rows/{row_id}/match")
def shelf_import_match(row_id: int, payload: MatchIn, db: Session = Depends(get_db)):
    row = _import_row_or_404(db, row_id)
    try:
        card = shelf_tmdb.summary(payload.tmdb_id)
    except shelf_tmdb.TmdbError as error:
        fail(error)
    item = shelf_import.finish_row(db, row, card)
    db.commit()
    _try_enrich(db, item)
    return {"item": shelf_library.item_out(item), **shelf_import.progress(db)}


@router.post("/import/rows/{row_id}/skip")
def shelf_import_skip(row_id: int, db: Session = Depends(get_db)):
    row = _import_row_or_404(db, row_id)
    row.state = "skipped"
    db.commit()
    return shelf_import.progress(db)
