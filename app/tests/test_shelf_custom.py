"""The movie shelf's hand-arranged shelves, decorations and extra presets. TMDB is faked in this file;
nothing ever reaches the network. That every route is owner-only is checked in test_shelf.py."""

import json
import re
import urllib.parse
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect

import shelf_custom
import shelf_library
import shelf_tmdb
from database import Base, SessionLocal
from main import app
from shelf_decor import BY_KEY, DECORATIONS
from shelf_models import (ShelfAction, ShelfCustom, ShelfCustomEntry, ShelfItem, ShelfSet,
                          ShelfUnlock)

client = TestClient(app)
TABLES = (ShelfCustomEntry, ShelfCustom, ShelfUnlock, ShelfAction, ShelfSet, ShelfItem)


@pytest.fixture(autouse=True)
def _empty_shelf(monkeypatch):
    calls = []

    def transport(url, headers):
        calls.append(url)
        path = urllib.parse.urlparse(url).path[len("/3"):]
        number = path.split("/")[-1]
        if not path.startswith("/movie/") or number == "999":
            return 404, {}, b""
        return 200, {}, json.dumps({"id": int(number), "title": f"Fetched {number}", "release_date": "2012-03-04",
                                    "poster_path": f"/p{number}.jpg", "genres": []}).encode()

    monkeypatch.setattr(shelf_tmdb, "transport", transport)
    monkeypatch.setenv("TMDB_API_KEY", "0123456789abcdef0123456789abcdef")
    shelf_tmdb.clear_cache()
    db = SessionLocal()
    for model in TABLES:
        db.query(model).delete()
    db.commit()
    db.close()
    yield calls
    shelf_tmdb.clear_cache()


@pytest.fixture
def owner():
    body = {"username": "noyvj", "password": "hunter22"}
    resp = client.post("/auth/signup", json=body)
    if resp.status_code == 409:
        resp = client.post("/auth/login", json=body)
    return {"Authorization": f"Bearer {resp.json()['bearer_token']}"}


def films(count, **values):
    """Rows straight into the database; returns their ids."""
    db = SessionLocal()
    made = []
    start = db.query(ShelfItem).count()
    for n in range(start, start + count):
        item = ShelfItem(source_id=str(5000 + n), title=f"Film {n}", hide_count=0,
                         **dict({"status": "seen", "year": 2001}, **values))
        db.add(item)
        db.flush()
        made.append(item.id)
    db.commit()
    db.close()
    return made


def make(owner, name="Hunger Games"):
    resp = client.post("/shelf/custom", headers=owner, json={"name": name})
    assert resp.status_code == 200, resp.text
    return resp.json()["id"]


def put(owner, shelf_id, **body):
    resp = client.post(f"/shelf/custom/{shelf_id}/items", headers=owner, json=body)
    assert resp.status_code == 200, resp.text
    return resp.json()


def decorate(owner, shelf_id, key):
    return client.post(f"/shelf/custom/{shelf_id}/decorations", headers=owner, json={"decoration": key})


def overview(owner):
    resp = client.get("/shelf/custom", headers=owner)
    assert resp.status_code == 200, resp.text
    assert resp.headers["cache-control"] == "no-store"
    return resp.json()


def standing(owner, shelf_id):
    shelf = next(s for s in overview(owner)["shelves"] if s["id"] == shelf_id)
    return [e["decoration"] if "decoration" in e else e["item"]["title"] for e in shelf["entries"]]


def entry_ids(owner, shelf_id):
    return [e["id"] for s in overview(owner)["shelves"] if s["id"] == shelf_id for e in s["entries"]]


# --- shelves -------------------------------------------------------------------------------------


def test_make_rename_order_and_delete_shelves(owner):
    first, second, third = make(owner, "  Hunger   Games  "), make(owner, "Comfort"), make(owner, "Comfort")
    assert [s["name"] for s in overview(owner)["shelves"]] == ["Hunger Games", "Comfort", "Comfort"]

    resp = client.patch(f"/shelf/custom/{second}", headers=owner, json={"name": "Rainy days"})
    assert resp.json() == {"id": second, "name": "Rainy days"}
    resp = client.put("/shelf/custom/order", headers=owner, json={"ids": [third, 424242, first]})
    assert resp.json()["ids"] == [third, first, second]                 # unknown ignored, unnamed kept

    put(owner, first, item_id=films(1)[0])
    assert client.delete(f"/shelf/custom/{first}", headers=owner).json() == {"deleted": True}
    assert [s["id"] for s in overview(owner)["shelves"]] == [third, second]
    db = SessionLocal()
    assert db.query(ShelfCustomEntry).count() == 0 and db.query(ShelfItem).count() == 1   # the film stays
    db.close()
    for resp in (client.patch(f"/shelf/custom/{first}", headers=owner, json={"name": "x"}),
                 client.delete(f"/shelf/custom/{first}", headers=owner),
                 client.delete("/shelf/custom/99999999999", headers=owner),
                 client.put(f"/shelf/custom/{first}/order", headers=owner, json={"ids": []}),
                 decorate(owner, first, "lamp")):
        assert resp.status_code == 404
    assert client.post("/shelf/custom", headers=owner, json={"name": "   "}).status_code == 422
    assert client.post("/shelf/custom", headers=owner, json={"name": "x" * 61}).status_code == 422


