"""Hand-arranged shelves and decorations of the movie shelf, under /shelf/custom (planning/shelf-plan.md).
Like routes_shelf, every route needs the owner account (the router carries the dependency)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy.orm import Session

import shelf_custom
import shelf_library
import shelf_tmdb
from auth import require_owner
from database import get_db
from shelf_http import MAX_ID, fail, no_store
from shelf_models import ShelfItem

router = APIRouter(prefix="/shelf", dependencies=[Depends(require_owner)])

NAME_MAX = 60


def _run(db: Session, work):
    """Do one change and keep it, turning the shelf rules' refusals into answers."""
    try:
        out = work()
    except (LookupError, ValueError, PermissionError) as error:
        db.rollback()
        status = 403 if isinstance(error, PermissionError) else 409 if isinstance(error, ValueError) else 404
        message = str(error.args[0]) if error.args else "That didn't work."
        raise HTTPException(status_code=status, detail=message)
    db.commit()
    return out


def _id(value: int, what: str = "shelf") -> int:
    if not 0 < value <= MAX_ID:
        raise HTTPException(status_code=404, detail=f"No such {what}.")
    return value


class NameIn(BaseModel):
    name: str = Field(min_length=1, max_length=NAME_MAX)

    def clean(self) -> str:
        name = " ".join(self.name.split())
        if not name:
            raise HTTPException(status_code=422, detail="Give the shelf a name")
        return name


class OrderIn(BaseModel):
    ids: List[StrictInt] = Field(max_length=shelf_custom.MAX_ENTRIES)


class TitleIn(BaseModel):
    item_id: Optional[StrictInt] = Field(None, gt=0, le=MAX_ID)
    tmdb_id: Optional[StrictInt] = Field(None, gt=0, le=MAX_ID)


class DecorationIn(BaseModel):
    decoration: str = Field(max_length=30)


@router.get("/custom")
def shelf_custom_list(response: Response, db: Session = Depends(get_db)):
    """Every hand-arranged shelf and every decoration. Milestones reached are recorded here."""
    no_store(response)
    return _run(db, lambda: shelf_custom.overview(db))


@router.post("/custom")
def shelf_custom_create(payload: NameIn, db: Session = Depends(get_db)):
    name = payload.clean()
    row = _run(db, lambda: shelf_custom.create(db, name))
    return {"id": row.id, "name": row.name}


@router.put("/custom/order")
def shelf_custom_order_shelves(payload: OrderIn, db: Session = Depends(get_db)):
    _run(db, lambda: shelf_custom.reorder_shelves(db, payload.ids))
    return {"ids": [r.id for r in shelf_custom.shelves(db)]}


@router.get("/custom/for")
def shelf_custom_for(
    response: Response,
    item_id: Optional[int] = Query(None, gt=0, le=MAX_ID),
    tmdb_id: Optional[int] = Query(None, gt=0, le=MAX_ID),
    db: Session = Depends(get_db),
):
    """The shelves, and which of them one film already stands on."""
    no_store(response)
    item = db.get(ShelfItem, item_id) if item_id else shelf_library.find_item(db, tmdb_id) if tmdb_id else None
    return {"shelves": shelf_custom.membership(db, item)}


@router.patch("/custom/{shelf_id}")
def shelf_custom_rename(shelf_id: int, payload: NameIn, db: Session = Depends(get_db)):
    name = payload.clean()
    _id(shelf_id)

    def rename():
        row = shelf_custom.get(db, shelf_id)
        row.name = name
        return {"id": row.id, "name": name}

    return _run(db, rename)


@router.delete("/custom/{shelf_id}")
def shelf_custom_delete(shelf_id: int, db: Session = Depends(get_db)):
    _id(shelf_id)
    _run(db, lambda: shelf_custom.delete(db, shelf_id))
    return {"deleted": True}


@router.post("/custom/{shelf_id}/items")
def shelf_custom_add_item(shelf_id: int, payload: TitleIn, db: Session = Depends(get_db)):
    """A film the shelf does not know yet (from search) is kept without going on any list."""
    _id(shelf_id)
    _run(db, lambda: shelf_custom.get(db, shelf_id))
    if payload.item_id is not None:
        item = db.get(ShelfItem, payload.item_id)
    elif payload.tmdb_id is not None:
        item = shelf_library.find_item(db, payload.tmdb_id)
        if item is None:
            try:
                card = shelf_tmdb.summary(payload.tmdb_id)
            except shelf_tmdb.TmdbError as error:
                fail(error)
            item = shelf_library.create_item(db, card)
    else:
        raise HTTPException(status_code=422, detail="Which film? Send tmdb_id or item_id")
    if item is None:
        raise HTTPException(status_code=404, detail="Not on the shelf")
    entry = _run(db, lambda: shelf_custom.add_item(db, shelf_id, item))
    return {"entry_id": entry.id, "item": shelf_library.item_out(item)}


@router.post("/custom/{shelf_id}/decorations")
def shelf_custom_add_decoration(shelf_id: int, payload: DecorationIn, db: Session = Depends(get_db)):
    _id(shelf_id)

    def add():
        try:
            return shelf_custom.add_decoration(db, shelf_id, payload.decoration)
        except KeyError:
            raise LookupError("No such decoration.")

    entry = _run(db, add)
    return {"entry_id": entry.id, "decoration": entry.decoration}


@router.put("/custom/{shelf_id}/order")
def shelf_custom_order(shelf_id: int, payload: OrderIn, db: Session = Depends(get_db)):
    _id(shelf_id)
    _run(db, lambda: shelf_custom.reorder_entries(db, shelf_id, payload.ids))
    return {"saved": True}


@router.delete("/custom/{shelf_id}/entries/{entry_id}")
def shelf_custom_remove(shelf_id: int, entry_id: int, db: Session = Depends(get_db)):
    _id(shelf_id)
    _id(entry_id, "item")
    _run(db, lambda: shelf_custom.remove_entry(db, shelf_id, entry_id))
    return {"removed": True}
