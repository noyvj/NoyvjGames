"""Tables of the owner-only movie shelf (planning/shelf-plan.md). Kept apart from models.py so the whole
feature can be lifted out later: the shelf_* files use only `database` and `require_owner` from the rest
of the app, and no other table refers to these.

Every table here was brand new when it was added, so create_all builds them on the live Postgres at startup (main.py imports
routes_shelf, which imports this module, before init_schema() runs) and patch_schema() needs no line.
A column added to one of them LATER does need an ALTER TABLE line in database.patch_schema().

There is no user_id: only the owner account can reach any route, so there is one shelf.
"""

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, false, func

from database import Base

# Only "movie" is accepted by the API today; the rest are the planned later steps.
MEDIA_TYPES = ("movie", "tv", "book", "comic_issue", "comic_volume")


class ShelfItem(Base):
    """One title the owner has touched. The detail columns (collection, keywords, people, companies, runtime,
    backdrop) are kept for later features: suggestions, "finish this collection" lists and spine art across
    a set. `source` + `source_id` name it in an outside catalogue (TMDB for
    movies; books and comics will use another). `status` is "seen", "want", "hidden", "unsure" or NULL
    (on no list). `series` / `series_number` / `meta_json` are for later kinds (a comic issue number, a
    collected volume, a film series) and are unused by movies."""

    __tablename__ = "shelf_items"
    __table_args__ = (UniqueConstraint("media_type", "source", "source_id", name="uq_shelf_items_source"),)

    id = Column(Integer, primary_key=True)
    media_type = Column(String, nullable=False, default="movie", server_default="movie")
    source = Column(String, nullable=False, default="tmdb", server_default="tmdb")
    source_id = Column(String, nullable=False)
    title = Column(String, nullable=False)
    year = Column(Integer, nullable=True)
    release_date = Column(String, nullable=True)
    poster_path = Column(String, nullable=True)
    genres_json = Column(Text, nullable=True)     # this and the next four: JSON [{"id", "name"}]
    keywords_json = Column(Text, nullable=True)
    directors_json = Column(Text, nullable=True)
    cast_json = Column(Text, nullable=True)       # the top of the billing only
    companies_json = Column(Text, nullable=True)
    collection_id = Column(Integer, nullable=True, index=True)    # TMDB's film series, if it is in one
    collection_name = Column(String, nullable=True)
    runtime = Column(Integer, nullable=True)
    backdrop_path = Column(String, nullable=True)
    details_at = Column(DateTime(timezone=True), nullable=True)   # when the full details were last fetched
    series = Column(String, nullable=True)
    series_number = Column(Float, nullable=True)
    meta_json = Column(Text, nullable=True)
    spine_colour = Column(String, nullable=True)

    status = Column(String, nullable=True, index=True)
    stars = Column(Float, nullable=True)          # 0.5 to 5 in half steps
    status_at = Column(DateTime(timezone=True), nullable=True)   # when it went on its current list
    hide_count = Column(Integer, nullable=False, default=0, server_default="0")
    hidden_until = Column(DateTime(timezone=True), nullable=True)
    unsure_until = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ShelfAction(Base):
    """The undo log: what an item's state was before one swipe or button press."""

    __tablename__ = "shelf_actions"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("shelf_items.id"), nullable=False, index=True)
    action = Column(String, nullable=False)
    previous_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ShelfFilter(Base):
    """A custom feed filter the owner saved under a name."""

    __tablename__ = "shelf_filters"
    __table_args__ = (UniqueConstraint("media_type", "name", name="uq_shelf_filters_name"),)

    id = Column(Integer, primary_key=True)
    media_type = Column(String, nullable=False, default="movie", server_default="movie")
    name = Column(String, nullable=False)
    filters_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ShelfImportRow(Base):
    """One film from an uploaded export (Letterboxd today). The rows are the import's progress: "pending"
    rows still need a TMDB match, so an import can stop and resume at any point. `row_key` (the film's
    Letterboxd address, else title and year) makes uploading the same file twice change nothing, and
    `applied` records what was already put on the shelf, so a film removed by hand is not brought back."""

    __tablename__ = "shelf_import_rows"
    __table_args__ = (UniqueConstraint("source", "row_key", name="uq_shelf_import_rows_key"),)

    id = Column(Integer, primary_key=True)
    source = Column(String, nullable=False, default="letterboxd", server_default="letterboxd")
    row_key = Column(String, nullable=False)
    name = Column(String, nullable=False)
    year = Column(Integer, nullable=True)
    in_seen = Column(Boolean, nullable=False, default=False, server_default=false())
    in_watchlist = Column(Boolean, nullable=False, default=False, server_default=false())
    stars = Column(Float, nullable=True)
    seen_date = Column(String, nullable=True)
    watchlist_date = Column(String, nullable=True)
    state = Column(String, nullable=False, default="pending", server_default="pending", index=True)
    note = Column(String, nullable=True)          # why a row is unmatched
    item_id = Column(Integer, ForeignKey("shelf_items.id"), nullable=True)
    applied = Column(String, nullable=True)
    applied_stars = Column(Float, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ShelfSet(Base):
    """A film series or universe as TMDB last listed it, so the collection lists do not ask TMDB every time.
    `key` is "collection-<TMDB id>" or "universe-<key in shelf_universes>". The mural_* columns are the
    owner's choice of picture for the set's spine art and survive a refresh."""

    __tablename__ = "shelf_sets"

    id = Column(Integer, primary_key=True)
    key = Column(String, nullable=False, unique=True)
    name = Column(String, nullable=False)
    parts_json = Column(Text, nullable=False, default="[]")   # [{tmdb_id, title, year, release_date, ...}]
    backdrop_path = Column(String, nullable=True)
    fetched_at = Column(DateTime(timezone=True), nullable=True)
    mural_path = Column(String, nullable=True)                # chosen by the owner; NULL = the default
    mural_y = Column(Float, nullable=True)                    # 0 (top of the picture) to 100 (bottom)


class ShelfSetBlocks(Base):
    """How a set's shelf is cut into pictures: how many spines share one, and the owner's choices for the
    blocks after the first (the first block's is ShelfSet.mural_path and mural_y). `blocks_json` is
    {"<block size>:<block number from 0>": {"path": ..., "y": ...}}, so choices made at 5 and at 10 are both
    kept."""

    __tablename__ = "shelf_set_blocks"

    id = Column(Integer, primary_key=True)
    key = Column(String, nullable=False, unique=True)         # ShelfSet.key
    block_size = Column(Integer, nullable=False, default=5, server_default="5")
    blocks_json = Column(Text, nullable=True)


class ShelfArt(Base):
    """One film's spine art: the pictures TMDB offers for it, and what the owner chose. Kept apart from
    shelf_items so a choice is not tied to the film being on a list."""

    __tablename__ = "shelf_art"

    id = Column(Integer, primary_key=True)
    tmdb_id = Column(Integer, nullable=False, unique=True)
    images_json = Column(Text, nullable=True)                 # {"logos": [...], "stills": [...], "posters": [...]}
    images_at = Column(DateTime(timezone=True), nullable=True)
    top_path = Column(String, nullable=True)                  # the picture cropped at the top of the spine
    top_x = Column(Float, nullable=True)                      # 0-100 across, 0-100 down, zoom 1-4
    top_y = Column(Float, nullable=True)
    top_zoom = Column(Float, nullable=True)
    logo = Column(String, nullable=True)                      # NULL = TMDB's first logo, "none" = plain title


class ShelfCustom(Base):
    """A shelf the owner arranges by hand (the automatic sorting stays as it is). Not tied to a media type:
    what is on it says what it is, so films, shows, books and comics can share one."""

    __tablename__ = "shelf_custom_shelves"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    place = Column(Integer, nullable=False, default=0, server_default="0")    # order among the shelves
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ShelfCustomEntry(Base):
    """One thing standing on a custom shelf: a title (item_id) or a decoration (its key in shelf_decor).
    A title stands on a shelf once; a decoration may appear as often as wanted."""

    __tablename__ = "shelf_custom_entries"
    __table_args__ = (UniqueConstraint("shelf_id", "item_id", name="uq_shelf_custom_entries_item"),)

    id = Column(Integer, primary_key=True)
    shelf_id = Column(Integer, ForeignKey("shelf_custom_shelves.id"), nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("shelf_items.id"), nullable=True, index=True)
    decoration = Column(String, nullable=True)
    place = Column(Integer, nullable=False, default=0, server_default="0")    # order along the shelf


class ShelfUnlock(Base):
    """A decoration the owner has earned. Once here it stays, whatever happens to the counts."""

    __tablename__ = "shelf_unlocks"

    id = Column(Integer, primary_key=True)
    decoration = Column(String, nullable=False, unique=True)
    unlocked_at = Column(DateTime(timezone=True), server_default=func.now())
