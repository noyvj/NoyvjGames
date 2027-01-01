"""The owner-only movie shelf: who may call it, swipes and the hide schedule, undo, the feed and its
filters, search and details, the stored details, the Letterboxd import and the export. TMDB is a fake in
this file; nothing ever reaches the network."""

import io
import json
import urllib.parse
import zipfile
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

import shelf_import
import shelf_library
import shelf_tmdb
from database import SessionLocal
from main import app
from shelf_models import ShelfAction, ShelfFilter, ShelfImportRow, ShelfItem

client = TestClient(app)
V3_KEY = "0123456789abcdef0123456789abcdef"


def _movie(tmdb_id, title, year, genres=(), votes=100, **extra):
    return dict({"id": tmdb_id, "title": title, "original_title": title, "release_date": f"{year}-05-01",
                 "genre_ids": list(genres), "poster_path": f"/p{tmdb_id}.jpg", "overview": f"About {title}.",
                 "vote_count": votes, "popularity": votes, "adult": False}, **extra)


class FakeTmdb:
    """Stands in for shelf_tmdb.transport."""

    def __init__(self):
        self.movies = [_movie(i, f"Film {i}", 2000 + i % 20, [27] if i % 2 else [35]) for i in range(1, 46)]
        self.movies += [_movie(603, "The Matrix", 1999, [878], 25000),
                        _movie(900, "Alone", 2020, votes=40), _movie(901, "Alone", 2020, votes=35),
                        _movie(902, "Amélie & Friends", 2001, votes=10)]
        self.calls = []
        self.fail = None          # (status, headers) to answer everything with
        self.fail_details = None  # the same, for /movie/<id> only

    def __call__(self, url, headers):
        self.calls.append((url, headers))
        parsed = urllib.parse.urlparse(url)
        query = dict(urllib.parse.parse_qsl(parsed.query))
        path = parsed.path[len("/3"):]
        fail = self.fail or (path.startswith("/movie/") and self.fail_details)
        if fail:
            return fail[0], fail[1], b""
        body = self.answer(path, query)
        if body is None:
            return 404, {}, b""
        return 200, {}, json.dumps(body).encode()

    def detail_calls(self):
        return [u for u, _ in self.calls if "/3/movie/" in u]

    def answer(self, path, query):
        if path == "/genre/movie/list":
            return {"genres": [{"id": 27, "name": "Horror"}, {"id": 35, "name": "Comedy"},
                               {"id": 878, "name": "Science Fiction"}]}
        if path == "/watch/providers/movie":
            names = {"US": [(8, "Netflix"), (15, "Hulu")], "AU": [(8, "Netflix"), (21, "Stan")]}
            return {"results": [{"provider_id": i, "provider_name": n, "display_priority": i}
                                for i, n in names[query["watch_region"]]]}
        if path == "/discover/movie":
            page = int(query.get("page", 1))
            found = self.movies
            if query.get("with_genres"):
                found = [m for m in found if int(query["with_genres"].split(",")[0]) in m["genre_ids"]]
            return {"page": page, "total_pages": (len(found) + 19) // 20, "results": found[(page - 1) * 20:page * 20]}
        if path == "/search/movie":
            words = shelf_import.normalise(query["query"])     # loose about accents and "&", as TMDB is
            found = [m for m in self.movies if words in shelf_import.normalise(m["title"])]
            year = query.get("primary_release_year") or query.get("year")
            if year:
                found = [m for m in found if m["release_date"].startswith(year)]
            return {"results": found[:20]}
        if path in ("/search/person", "/search/company"):
            return {"results": [{"id": 525, "name": "Some Name", "origin_country": "US",
                                 "known_for": [{"title": "Film 1"}]}]}
        if path.startswith("/movie/"):
            movie = next((m for m in self.movies if str(m["id"]) == path.split("/")[2]), None)
            if movie is None:
                return None
            names = {27: "Horror", 35: "Comedy", 878: "Science Fiction"}
            return dict(
                movie, genres=[{"id": g, "name": names[g]} for g in movie["genre_ids"]], runtime=101,
                backdrop_path=f"/b{movie['id']}.jpg",
                belongs_to_collection={"id": 2344, "name": "The Matrix Collection"} if movie["id"] == 603 else None,
                production_companies=[{"id": 174, "name": "Warner Bros."}],
                keywords={"keywords": [{"id": 310, "name": "artificial intelligence"}]},
                credits={"crew": [{"id": 9340, "job": "Director", "name": "A Director"},
                                  {"id": 1, "job": "Producer", "name": "Not Them"}],
                         "cast": [{"id": 100 + i, "name": f"Actor {i}"} for i in range(15)]},
                **{"watch/providers": {"results": {
                    "US": {"link": "https://www.themoviedb.org/movie/1/watch?locale=US",
                           "flatrate": [{"provider_name": "Netflix"}], "rent": [{"provider_name": "Apple TV"}]},
                    "AU": {"link": "javascript:alert(1)", "flatrate": [{"provider_name": "Stan"}]}}}})
        return None


def _use(monkeypatch, fake):
    monkeypatch.setattr(shelf_tmdb, "transport", fake)
    monkeypatch.setenv("TMDB_API_KEY", V3_KEY)


@pytest.fixture
def tmdb(monkeypatch):
    fake = FakeTmdb()
    _use(monkeypatch, fake)
    shelf_tmdb.clear_cache()
    yield fake
    shelf_tmdb.clear_cache()


@pytest.fixture(autouse=True)
def _empty_shelf(monkeypatch):
    monkeypatch.delenv("TMDB_API_KEY", raising=False)

    def no_network(url, headers):
        raise AssertionError("a test reached for TMDB without the fake")

    monkeypatch.setattr(shelf_tmdb, "transport", no_network)
    shelf_tmdb.clear_cache()
    db = SessionLocal()
    for model in (ShelfAction, ShelfImportRow, ShelfFilter, ShelfItem):
        db.query(model).delete()
    db.commit()
    db.close()


def _bearer(username):
    resp = client.post("/auth/signup", json={"username": username, "password": "hunter22"})
    if resp.status_code == 409:
        resp = client.post("/auth/login", json={"username": username, "password": "hunter22"})
    return {"Authorization": f"Bearer {resp.json()['bearer_token']}"}


@pytest.fixture
def owner():
    return _bearer("noyvj")


def act(owner, action, tmdb_id=None, **extra):
    body = dict(action=action, **extra)
    if tmdb_id is not None:
        body["tmdb_id"] = tmdb_id
    resp = client.post("/shelf/actions", headers=owner, json=body)
    assert resp.status_code == 200, resp.text
    return resp.json()


def listed(owner, name):
    resp = client.get(f"/shelf/items?list={name}", headers=owner)
    assert resp.status_code == 200
    return resp.json()["items"]


def feed_ids(owner, **params):
    resp = client.get("/shelf/feed", headers=owner, params=params)
    assert resp.status_code == 200, resp.text
    return [m["tmdb_id"] for m in resp.json()["movies"]]


def later(monkeypatch, days):
    real = shelf_library.utcnow
    monkeypatch.setattr(shelf_library, "utcnow", lambda: real() + timedelta(days=days))


# --- who may call it ---------------------------------------------------------------------------


def _shelf_routes():
    for route in app.routes:
        if route.path.startswith("/shelf"):
            path = route.path.replace("{item_id}", "1").replace("{tmdb_id}", "1").replace("{kind}", "genres") \
                .replace("{filter_id}", "1").replace("{row_id}", "1").replace("{set_key}", "universe-mcu") \
                .replace("{shelf_id}", "1").replace("{entry_id}", "1")
            for method in route.methods - {"HEAD"}:
                yield method, path


def test_every_shelf_route_is_owner_only():
    other = _bearer("notowner_shelf")
    routes = list(_shelf_routes())
    assert len(routes) == 40
    for method, path in routes:
        assert client.request(method, path).status_code == 401, (method, path)
        assert client.request(method, path, headers=other).status_code == 403, (method, path)
        # the AI admin token is not the owner
        assert client.request(method, path, headers={"X-Admin-Token": "test-ai-token"}).status_code == 401, (method, path)


# --- without a key -------------------------------------------------------------------------------


def test_without_a_key_tmdb_parts_say_so_and_the_rest_works(owner):
    status = client.get("/shelf/status", headers=owner).json()
    assert status["tmdb_key_set"] is False and status["counts"] == {"seen": 0, "want": 0, "unsure": 0, "hidden": 0}
    for path in ("/shelf/feed", "/shelf/search?q=x", "/shelf/movie/603", "/shelf/lookup/genres"):
        resp = client.get(path, headers=owner)
        assert resp.status_code == 503 and "TMDB key is not set yet" in resp.json()["detail"], path
    assert client.post("/shelf/actions", headers=owner, json={"action": "seen", "tmdb_id": 603}).status_code == 503
    assert client.post("/shelf/import/step", headers=owner, json={}).status_code == 503
    assert client.post("/shelf/enrich", headers=owner, json={}).status_code == 503
    assert client.get("/shelf/filters", headers=owner).json()["presets"]
    assert client.get("/shelf/export", headers=owner).status_code == 200
    up = client.post("/shelf/import/letterboxd?filename=watched.csv", headers=owner,
                     content=b"Date,Name,Year,Letterboxd URI\n2024-01-02,Film 1,2001,https://boxd.it/a\n")
    assert up.status_code == 200 and up.json()["pending"] == 1


def test_a_v3_key_goes_in_the_address_and_a_v4_token_in_a_header(owner, tmdb, monkeypatch):
    client.get("/shelf/lookup/genres", headers=owner)
    url, headers = tmdb.calls[-1]
    assert "api_key=" + V3_KEY in url and "Authorization" not in headers
    token = "eyJ" + "a" * 200
    monkeypatch.setenv("TMDB_API_KEY", token)
    shelf_tmdb.clear_cache()
    client.get("/shelf/lookup/genres", headers=owner)
    url, headers = tmdb.calls[-1]
    assert "api_key" not in url and token not in url and headers["Authorization"] == "Bearer " + token


def test_tmdb_trouble_is_reported_without_the_key(owner, tmdb, monkeypatch):
    tmdb.fail = (401, {})
    resp = client.get("/shelf/search?q=x", headers=owner)
    assert resp.status_code == 502 and "rejected the key" in resp.json()["detail"]
    tmdb.fail = (429, {"retry-after": "7"})
    resp = client.get("/shelf/search?q=y", headers=owner)
    assert resp.status_code == 429 and resp.headers["retry-after"] == "7"
    before = len(tmdb.calls)
    tmdb.fail = None
    assert client.get("/shelf/search?q=z", headers=owner).status_code == 429   # still waiting
    assert len(tmdb.calls) == before
    shelf_tmdb.clear_cache()

    def boom(url, headers):
        raise OSError("failed for " + url)

    monkeypatch.setattr(shelf_tmdb, "transport", boom)
    resp = client.get("/shelf/search?q=w", headers=owner)
    assert resp.status_code == 502 and V3_KEY not in resp.text


def test_answers_are_cached(owner, tmdb):
    client.get("/shelf/search?q=matrix", headers=owner)
    before = len(tmdb.calls)
    client.get("/shelf/search?q=matrix", headers=owner)
    assert len(tmdb.calls) == before


# --- swipes --------------------------------------------------------------------------------------


def test_seen_want_and_unsure_land_on_their_lists_and_leave_the_feed(owner, tmdb):
    assert 1 in feed_ids(owner)
    seen = act(owner, "seen", 1)["item"]
    assert seen["status"] == "seen" and seen["title"] == "Film 1" and seen["genres"] == ["Horror"]
    assert seen["stars"] is None and seen["poster_path"] == "/p1.jpg"
    act(owner, "want", 2)
    act(owner, "unsure", 3)
    assert [i["tmdb_id"] for i in listed(owner, "seen")] == [1]
    assert [i["tmdb_id"] for i in listed(owner, "want")] == [2]
    assert [i["tmdb_id"] for i in listed(owner, "unsure")] == [3]
    assert not {1, 2, 3} & set(feed_ids(owner))


def test_stars_are_optional_and_go_in_halves(owner, tmdb):
    item = act(owner, "seen", 1)["item"]
    patched = client.patch(f"/shelf/items/{item['id']}", headers=owner, json={"stars": 3.5})
    assert patched.status_code == 200 and patched.json()["item"]["stars"] == 3.5
    assert client.patch(f"/shelf/items/{item['id']}", headers=owner, json={"stars": 3.3}).status_code == 422
    assert client.patch(f"/shelf/items/{item['id']}", headers=owner, json={"stars": 6}).status_code == 422
    assert client.patch(f"/shelf/items/{item['id']}", headers=owner, json={"stars": None}).json()["item"]["stars"] is None
    assert act(owner, "seen", 2, stars=4)["item"]["stars"] == 4


def test_hiding_gets_longer_each_time_and_is_never_forever(owner, tmdb, monkeypatch):
    assert [shelf_library.hide_days(n) for n in range(1, 8)] == [30, 90, 180, 365, 365, 365, 365]
    start = shelf_library.utcnow()
    clock = [start]
    monkeypatch.setattr(shelf_library, "utcnow", lambda: clock[0])
    for days in (30, 90, 180, 365, 365):
        done = act(owner, "hide", 1)
        assert done["hidden_days"] == days
        assert act(owner, "hide", 1)["action_id"] is None          # a second press does not lengthen it
        clock[0] += timedelta(days=days - 1)
        assert 1 not in feed_ids(owner)
        clock[0] += timedelta(days=2)
        assert 1 in feed_ids(owner)


def test_hidden_can_be_listed_and_unhidden(owner, tmdb):
    act(owner, "hide", 1)
    hidden = listed(owner, "hidden")
    assert hidden[0]["hidden_until"] and 1 not in feed_ids(owner)
    act(owner, "unhide", item_id=hidden[0]["id"])
    assert listed(owner, "hidden") == [] and 1 in feed_ids(owner)
    assert act(owner, "hide", 1)["hidden_days"] == 90               # the next hide is still longer
    resp = client.post("/shelf/actions", headers=owner, json={"action": "unhide", "tmdb_id": 2})
    assert resp.status_code == 404


def test_not_sure_stays_out_for_thirty_days(owner, tmdb, monkeypatch):
    act(owner, "unsure", 1)
    later(monkeypatch, 29)
    assert 1 not in feed_ids(owner)
    monkeypatch.undo()
    _use(monkeypatch, tmdb)
    later(monkeypatch, 31)
    assert 1 in feed_ids(owner)
    assert [i["tmdb_id"] for i in listed(owner, "unsure")] == [1]   # still in its own list


def test_remove_clears_the_item(owner, tmdb):
    act(owner, "seen", 1, stars=5)
    item = listed(owner, "seen")[0]
    gone = act(owner, "remove", item_id=item["id"])["item"]
    assert gone["status"] is None and gone["stars"] is None
    assert listed(owner, "seen") == [] and 1 in feed_ids(owner)


def test_undo_puts_things_back_one_step_at_a_time(owner, tmdb):
    first = act(owner, "want", 1)
    second = act(owner, "seen", 1, stars=4)
    assert client.post("/shelf/undo", headers=owner, json={"action_id": first["action_id"]}).status_code == 409
    back = client.post("/shelf/undo", headers=owner, json={"action_id": second["action_id"]}).json()["item"]
    assert back["status"] == "want" and back["stars"] is None
    back = client.post("/shelf/undo", headers=owner, json={"action_id": first["action_id"]}).json()["item"]
    assert back["status"] is None and 1 in feed_ids(owner)
    assert client.post("/shelf/undo", headers=owner, json={"action_id": first["action_id"]}).status_code == 404


def test_undo_of_a_hide_forgets_that_it_counted(owner, tmdb):
    done = act(owner, "hide", 1)
    client.post("/shelf/undo", headers=owner, json={"action_id": done["action_id"]})
    assert act(owner, "hide", 1)["hidden_days"] == 30


def test_bad_actions_are_refused(owner, tmdb):
    for body in ({"action": "burn", "tmdb_id": 1}, {"action": "seen"}, {"action": "seen", "tmdb_id": -1},
                 {"action": "seen", "tmdb_id": 1, "stars": 9}, {"action": "seen", "tmdb_id": 10 ** 12}):
        assert client.post("/shelf/actions", headers=owner, json=body).status_code == 422, body
    assert client.post("/shelf/actions", headers=owner, json={"action": "seen", "tmdb_id": 999999}).status_code == 404
    assert client.get("/shelf/items?list=nope", headers=owner).status_code == 422


def test_spine_colours_are_saved_and_checked(owner, tmdb):
    item = act(owner, "seen", 1)["item"]
    resp = client.post("/shelf/colours", headers=owner, json={"colours": {str(item["id"]): "#A1b2C3", "99": "#000000"}})
    assert resp.json()["saved"] == 1 and listed(owner, "seen")[0]["spine_colour"] == "#a1b2c3"
    bad = client.post("/shelf/colours", headers=owner, json={"colours": {str(item["id"]): "red;}body{", "x": "#111111"}})
    assert bad.json()["saved"] == 0


# --- the stored details --------------------------------------------------------------------------


def exported(owner):
    return {i["title"]: i for i in client.get("/shelf/export", headers=owner).json()["items"]}


def test_saving_a_film_keeps_its_details_for_later_features(owner, tmdb):
    act(owner, "seen", 603)
    film = exported(owner)["The Matrix"]
    assert film["collection"] == {"id": 2344, "name": "The Matrix Collection"}
    assert film["genre_refs"] == [{"id": 878, "name": "Science Fiction"}] and film["genres"] == ["Science Fiction"]
    assert film["keywords"] == [{"id": 310, "name": "artificial intelligence"}]
    assert film["directors"] == [{"id": 9340, "name": "A Director"}]
    assert len(film["cast"]) == 10 and film["cast"][0] == {"id": 100, "name": "Actor 0"}
    assert film["production_companies"] == [{"id": 174, "name": "Warner Bros."}]
    assert film["release_date"] == "1999-05-01" and film["runtime"] == 101 and film["details_at"]
    assert film["poster_path"] == "/p603.jpg" and film["backdrop_path"] == "/b603.jpg"
    assert "keywords" in tmdb.detail_calls()[-1]
    act(owner, "want", 1)
    assert exported(owner)["Film 1"]["collection"] is None


def test_a_save_still_works_when_details_cannot_be_fetched_and_is_filled_in_later(owner, tmdb):
    feed_ids(owner)                       # the feed already holds the basic facts
    tmdb.fail_details = (500, {})
    assert act(owner, "seen", 1)["item"]["status"] == "seen"
    assert exported(owner)["Film 1"]["details_at"] is None
    assert client.get("/shelf/status", headers=owner).json()["details_missing"] == 1
    stopped = client.post("/shelf/enrich", headers=owner, json={}).json()
    assert stopped["filled"] == 0 and stopped["remaining"] == 1 and stopped["error"]
    tmdb.fail_details = None
    done = client.post("/shelf/enrich", headers=owner, json={"limit": 5}).json()
    assert done == {"filled": 1, "remaining": 0, "error": None, "retry_after": None}
    assert exported(owner)["Film 1"]["directors"] == [{"id": 9340, "name": "A Director"}]


def test_imported_films_get_details_too(owner, tmdb):
    upload(owner, full_export())
    run_import(owner)
    films = exported(owner)
    assert films["The Matrix"]["collection"]["id"] == 2344
    assert all(f["details_at"] and f["directors"] for f in films.values())


def test_a_hand_matched_film_gets_details(owner, tmdb):
    upload(owner, full_export())
    run_import(owner, limit=25)
    row = next(r for r in client.get("/shelf/import", headers=owner).json()["rows"] if r["name"] == "Alone")
    client.post(f"/shelf/import/rows/{row['id']}/match", headers=owner, json={"tmdb_id": 901})
    assert exported(owner)["Alone"]["runtime"] == 101


# --- the feed, search, details -------------------------------------------------------------------


def test_the_feed_looks_further_when_a_page_is_all_seen(owner, tmdb):
    for tmdb_id in range(1, 21):
        act(owner, "seen", tmdb_id)
    body = client.get("/shelf/feed", headers=owner).json()
    assert body["left_out"] >= 20 and len(body["movies"]) >= 10
    assert min(m["tmdb_id"] for m in body["movies"]) > 20
    rest = client.get("/shelf/feed", headers=owner, params={"page": body["next_page"]}).json()
    assert rest["next_page"] is None


def test_filters_reach_tmdb(owner, tmdb):
    ids = feed_ids(owner, genres="27", year_from=1990, year_to=2019, person=525, company=420,
                   provider="Netflix", region="AU")
    assert ids
    query = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(
        [u for u, _ in tmdb.calls if "/discover/" in u][-1]).query))
    assert query["with_genres"] == "27" and query["with_people"] == "525" and query["with_companies"] == "420"
    assert query["primary_release_date.gte"] == "1990-01-01" and query["primary_release_date.lte"] == "2019-12-31"
    assert query["with_watch_providers"] == "8" and query["watch_region"] == "AU"
    assert query["with_watch_monetization_types"] == "flatrate|free|ads" and query["include_adult"] == "false"


