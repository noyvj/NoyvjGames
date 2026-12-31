"""Importing the owner's Letterboxd export (watched.csv, ratings.csv, watchlist.csv, or the whole zip).

Uploading only reads the files into shelf_import_rows; the matching to TMDB happens a few rows at a time
(`step`), so it can stop and resume. Running the same file twice changes nothing. CSV text is untrusted:
it is length-capped, stored and shown as plain text, and never used in an address except as a search word.

Columns (found by name): "Date,Name,Year,Letterboxd URI" in watched.csv and watchlist.csv, the same plus
"Rating" (0.5 to 5 in half steps) in ratings.csv.
"""

import csv
import io
import re
import unicodedata
import zipfile
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

import shelf_library
import shelf_tmdb
from shelf_models import ShelfImportRow, ShelfItem

WANTED = {"watched.csv": "watched", "ratings.csv": "ratings", "watchlist.csv": "watchlist"}
# The export also keeps copies of these names under folders that are not the shelf's business.
SKIP_FOLDERS = {"deleted", "orphaned", "likes", "lists", "__macosx"}
MAX_CSV_BYTES = 5_000_000
MAX_ROWS = 20_000
MAX_NAME = 300


def kind_of(filename: str) -> Optional[str]:
    """Which list a lone CSV is, from its name ("watched (1).csv" counts)."""
    name = filename.replace("\\", "/").rsplit("/", 1)[-1].lower()
    if not name.endswith(".csv"):
        return None
    if "watchlist" in name:
        return "watchlist"
    if "rating" in name:
        return "ratings"
    if "watched" in name:
        return "watched"
    return None


def read_upload(data: bytes, filename: str) -> list:
    """[(kind, text)] from an uploaded zip or CSV. Raises ValueError with a message for the page."""
    if data[:2] == b"PK":
        try:
            archive = zipfile.ZipFile(io.BytesIO(data))
            chosen = {}
            for info in archive.infolist():
                parts = [p.lower() for p in info.filename.split("/")]
                if parts[-1] not in WANTED or set(parts[:-1]) & SKIP_FOLDERS or len(parts) > 2:
                    continue
                if info.file_size > MAX_CSV_BYTES:
                    raise ValueError(f"{parts[-1]} inside the zip is too big to be an export.")
                best = chosen.get(parts[-1])
                if best is None or len(parts) < best[0]:
                    chosen[parts[-1]] = (len(parts), info)
            found = []
            for name, (_, info) in sorted(chosen.items()):
                with archive.open(info) as handle:
                    found.append((WANTED[name], _decode(handle.read(MAX_CSV_BYTES + 1)[:MAX_CSV_BYTES])))
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError, EOFError):
            raise ValueError("That zip could not be opened. Upload the file Letterboxd gave you, or the CSVs in it.")
        if not found:
            raise ValueError("No watched.csv, ratings.csv or watchlist.csv was found in that zip.")
        return found
    kind = kind_of(filename)
    if kind is None:
        raise ValueError("Upload the export zip, or a file named watched.csv, ratings.csv or watchlist.csv.")
    if len(data) > MAX_CSV_BYTES:
        raise ValueError("That file is too big to be an export.")
    return [(kind, _decode(data))]


def _decode(data: bytes) -> str:
    return data.decode("utf-8-sig", errors="replace").replace("\x00", "")


def _stars(value: str) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if 0.5 <= number <= 5 and number * 2 == int(number * 2) else None


def _date(value: str) -> Optional[str]:
    return value if re.match(r"^\d{4}-\d{2}-\d{2}$", value or "") else None


def parse(kind: str, text: str) -> tuple:
    """(rows, skipped_count) of one CSV."""
    try:
        reader = csv.reader(io.StringIO(text))
        header = [h.strip().lower() for h in next(reader, [])]
        if "name" not in header or "year" not in header:
            raise ValueError(f"The {kind} file has no Name and Year columns, so it is not a Letterboxd export.")
        rows, skipped = [], 0
        for values in reader:
            if not any(v.strip() for v in values):
                continue
            record = {h: (values[i].strip() if i < len(values) else "") for i, h in enumerate(header)}
            name = record.get("name", "")[:MAX_NAME]
            if not name or len(rows) >= MAX_ROWS:
                skipped += 1
                continue
            year_text = record.get("year", "")
            year = int(year_text) if re.match(r"^(18|19|20)\d\d$", year_text) else None
            uri = record.get("letterboxd uri", "")[:200]
            rows.append({
                "key": uri if uri.startswith("http") else f"{name.casefold()}|{year or ''}",
                "name": name, "year": year,
                "stars": _stars(record.get("rating", "")) if kind == "ratings" else None,
                "date": _date(record.get("date", "")),
            })
    except csv.Error:
        raise ValueError(f"The {kind} file could not be read as CSV.")
    return rows, skipped


def _signature(row: ShelfImportRow) -> str:
    return f"{int(row.in_seen)}|{int(row.in_watchlist)}|{row.stars or ''}"