def test_the_number_of_shelves_and_the_length_of_one_are_capped(owner, monkeypatch):
    monkeypatch.setattr(shelf_custom, "MAX_SHELVES", 2)
    monkeypatch.setattr(shelf_custom, "MAX_ENTRIES", 2)
    shelf = make(owner)
    make(owner)
    assert client.post("/shelf/custom", headers=owner, json={"name": "three"}).status_code == 409
    one, two, three = films(3)
    put(owner, shelf, item_id=one)
    put(owner, shelf, item_id=two)
    resp = client.post(f"/shelf/custom/{shelf}/items", headers=owner, json={"item_id": three})
    assert resp.status_code == 409 and "full" in resp.json()["detail"]
    assert decorate(owner, shelf, "plant").status_code == 409
    put(owner, shelf, item_id=one)                                       # already there: still fine


def test_films_and_decorations_stand_in_order_and_move(owner):
    shelf = make(owner)
    ids = films(3)
    assert decorate(owner, shelf, "bookend-left").status_code == 200
    for item_id in ids:
        put(owner, shelf, item_id=item_id)
    decorate(owner, shelf, "plant")
    decorate(owner, shelf, "plant")                                      # as many as wanted
    again = put(owner, shelf, item_id=ids[0])                            # a film stands there once
    assert standing(owner, shelf) == ["bookend-left", "Film 0", "Film 1", "Film 2", "plant", "plant"]
    order = entry_ids(owner, shelf)
    assert again["entry_id"] == order[1]

    wanted = [order[3], order[0], order[1]]
    assert client.put(f"/shelf/custom/{shelf}/order", headers=owner, json={"ids": wanted}).json() == {"saved": True}
    assert entry_ids(owner, shelf) == wanted + [order[2], order[4], order[5]]
    assert client.delete(f"/shelf/custom/{shelf}/entries/{order[4]}", headers=owner).json() == {"removed": True}
    other = make(owner, "Other")
    assert client.delete(f"/shelf/custom/{other}/entries/{order[0]}", headers=owner).status_code == 404
    assert len(entry_ids(owner, shelf)) == 5


def test_a_film_from_search_is_kept_without_going_on_a_list(owner, _empty_shelf):
    shelf = make(owner)
    out = put(owner, shelf, tmdb_id=77)
    assert out["item"]["title"] == "Fetched 77" and out["item"]["status"] is None
    for name in ("seen", "want", "unsure", "hidden"):
        assert client.get(f"/shelf/items?list={name}", headers=owner).json()["items"] == []
    shelf_tmdb.clear_cache()
    del _empty_shelf[:]
    put(owner, shelf, tmdb_id=77)                                        # known now: TMDB is not asked
    assert _empty_shelf == [] and standing(owner, shelf) == ["Fetched 77"]
    url = f"/shelf/custom/{shelf}/items"
    assert client.post(url, headers=owner, json={"tmdb_id": 999}).status_code == 404
    assert client.post(url, headers=owner, json={"item_id": 12345}).status_code == 404
    assert client.post(url, headers=owner, json={}).status_code == 422


def test_which_shelves_a_film_is_on(owner):
    a, b = make(owner, "A"), make(owner, "B")
    item = films(1)[0]
    entry = put(owner, b, item_id=item)["entry_id"]
    decorate(owner, a, "lamp")
    expected = [{"id": a, "name": "A", "films": 0, "entry_id": None},
                {"id": b, "name": "B", "films": 1, "entry_id": entry}]
    assert client.get(f"/shelf/custom/for?item_id={item}", headers=owner).json()["shelves"] == expected
    assert client.get("/shelf/custom/for?tmdb_id=5000", headers=owner).json()["shelves"] == expected
    unknown = client.get("/shelf/custom/for?tmdb_id=4", headers=owner).json()["shelves"]
    assert [s["entry_id"] for s in unknown] == [None, None]


def test_removing_a_film_takes_it_off_every_custom_shelf(owner):
    a, b = make(owner, "A"), make(owner, "B")
    gone, stays = films(2)
    for shelf in (a, b):
        put(owner, shelf, item_id=gone)
        put(owner, shelf, item_id=stays)
    decorate(owner, a, "popcorn")
    resp = client.post("/shelf/actions", headers=owner, json={"action": "remove", "item_id": gone})
    assert resp.status_code == 200
    assert standing(owner, a) == ["Film 1", "popcorn"] and standing(owner, b) == ["Film 1"]
    # Moving between lists is not leaving the collection.
    assert client.post("/shelf/actions", headers=owner, json={"action": "want", "item_id": stays}).status_code == 200
    assert len(standing(owner, b)) == 1