def test_a_service_missing_from_a_region_says_so(owner, tmdb):
    body = client.get("/shelf/feed", headers=owner, params={"provider": "Stan", "region": "US"}).json()
    assert body["movies"] == [] and "not listed" in body["notice"]
    assert client.get("/shelf/feed", headers=owner, params={"region": "GB"}).status_code == 422
    assert client.get("/shelf/feed", headers=owner, params={"genres": "27;drop"}).status_code == 422
    assert client.get("/shelf/feed", headers=owner, params={"sort": "nope"}).status_code == 422


def test_search_shows_what_is_already_on_the_shelf(owner, tmdb):
    act(owner, "seen", 603)
    movies = client.get("/shelf/search?q=matrix", headers=owner).json()["movies"]
    assert movies[0]["title"] == "The Matrix" and movies[0]["item"]["status"] == "seen"


def test_details_give_both_regions_and_drop_odd_links(owner, tmdb):
    body = client.get("/shelf/movie/603", headers=owner).json()
    movie = body["movie"]
    assert body["item"] is None and movie["directors"] == ["A Director"] and movie["runtime"] == 101
    assert movie["availability"]["US"]["stream"] == ["Netflix"] and movie["availability"]["US"]["rent"] == ["Apple TV"]
    assert movie["availability"]["AU"]["stream"] == ["Stan"] and movie["availability"]["AU"]["link"] is None
    assert client.get("/shelf/movie/424242", headers=owner).status_code == 404


