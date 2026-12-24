"""Query the Archive -- turns the record and the last Search into the plain data the page draws. No decisions are made here."""

import achievements
import archive
import check
import drawer
import hints
import slips

SHOWN_ROWS = 100


def stacks(record):
    """Six shelves of six drawers: closed, open (the one on the desk) or filed."""
    out = []
    for shelf in slips.SHELVES:
        drawers = []
        for slip in slips.on_shelf(shelf["number"]):
            drawers.append({"id": slip["id"], "number": slip["drawer"], "title": slip["title"], "filed": slip["id"] in record["filed"],
                            "current": slip["id"] == record["current"], "started": slip["id"] in record["drafts"]})
        out.append({"number": shelf["number"], "name": shelf["name"], "line": shelf["line"], "drawers": drawers,
                    "filed": sum(1 for d in drawers if d["filed"]), "total": len(drawers)})
    return out


_index = []


def index():
    """The Archive index: every table with its columns and row count."""
    if not _index:
        db = check.database(archive.REAL)
        for table, line, columns in archive.SCHEMA:
            count = db.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0]
            _index.append({"name": table, "line": line, "rows": count,
                           "columns": [{"name": c[0], "kind": c[1].lower(), "means": c[2]} for c in columns]})
    return _index


def slip_card(record):
    slip = slips.BY_ID.get(record["current"])
    if slip is None:
        return None
    filed = slip["id"] in record["filed"]
    return {"id": slip["id"], "shelf": slip["shelf"], "drawer": slip["drawer"], "shelf_name": slips.SHELVES[slip["shelf"] - 1]["name"],
            "title": slip["title"], "ask": slip["ask"], "wants": slip["wants"], "ordered": slip["ordered"], "tables": list(slip["tables"]),
            "filed": filed, "note": slip["note"] if filed else ""}


def result_table(result):
    if not result or not result.get("ok"):
        return None
    rows = result["rows"]
    total = len(rows)
    shown = min(total, SHOWN_ROWS)
    count = "more than %d rows" % (total - 1) if result["truncated"] else "%d row%s" % (total, "" if total == 1 else "s")
    if shown < total:
        count += ", the first %d shown" % shown
    return {"columns": result["columns"], "rows": rows[:shown], "total": total, "count": count}


def chips(record):
    slip = slips.BY_ID.get(record["current"])
    _cards, words = drawer.view(record["clauses"], slip["shelf"] if slip else 6)
    tables = slip["tables"] if slip else archive.TABLES
    columns = []
    for t in (slip["tables"] if slip else ()):
        columns += [c for c in archive.COLUMNS[t] if c not in columns]
    return {"words": words, "tables": [{"label": t, "insert": t + "|"} for t in tables],
            "columns": [{"label": c, "insert": c + "|"} for c in columns]}


def totals(record):
    filed = len(record["filed"])
    return {"filed": filed, "total": slips.TOTAL, "percent": int(100 * filed / slips.TOTAL), "clauses": len(record["clauses"]),
            "clauses_total": drawer.TOTAL, "searches": record["searches"], "tables": len(record["tables"]), "tables_total": len(archive.TABLES)}


def hint_box(record, top=hints.TOP):
    slip = slips.BY_ID.get(record["current"])
    return hints.view(slip, record["helped"].get(record["current"], 0), top)


def achievement_views(record):
    facts = achievements.facts(record)
    return achievements.view(facts), achievements.summary(facts), achievements.goals(facts)
