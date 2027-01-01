"""Collections and spine art of the movie shelf, under /shelf (planning/shelf-plan.md). Like routes_shelf,
every route needs the owner account (the router carries the dependency)."""

import re
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy.orm import Session

import shelf_library
import shelf_sets
import shelf_tmdb
from auth import require_owner
from database import get_db
from shelf_http import MAX_ID, fail, no_store

router = APIRouter(prefix="/shelf", dependencies=[Depends(require_owner)])

KEY_PATTERN = r"^(collection-[0-9]{1,10}|universe-[a-z0-9-]{1,30})$"
PATH_PATTERN = r"^/[A-Za-z0-9._-]{1,100}$"      # a TMDB image path, nothing else


def _checked_key(set_key: str) -> str:
    if not re.match(KEY_PATTERN, set_key):
        raise HTTPException(status_code=404, detail="No such collection.")
    return set_key


def _run(work):
    """Do a set's work, turning "no such set" and TMDB trouble into answers."""
    try:
        return work()
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except shelf_tmdb.TmdbError as error:
        fail(error)


@router.get("/sets")
def shelf_sets_list(response: Response, db: Session = Depends(get_db)):
    """From what is stored; `pending` says how many sets POST /sets/refresh still has to fetch."""
    no_store(response)
    return shelf_sets.overview(db)


class RefreshIn(BaseModel):
    limit: StrictInt = Field(5, ge=1, le=10)


@router.post("/sets/refresh")
def shelf_sets_refresh(payload: RefreshIn, db: Session = Depends(get_db)):
    return _run(lambda: shelf_sets.refresh(db, payload.limit))


@router.get("/sets/{set_key}")
def shelf_set(set_key: str, response: Response, db: Session = Depends(get_db)):
    no_store(response)
    _checked_key(set_key)
    return _run(lambda: shelf_sets.detail(db, set_key))


class AddIn(BaseModel):
    action: str = Field(max_length=4)
    tmdb_ids: Optional[List[StrictInt]] = Field(None, max_length=150)


@router.post("/sets/{set_key}/add")
def shelf_set_add(set_key: str, payload: AddIn, db: Session = Depends(get_db)):
    """All the missing films of a set (or the ones named) to the to-watch list, or marked seen."""
    _checked_key(set_key)
    if payload.action not in ("want", "seen"):
        raise HTTPException(status_code=422, detail="Unknown action")
    return _run(lambda: shelf_sets.add_missing(db, set_key, payload.action, payload.tmdb_ids))


class UndoManyIn(BaseModel):
    action_ids: List[StrictInt] = Field(max_length=150)


@router.post("/undo-many")
def shelf_undo_many(payload: UndoManyIn, db: Session = Depends(get_db)):
    """Undo a bulk add. A film that has changed since is left as it is."""
    undone = 0
    for action_id in sorted(set(payload.action_ids), reverse=True):
        if not 0 < action_id <= MAX_ID:
            continue
        try:
            shelf_library.undo(db, action_id)
        except (LookupError, ValueError):
            continue
        undone += 1
        db.commit()
    return {"undone": undone}


class ImagesIn(BaseModel):
    limit: StrictInt = Field(5, ge=1, le=10)


@router.post("/sets/{set_key}/images")
def shelf_set_images(set_key: str, payload: ImagesIn, db: Session = Depends(get_db)):
    _checked_key(set_key)
    return _run(lambda: shelf_sets.fetch_set_images(db, set_key, payload.limit))


class MuralIn(BaseModel):
    mural_path: Optional[str] = Field(None, pattern=PATH_PATTERN)     # None = the default picture
    mural_y: Optional[float] = Field(None, ge=0, le=100)
    block: StrictInt = Field(0, ge=0, lt=shelf_sets.MAX_BLOCKS)       # which run of spines, from 0


@router.put("/sets/{set_key}/mural")
def shelf_set_mural(set_key: str, payload: MuralIn, db: Session = Depends(get_db)):
    _checked_key(set_key)

    def save():
        shelf_sets.save_mural(db, set_key, payload.block, payload.mural_path, payload.mural_y)
        db.commit()
        return {"block": payload.block, "mural_path": payload.mural_path, "mural_y": payload.mural_y}

    return _run(save)


class MuralSizeIn(BaseModel):
    block_size: StrictInt


@router.put("/sets/{set_key}/mural-size")
def shelf_set_mural_size(set_key: str, payload: MuralSizeIn, db: Session = Depends(get_db)):
    """How many spines share one picture."""
    _checked_key(set_key)
    if payload.block_size not in shelf_sets.BLOCK_SIZES:
        raise HTTPException(status_code=422, detail="Pictures run across 5 or 10 films")

    def save():
        shelf_sets.set_block_size(db, set_key, payload.block_size)
        db.commit()
        return {"block_size": payload.block_size}

    return _run(save)


def _film(db: Session, tmdb_id: int) -> Optional[str]:
    item = shelf_library.find_item(db, tmdb_id)
    if item is not None:
        return item.poster_path
    return shelf_tmdb.summary(tmdb_id).get("poster_path")


@router.get("/art/{tmdb_id}")
def shelf_art(tmdb_id: int, response: Response, db: Session = Depends(get_db)):
    """The pictures to choose from for one film, and what is shown now."""
    no_store(response)
    if not 0 < tmdb_id <= MAX_ID:
        raise HTTPException(status_code=422, detail="Bad movie id")

    def read():
        poster = _film(db, tmdb_id)
        art = shelf_sets.art_row(db, tmdb_id)
        if art.images_at is None:
            art = shelf_sets.fetch_images(db, tmdb_id)
        db.commit()
        return {"poster_path": poster, "images": shelf_sets.images_of(art), "art": shelf_sets.art_out(art, poster)}

    return _run(read)


class ArtIn(BaseModel):
    top_path: Optional[str] = Field(None, pattern=PATH_PATTERN)     # None = the poster
    top_x: Optional[float] = Field(None, ge=0, le=100)              # all three None = the default crop
    top_y: Optional[float] = Field(None, ge=0, le=100)
    top_zoom: Optional[float] = Field(None, ge=1, le=4)
    logo: Optional[str] = Field(None, pattern=r"^(none|/[A-Za-z0-9._-]{1,100})$")   # None = TMDB's first logo


@router.put("/art/{tmdb_id}")
def shelf_art_save(tmdb_id: int, payload: ArtIn, db: Session = Depends(get_db)):
    if not 0 < tmdb_id <= MAX_ID:
        raise HTTPException(status_code=422, detail="Bad movie id")
    crop = (payload.top_x, payload.top_y, payload.top_zoom)
    if any(v is None for v in crop) and any(v is not None for v in crop):
        raise HTTPException(status_code=422, detail="Send all of top_x, top_y and top_zoom, or none of them")

    def save():
        poster = _film(db, tmdb_id)
        art = shelf_sets.art_row(db, tmdb_id)
        art.top_path, art.logo = payload.top_path, payload.logo
        art.top_x, art.top_y, art.top_zoom = crop
        db.commit()
        return {"art": shelf_sets.art_out(art, poster)}

    return _run(save)
