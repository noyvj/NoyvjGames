"""What the movie shelf's routers share: turning TMDB trouble into an HTTP answer, the region check and
the no-store header."""

from fastapi import HTTPException, Response

import shelf_tmdb

MAX_ID = 2_000_000_000


def fail(error: shelf_tmdb.TmdbError):
    headers = {"Retry-After": str(error.retry_after)} if error.retry_after else None
    raise HTTPException(status_code=error.status, detail=str(error), headers=headers)


def check_region(region: str) -> str:
    region = region.upper()
    if region not in shelf_tmdb.REGIONS:
        raise HTTPException(status_code=422, detail="Region must be US or AU")
    return region


def no_store(response: Response):
    response.headers["Cache-Control"] = "no-store"