def test_saved_filters(owner):
    spec = {"name": "90s scares", "filters": {"genres": [27], "year_from": 1990, "year_to": 1999}}
    made = client.post("/shelf/filters", headers=owner, json=spec)
    assert made.status_code == 200 and made.json()["filters"]["genres"] == [27]
    spec["filters"]["year_to"] = 2001
    client.post("/shelf/filters", headers=owner, json=spec)
    saved = client.get("/shelf/filters", headers=owner).json()["saved"]
    assert len(saved) == 1 and saved[0]["filters"]["year_to"] == 2001
    assert client.delete(f"/shelf/filters/{saved[0]['id']}", headers=owner).json()["deleted"] is True
    assert client.delete(f"/shelf/filters/{saved[0]['id']}", headers=owner).status_code == 404
    assert client.post("/shelf/filters", headers=owner, json={"name": "  ", "filters": {}}).status_code == 422


# --- Letterboxd import ---------------------------------------------------------------------------

WATCHED = ('Date,Name,Year,Letterboxd URI\n'
           '2023-03-04,The Matrix,1999,https://boxd.it/m\n'
           '2023-05-06,Film 1,2001,https://boxd.it/1\n'
           '2023-05-07,"No, Such Film",1950,https://boxd.it/n\n'
           '2023-05-08,Alone,2020,https://boxd.it/al\n')