def store(db: Session, files: list) -> dict:
    """Merge parsed files into the import rows. A row goes back to "pending" only when it says something new."""
    existing = {r.row_key: r for r in db.query(ShelfImportRow).filter(ShelfImportRow.source == "letterboxd")}
    before = {key: (_signature(row), row.state) for key, row in existing.items()}
    new, skipped = set(), 0
    # ratings last, so that the rating date never replaces the watched date
    for kind, text in sorted(files, key=lambda f: ("watched", "watchlist", "ratings").index(f[0])):
        rows, bad = parse(kind, text)
        skipped += bad
        for data in rows:
            row = existing.get(data["key"])
            if row is None:
                row = ShelfImportRow(source="letterboxd", row_key=data["key"], name=data["name"], year=data["year"],
                                     in_seen=False, in_watchlist=False, state="pending")
                db.add(row)
                existing[data["key"]] = row
                new.add(data["key"])
            if kind == "watchlist":
                row.in_watchlist = True
                row.watchlist_date = data["date"] or row.watchlist_date
            else:
                row.in_seen = True
                if kind == "watched" or not row.seen_date:
                    row.seen_date = data["date"] or row.seen_date
                if data["stars"] is not None:
                    row.stars = data["stars"]
    updated = 0
    for key, (signature, state) in before.items():
        row = existing[key]
        if _signature(row) != signature and state != "skipped":
            row.state = "pending"
            updated += 1
    db.commit()
    return {"files": [f[0] for f in files], "added": len(new), "updated": updated, "ignored_rows": skipped,
            **progress(db)}


def progress(db: Session) -> dict:
    out = {"pending": 0, "done": 0, "unmatched": 0, "skipped": 0}
    for (state,) in db.query(ShelfImportRow.state).all():
        if state in out:
            out[state] += 1
    return out


def normalise(title: str) -> str:
    text = unicodedata.normalize("NFKD", title or "").casefold().replace("&", " and ")
    return "".join(c for c in text if c.isalnum())


def match(name: str, year: Optional[int]) -> tuple:
    """(card, None) for a confident TMDB match, else (None, why). Exact title (or original title) with
    the same year, then a year one either side; two equally likely films are left for the owner."""
    wanted = normalise(name)

    def exact(cards, slack):
        return [c for c in cards
                if wanted and wanted in (normalise(c["title"]), normalise(c.get("original_title", "")))
                and (year is None or (c["year"] is not None and abs(c["year"] - year) <= slack))]

    found = exact(shelf_tmdb.search_movies(name, primary_year=year), 0) if year else []
    if not found:
        cards = shelf_tmdb.search_movies(name)
        found = exact(cards, 0) or exact(cards, 1)
    if not found:
        return None, "No film with that title and year."
    found.sort(key=lambda c: c.get("vote_count", 0), reverse=True)
    if len(found) > 1 and found[0].get("vote_count", 0) < 5 * found[1].get("vote_count", 0) + 10:
        return None, "More than one film has that title and year."
    return found[0], None


def _when(date_text: Optional[str]) -> datetime:
    if date_text:
        return datetime.fromisoformat(date_text).replace(hour=12, tzinfo=timezone.utc)
    return shelf_library.utcnow()


def apply_row(db: Session, row: ShelfImportRow, item: ShelfItem) -> None:
    """Put a matched row on the shelf. Never demotes a seen film and never overwrites stars set by hand."""
    if row.in_seen:
        if item.status != "seen":
            item.status, item.status_at = "seen", _when(row.seen_date)
            item.hidden_until = item.unsure_until = None
        if row.stars is not None and (item.stars is None or item.stars == row.applied_stars):
            item.stars = row.stars
    elif row.in_watchlist and item.status is None:
        item.status, item.status_at = "want", _when(row.watchlist_date)
    row.item_id = item.id
    row.applied, row.applied_stars = _signature(row), row.stars
    row.state, row.note = "done", None


def finish_row(db: Session, row: ShelfImportRow, card: dict) -> ShelfItem:
    item = shelf_library.find_item(db, card["tmdb_id"]) or shelf_library.create_item(db, card)
    apply_row(db, row, item)
    return item


def step(db: Session, limit: int) -> dict:
    """Match and apply up to `limit` pending rows, committing each. Stops early (keeping what was done)
    when TMDB is slow or unhappy; raises TmdbKeyMissing before doing anything without a key."""
    if not shelf_tmdb.key_set():
        raise shelf_tmdb.TmdbKeyMissing()
    rows = db.query(ShelfImportRow).filter(ShelfImportRow.state == "pending").order_by(ShelfImportRow.id).limit(limit).all()
    matched, unmatched, problem = 0, 0, None
    for row in rows:
        item = None
        try:
            item = db.get(ShelfItem, row.item_id) if row.item_id else None
            if item is not None:
                if row.applied != _signature(row):
                    apply_row(db, row, item)
                else:
                    row.state = "done"
                matched += 1
            else:
                card, why = match(row.name, row.year)
                if card:
                    item = finish_row(db, row, card)
                    matched += 1
                else:
                    row.state, row.note = "unmatched", why
                    unmatched += 1
        except shelf_tmdb.TmdbNotFound:
            row.state, row.note = "unmatched", "TMDB has no such entry."
            unmatched += 1
        except shelf_tmdb.TmdbError as error:
            db.rollback()
            problem = error
            break
        db.commit()
        if item is not None:
            try:
                shelf_library.enrich(item)
                db.commit()
            except shelf_tmdb.TmdbError as error:   # the film is saved; /shelf/enrich fills the rest later
                db.rollback()
                problem = error
                break
    return {"matched": matched, "newly_unmatched": unmatched, "error": str(problem) if problem else None,
            "retry_after": problem.retry_after if problem else None, **progress(db)}
