"""GET /shelf/suggestions, owner only (planning/shelf-plan.md; the scoring is in shelf_suggest)."""

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

import shelf_suggest
import shelf_tmdb
from auth import require_owner
from database import get_db
from shelf_http import check_region, fail, no_store

router = APIRouter(prefix="/shelf", dependencies=[Depends(require_owner)])


@router.get("/suggestions")
def shelf_suggestions(
    response: Response,
    region: str = Query("US", max_length=2),
    provider: str = Query("", max_length=80),
    db: Session = Depends(get_db),
):
    no_store(response)
    region = check_region(region)
    try:
        return shelf_suggest.suggest(db, region, provider)
    except shelf_tmdb.TmdbError as error:
        fail(error)