RATINGS = ('Date,Name,Year,Letterboxd URI,Rating\n'
           '2023-06-01,The Matrix,1999,https://boxd.it/m,4.5\n')
WATCHLIST = ('Date,Name,Year,Letterboxd URI\n'
             '2024-01-01,Film 2,2002,https://boxd.it/2\n'
             '2024-01-02,Amelie and Friends,2001,https://boxd.it/am\n')


def export_zip(**files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()


def full_export():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("watched.csv", "\ufeff" + WATCHED.replace("\n", "\r\n"))
        archive.writestr("ratings.csv", RATINGS)
        archive.writestr("watchlist.csv", WATCHLIST)
        archive.writestr("diary.csv", "Date,Name,Year\n")
        archive.writestr("deleted/watched.csv", "Date,Name,Year,Letterboxd URI\n2020-01-01,Film 9,2009,https://boxd.it/9\n")
        archive.writestr("orphaned/watchlist.csv", "Date,Name,Year,Letterboxd URI\n2020-01-01,Film 8,2008,https://boxd.it/8\n")
    return buffer.getvalue()


def upload(owner, data, filename="letterboxd-export.zip"):
    return client.post("/shelf/import/letterboxd", headers=owner, params={"filename": filename}, content=data)


def run_import(owner, limit=2):
    for _ in range(40):
        body = client.post("/shelf/import/step", headers=owner, json={"limit": limit}).json()
        if not body["pending"] or body["error"]:
            return body
    raise AssertionError("never finished")


def test_importing_the_zip(owner, tmdb):
    body = upload(owner, full_export()).json()
    assert body["added"] == 6 and body["pending"] == 6 and sorted(body["files"]) == ["ratings", "watched", "watchlist"]
    done = run_import(owner)
    assert done["done"] == 4 and done["unmatched"] == 2
    seen = {i["title"]: i for i in listed(owner, "seen")}
    assert set(seen) == {"The Matrix", "Film 1"} and seen["The Matrix"]["stars"] == 4.5
    assert seen["The Matrix"]["status_at"].startswith("2023-03-04")
    assert sorted(i["title"] for i in listed(owner, "want")) == ["Amélie & Friends", "Film 2"]
    unmatched = client.get("/shelf/import", headers=owner).json()["rows"]
    assert {r["name"] for r in unmatched} == {"Alone", "No, Such Film"}
    assert "More than one" in next(r for r in unmatched if r["name"] == "Alone")["note"]


def test_importing_twice_changes_nothing_and_does_not_bring_back_removed_films(owner, tmdb):
    upload(owner, full_export())
    run_import(owner)
    film = next(i for i in listed(owner, "seen") if i["title"] == "Film 1")
    act(owner, "remove", item_id=film["id"])
    matrix = next(i for i in listed(owner, "seen") if i["title"] == "The Matrix")
    client.patch(f"/shelf/items/{matrix['id']}", headers=owner, json={"stars": 2})
    again = upload(owner, full_export()).json()
    assert again["added"] == 0 and again["updated"] == 0 and again["pending"] == 0
    assert [i["title"] for i in listed(owner, "seen")] == ["The Matrix"]
    assert listed(owner, "seen")[0]["stars"] == 2
    db = SessionLocal()
    assert db.query(ShelfImportRow).count() == 6 and db.query(ShelfItem).count() == 4
    db.close()


def test_a_newer_export_moves_a_watched_film_off_the_watchlist(owner, tmdb):
    upload(owner, WATCHLIST.encode(), "watchlist.csv")
    run_import(owner)
    assert "Film 2" in [i["title"] for i in listed(owner, "want")]
    calls = len(tmdb.calls)
    body = upload(owner, b"Date,Name,Year,Letterboxd URI,Rating\n2024-02-02,Film 2,2002,https://boxd.it/2,3\n",
                  "ratings.csv").json()
    assert body["updated"] == 1
    run_import(owner)
    assert [i["title"] for i in listed(owner, "seen")] == ["Film 2"] and listed(owner, "seen")[0]["stars"] == 3
    assert len(tmdb.calls) == calls                                  # already matched: no new search


def test_the_import_resumes_after_a_rate_limit(owner, tmdb):
    upload(owner, full_export())
    client.post("/shelf/import/step", headers=owner, json={"limit": 1})
    shelf_tmdb.clear_cache()
    tmdb.fail = (429, {"retry-after": "3"})
    stopped = client.post("/shelf/import/step", headers=owner, json={"limit": 5}).json()
    assert stopped["retry_after"] == 3 and stopped["pending"] == 5 and stopped["done"] == 1
    tmdb.fail = None
    shelf_tmdb.clear_cache()
    assert run_import(owner, limit=25)["pending"] == 0


def test_unmatched_rows_can_be_fixed_or_skipped(owner, tmdb):
    upload(owner, full_export())
    run_import(owner, limit=25)
    rows = {r["name"]: r for r in client.get("/shelf/import", headers=owner).json()["rows"]}
    fixed = client.post(f"/shelf/import/rows/{rows['Alone']['id']}/match", headers=owner, json={"tmdb_id": 901})
    assert fixed.status_code == 200 and fixed.json()["item"]["status"] == "seen" and fixed.json()["unmatched"] == 1
    skipped = client.post(f"/shelf/import/rows/{rows['No, Such Film']['id']}/skip", headers=owner).json()
    assert skipped == {"pending": 0, "done": 5, "unmatched": 0, "skipped": 1}
    assert upload(owner, full_export()).json()["pending"] == 0
    assert client.post("/shelf/import/rows/999999/skip", headers=owner).status_code == 404


@pytest.mark.parametrize("data,filename,words", [
    (b"not a csv at all", "notes.txt", "Upload the export zip"),
    (b"a,b\n1,2\n", "watched.csv", "no Name and Year"),
    (b"PK\x03\x04 broken", "export.zip", "could not be opened"),
    (export_zip(**{"diary.csv": "Date,Name,Year\n"}), "export.zip", "No watched.csv"),
    (export_zip(**{"watched.csv": "x" * 5_000_001}), "export.zip", "too big"),
], ids=["wrong-name", "wrong-columns", "broken-zip", "no-lists", "zip-bomb"])
def test_bad_uploads_are_explained(owner, data, filename, words):
    resp = upload(owner, data, filename)
    assert resp.status_code == 422 and words in resp.json()["detail"]


def test_two_thousand_films_upload_at_once(owner):
    lines = ["Date,Name,Year,Letterboxd URI"] + [f"2024-01-01,Movie {i},1990,https://boxd.it/x{i}" for i in range(2000)]
    body = upload(owner, "\n".join(lines).encode(), "watched.csv").json()
    assert body["added"] == 2000 and body["pending"] == 2000


# --- export --------------------------------------------------------------------------------------


def test_export_holds_everything(owner, tmdb):
    act(owner, "seen", 1, stars=4)
    act(owner, "hide", 2)
    client.post("/shelf/filters", headers=owner, json={"name": "f", "filters": {"genres": [35]}})
    upload(owner, WATCHLIST.encode(), "watchlist.csv")
    resp = client.get("/shelf/export", headers=owner)
    assert "movie-shelf.json" in resp.headers["content-disposition"]
    body = resp.json()
    assert {i["source_id"] for i in body["items"]} == {"1", "2"} and body["items"][0]["media_type"] == "movie"
    assert body["saved_filters"][0]["name"] == "f" and len(body["import_rows"]) == 2