def test_the_export_carries_the_shelves_and_unlocks(owner):
    shelf = make(owner)
    ids = films(10)
    put(owner, shelf, item_id=ids[0])
    decorate(owner, shelf, "clapperboard")
    data = client.get("/shelf/export", headers=owner).json()
    assert data["custom_shelves"] == [{"name": "Hunger Games", "entries": [
        {"item_id": ids[0], "media_type": "movie", "source": "tmdb", "source_id": "5000", "title": "Film 0"},
        {"decoration": "clapperboard"}]}]
    assert [u["key"] for u in data["unlocked_decorations"]] == ["clapperboard"]


# --- decorations ---------------------------------------------------------------------------------


def decorations(owner):
    return {d["key"]: d for d in overview(owner)["decorations"]}


def test_milestones_unlock_from_the_data_and_stay_unlocked(owner):
    shelf = make(owner)
    before = decorations(owner)
    assert before["plant"]["unlocked"] and not before["clapperboard"]["unlocked"]
    assert before["clapperboard"]["how"] == "See 10 films" and before["clapperboard"]["progress"] == 0
    resp = decorate(owner, shelf, "clapperboard")
    assert resp.status_code == 403 and "See 10 films" in resp.json()["detail"]
    assert decorate(owner, shelf, "nothing").status_code == 404

    ids = films(10, stars=5.0, year=1975, genres_json=json.dumps([{"id": 27, "name": "Horror"}]))
    after = decorations(owner)
    for key in ("clapperboard", "ticket", "pumpkin", "star"):
        assert after[key]["unlocked"] and after[key]["new"], key
    assert after["reel"] == dict(after["reel"], unlocked=False, progress=10, goal=50, new=False)
    assert after["globe"]["progress"] == 1 and after["rocket"]["progress"] == 0

    db = SessionLocal()
    db.query(ShelfItem).filter(ShelfItem.id.in_(ids)).delete(synchronize_session=False)
    db.commit()
    db.close()
    later = decorations(owner)
    assert later["clapperboard"]["unlocked"] and not later["clapperboard"]["new"]
    assert later["clapperboard"]["progress"] == 10
    assert decorate(owner, shelf, "clapperboard").status_code == 200


def test_every_count_is_measured(owner):
    for n in range(6):
        films(1, year=1950 + n * 10, directors_json=json.dumps([{"id": n, "name": "D"}, {"id": 100, "name": "E"}]),
              genres_json=json.dumps([{"id": 878, "name": "Science Fiction"}]), stars=None if n else 4.5)
    films(3, status="want")                                              # not seen: counts for nothing
    db = SessionLocal()
    parts = [{"tmdb_id": 5000 + i, "title": "x", "year": 2001, "release_date": "2001-01-01"} for i in (0, 1)]
    db.query(ShelfItem).filter(ShelfItem.source_id.in_(["5000", "5001"])).update(
        {"collection_id": 8}, synchronize_session=False)
    db.add(ShelfSet(key="collection-8", name="Pair", parts_json=json.dumps(parts),
                    fetched_at=shelf_library.utcnow()))
    db.commit()
    numbers = shelf_custom.counts(db)
    db.close()
    assert numbers == {"seen": 6, "rated": 1, "five": 0, "horror": 0, "scifi": 6, "decades": 6, "directors": 7,
                       "sets": 1}
    assert {d["count"] for d in DECORATIONS if d["count"]} == set(numbers)
    assert decorations(owner)["trophy"]["unlocked"]


def test_every_decoration_has_a_drawing():
    drawings = (Path(__file__).resolve().parents[2] / "shelf" / "shelf-decor.js").read_text(encoding="utf-8")
    drawn = set(re.findall(r'^    "?([a-z-]+)"?: \[$', drawings, re.MULTILINE))
    assert drawn == set(BY_KEY)


# --- presets and the schema ----------------------------------------------------------------------


def test_extra_presets_are_grouped_and_are_filters_the_feed_accepts(owner):
    presets = client.get("/shelf/filters", headers=owner).json()["presets"]
    assert len({p["id"] for p in presets}) == len(presets)
    row = [p for p in presets if not p.get("group")]
    assert row[0]["id"] == "popular" and len(row) == 21                  # the chip row has not grown
    more = [p for p in presets if p.get("group")]
    assert {p["group"] for p in more} == {"Genres", "Older films", "Picks"} and len(more) > 20
    for preset in more:
        spec = preset["filters"]
        assert set(spec) <= {"genres", "year_from", "year_to", "sort"}, preset
        assert spec.get("sort", "popular") in shelf_library.SORTS
        assert len(spec.get("genres", [])) <= 10


def test_the_new_tables_appear_beside_tables_that_already_hold_data(tmp_path):
    """As on the live database: the step 2 tables exist with rows, and startup's create_all adds the rest."""
    engine = create_engine(f"sqlite:///{tmp_path}/old.db")
    new = {"shelf_custom_shelves", "shelf_custom_entries", "shelf_unlocks"}
    Base.metadata.create_all(engine, tables=[t for name, t in Base.metadata.tables.items() if name not in new])
    with engine.begin() as conn:
        conn.execute(ShelfItem.__table__.insert().values(source_id="1", title="Old", hide_count=0))
    Base.metadata.create_all(engine)
    assert new <= set(inspect(engine).get_table_names())
    with engine.connect() as conn:
        assert conn.execute(ShelfItem.__table__.select()).one().title == "Old"
