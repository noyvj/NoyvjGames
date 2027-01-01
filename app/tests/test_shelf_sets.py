"""The movie shelf's collections, spine art and suggestions. TMDB is a fake in this file; nothing ever
reaches the network. That every route is owner-only is checked in test_shelf.py, which walks all of them."""

import json
import urllib.parse
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

import shelf_library
import shelf_sets
import shelf_suggest
import shelf_tmdb
from database import SessionLocal
from main import app
from shelf_models import ShelfAction, ShelfArt, ShelfFilter, ShelfImportRow, ShelfItem, ShelfSet, ShelfSetBlocks

client = TestClient(app)
GENRES = {27: "Horror", 35: "Comedy", 878: "Science Fiction", 99: "Documentary"}


def film(tmdb_id, title, date, genres=(878,), collection=None, votes=1000, average=7.0, **extra):
    return dict({"id": tmdb_id, "title": title, "release_date": date, "genre_ids": list(genres),
                 "poster_path": f"/p{tmdb_id}.jpg", "backdrop_path": f"/b{tmdb_id}.jpg", "overview": f"About {title}.",
                 "vote_count": votes, "vote_average": average, "popularity": votes, "adult": False,
                 "collection": collection}, **extra)


class FakeTmdb:
    def __init__(self):
        films = [
            film(11, "Saga One", "2001-01-01", collection=7), film(12, "Saga Two", "2003-01-01", collection=7),
            film(13, "Saga Three", "2005-01-01", collection=7), film(14, "Saga Four", "2099-01-01", collection=7),
            film(15, "Saga Unannounced", "", collection=7),
            film(21, "Pair One", "1990-01-01", collection=8), film(22, "Pair Two", "1992-01-01", collection=8),
            film(31, "Lonely One", "2010-01-01", collection=9),
            film(41, "Hero Begins", "2008-05-01"), film(42, "Hero Returns", "2010-05-01"),
            film(43, "Heroes Unite", "2012-05-01"),
            film(44, "Making the Heroes", "2012-06-01", genres=(99,)),
            film(61, "Recommended Ghost", "2015-01-01", genres=(27,)), film(62, "Also Liked", "2016-01-01"),
            film(63, "Director Work", "2017-01-01"), film(64, "Popular Thing", "2018-01-01", genres=(35,)),
            film(65, "Not Out Yet", "2099-06-01"),
        ]
        self.films = {f["id"]: f for f in films}
        self.collections = {7: "The Saga Collection", 8: "The Pair Collection", 9: "Lonely Collection"}
        self.universe = [41, 42, 43, 44]          # TMDB may tag a documentary; the rule leaves it out
        self.dc = []                              # what discover finds for the DC and outside-the-MCU rules
        self.marvel_other = []
        self.recommendations = {11: [61, 62, 12, 65], 41: [62]}
        self.directed = {500: [63, 11]}
        self.streams = {61: ["Netflix"], 62: ["Stan"], 63: ["Netflix"], 12: ["Netflix"], 64: ["Netflix"]}
        self.calls = []
        self.fail = None          # (status, headers) for everything
        self.fail_paths = ()      # path prefixes answered with a 500

    def __call__(self, url, headers):
        parsed = urllib.parse.urlparse(url)
        path, query = parsed.path[2:], dict(urllib.parse.parse_qsl(parsed.query))
        self.calls.append((path, query))
        if self.fail:
            return self.fail[0], self.fail[1], b""
        if path.startswith(self.fail_paths or ("-",)):
            return 500, {}, b""
        body = self.answer(path, query)
        return (200, {}, json.dumps(body).encode()) if body is not None else (404, {}, b"")

    def paths(self):
        return [p for p, _ in self.calls]

    def public(self, ids):
        return [{k: v for k, v in self.films[i].items() if k != "collection"} for i in ids]

    def answer(self, path, query):
        parts = path.strip("/").split("/")
        if path == "/genre/movie/list":
            return {"genres": [{"id": i, "name": n} for i, n in GENRES.items()]}
        if path == "/watch/providers/movie":
            return {"results": [{"provider_id": 8, "provider_name": "Netflix"}]}
        if parts[0] == "collection":
            number = int(parts[1])
            if number not in self.collections:
                return None
            return {"id": number, "name": self.collections[number], "backdrop_path": f"/c{number}.jpg",
                    "parts": self.public([i for i, f in self.films.items() if f["collection"] == number])}
        if path == "/discover/movie":
            if query.get("with_keywords") == "180547":
                return {"total_pages": 1, "results": self.public(self.universe)}
            companies = query.get("with_companies", "").split("|")
            if "429" in companies:
                return {"total_pages": 1, "results": self.public(self.dc)}
            if "7505" in companies:
                return {"total_pages": 1, "results": self.public(self.marvel_other)}
            ids = [64, 61] if not query.get("with_watch_providers") else [i for i in (64, 61)
                                                                        if "Netflix" in self.streams.get(i, [])]
            return {"total_pages": 1, "results": self.public(ids)}
        if parts[0] == "person":
            return {"crew": [dict(self.public([i])[0], job="Director") for i in self.directed.get(int(parts[1]), [])]
                    + [dict(self.public([64])[0], job="Producer")], "cast": []}
        if parts[0] == "movie":
            number = int(parts[1])
            if number not in self.films:
                return None
            tail = parts[2] if len(parts) > 2 else ""
            if tail == "recommendations":
                return {"results": self.public(self.recommendations.get(number, []))}
            if tail == "watch":
                return {"results": {"US": {"flatrate": [{"provider_name": n} for n in self.streams.get(number, [])]}}}
            if tail == "images":
                return {"logos": [{"file_path": f"/logo{number}.svg", "iso_639_1": "en", "vote_average": 9},
                                  {"file_path": f"/logo{number}.png", "iso_639_1": "en", "vote_average": 5}],
                        "backdrops": [{"file_path": f"/words{number}.jpg", "iso_639_1": "en", "vote_average": 9},
                                      {"file_path": f"/still{number}.jpg", "iso_639_1": None, "vote_average": 1},
                                      {"file_path": "https://evil.example/x.jpg", "iso_639_1": None}],
                        "posters": [{"file_path": f"/poster{number}.jpg", "iso_639_1": "en"}]}
            f = self.films[number]
            return dict(
                self.public([number])[0], genres=[{"id": g, "name": GENRES[g]} for g in f["genre_ids"]], runtime=100,
                belongs_to_collection={"id": f["collection"], "name": self.collections[f["collection"]]}
                if f["collection"] else None,
                production_companies=[], keywords={"keywords": [{"id": 310, "name": "space station"},
                                                                {"id": 1, "name": "sequel"}]},
                credits={"crew": [{"id": 500, "job": "Director", "name": "Dana Director"}],
                         "cast": [{"id": 600, "name": "Alex Actor"}]})
        return None


@pytest.fixture(autouse=True)
def _empty_shelf(monkeypatch):
    def no_network(url, headers):
        raise AssertionError("a test reached for TMDB without the fake")

    monkeypatch.delenv("TMDB_API_KEY", raising=False)
    monkeypatch.setattr(shelf_tmdb, "transport", no_network)
    shelf_tmdb.clear_cache()
    db = SessionLocal()
    for model in (ShelfAction, ShelfImportRow, ShelfFilter, ShelfItem, ShelfSet, ShelfSetBlocks, ShelfArt):
        db.query(model).delete()
    db.commit()
    db.close()


@pytest.fixture
def tmdb(monkeypatch):
    fake = FakeTmdb()
    monkeypatch.setattr(shelf_tmdb, "transport", fake)
    monkeypatch.setenv("TMDB_API_KEY", "0123456789abcdef0123456789abcdef")
    shelf_tmdb.clear_cache()
    yield fake
    shelf_tmdb.clear_cache()


@pytest.fixture
def owner():
    resp = client.post("/auth/signup", json={"username": "noyvj", "password": "hunter22"})
    if resp.status_code == 409:
        resp = client.post("/auth/login", json={"username": "noyvj", "password": "hunter22"})
    return {"Authorization": f"Bearer {resp.json()['bearer_token']}"}


def act(owner, action, tmdb_id, **extra):
    resp = client.post("/shelf/actions", headers=owner, json=dict(action=action, tmdb_id=tmdb_id, **extra))
    assert resp.status_code == 200, resp.text
    return resp.json()


def get(owner, path, code=200, **params):
    resp = client.get("/shelf" + path, headers=owner, params=params)
    assert resp.status_code == code, resp.text
    return resp.json()


def send(owner, method, path, body, code=200):
    resp = client.request(method, "/shelf" + path, headers=owner, json=body)
    assert resp.status_code == code, resp.text
    return resp.json()


def refresh(owner):
    for _ in range(20):
        out = send(owner, "POST", "/sets/refresh", {"limit": 2})
        if not out["pending"]:
            return out
    raise AssertionError("the sets never finished")


def items(owner, name):
    return get(owner, "/items", list=name)["items"]


def later(monkeypatch, days):
    real = shelf_library.utcnow
    monkeypatch.setattr(shelf_library, "utcnow", lambda: real() + timedelta(days=days))


# --- finish this collection ----------------------------------------------------------------------


def test_nothing_seen_means_nothing_to_finish(owner, tmdb):
    act(owner, "want", 11)
    body = get(owner, "/sets")
    assert body == {"sets": [], "complete": [], "empty": [], "pending": 0, "details_missing": 0}


def test_sets_count_released_films_closest_to_complete_first(owner, tmdb):
    for tmdb_id in (11, 21, 22, 31, 41, 42):
        act(owner, "seen", tmdb_id)
    before = get(owner, "/sets")
    assert before["sets"] == [] and before["pending"] == 6          # three series and the three universes
    refresh(owner)
    body = get(owner, "/sets")
    assert [(s["name"], s["seen"], s["total"]) for s in body["sets"]] == [
        ("Marvel Cinematic Universe", 2, 3), ("The Saga Collection", 1, 3)]
    saga = body["sets"][1]
    assert [f["tmdb_id"] for f in saga["films"]][:1] == [11] and len(saga["films"]) == saga["total"]
    assert saga["upcoming"] == 2                                    # the unreleased two do not count
    assert [f["title"] for f in saga["missing"]] == ["Saga Two", "Saga Three"]
    assert [s["name"] for s in body["complete"]] == ["The Pair Collection"]     # a set of one is not listed
    assert body["pending"] == 0


def test_the_universe_is_a_rule_that_keeps_shorts_and_documentaries_out(owner, tmdb):
    act(owner, "seen", 41)
    refresh(owner)
    query = next(q for p, q in tmdb.calls if p == "/discover/movie")
    assert query["with_keywords"] == "180547" and query["with_companies"] == "420"
    assert query["with_runtime.gte"] == "60" and query["without_genres"] == "99,10770"
    assert query["include_video"] == "false" and query["primary_release_date.lte"]


def test_sets_are_stored_and_asked_for_again_after_a_week(owner, tmdb, monkeypatch):
    act(owner, "seen", 11)
    refresh(owner)
    shelf_tmdb.clear_cache()
    del tmdb.calls[:]
    assert send(owner, "POST", "/sets/refresh", {"limit": 10}) == {
        "fetched": 0, "pending": 0, "error": None, "retry_after": None}
    get(owner, "/sets")
    assert tmdb.calls == []
    later(monkeypatch, 8)
    assert get(owner, "/sets")["pending"] == 4                       # the Saga and the three universes
    assert refresh(owner)["pending"] == 0


def test_a_rate_limit_stops_the_refresh_and_it_carries_on_later(owner, tmdb):
    act(owner, "seen", 11)
    act(owner, "seen", 21)
    shelf_tmdb.clear_cache()
    tmdb.fail = (429, {"retry-after": "4"})
    out = send(owner, "POST", "/sets/refresh", {"limit": 10})
    assert out["retry_after"] == 4 and out["pending"] == 5 and out["fetched"] == 0
    tmdb.fail = None
    shelf_tmdb.clear_cache()
    assert refresh(owner)["pending"] == 0


def test_without_a_key_the_stored_list_still_reads(owner, tmdb, monkeypatch):
    act(owner, "seen", 11)
    refresh(owner)
    monkeypatch.delenv("TMDB_API_KEY")
    assert "The Saga Collection" in [x["name"] for x in get(owner, "/sets")["sets"]]
    assert "TMDB_API_KEY" in send(owner, "POST", "/sets/refresh", {"limit": 1}, code=503)["detail"]
    assert get(owner, "/sets/collection-7")["total"] == 3


def test_all_missing_films_to_watch_or_seen_and_undone(owner, tmdb):
    act(owner, "seen", 11)
    refresh(owner)
    one = send(owner, "POST", "/sets/collection-7/add", {"action": "want", "tmdb_ids": [12, 999]})
    assert one["changed"] == 1 and [i["title"] for i in items(owner, "want")] == ["Saga Two"]
    rest = send(owner, "POST", "/sets/collection-7/add", {"action": "want"})
    assert rest["changed"] == 1                                      # not Saga Two again, not the unreleased
    saga = next(x for x in get(owner, "/sets")["sets"] if x["key"] == "collection-7")
    assert [f["status"] for f in saga["missing"]] == ["want", "want"]
    seen = send(owner, "POST", "/sets/collection-7/add", {"action": "seen"})
    assert seen["changed"] == 2 and len(items(owner, "seen")) == 3
    assert send(owner, "POST", "/undo-many", {"action_ids": seen["action_ids"]}) == {"undone": 2}
    assert len(items(owner, "seen")) == 1 and len(items(owner, "want")) == 2
    assert send(owner, "POST", "/undo-many", {"action_ids": [10 ** 12, -1, 0]}) == {"undone": 0}
    send(owner, "POST", "/sets/collection-7/add", {"action": "hide"}, code=422)
    send(owner, "POST", "/sets/collection-999/add", {"action": "want"}, code=404)


# --- a set's shelf and its spine art --------------------------------------------------------------


def test_a_set_shelf_is_in_release_order_with_gaps_for_the_unseen(owner, tmdb):
    act(owner, "seen", 12, stars=4)
    body = get(owner, "/sets/collection-7")                          # fetched on first opening
    assert body["name"] == "The Saga Collection" and (body["seen"], body["total"], body["upcoming"]) == (1, 3, 2)
    assert [s["media_type"] for s in body["shelves"]] == ["movie"]
    films = body["shelves"][0]["films"]
    assert [(f["title"], f["seen"]) for f in films] == [("Saga One", False), ("Saga Two", True), ("Saga Three", False)]
    assert films[1]["item"]["stars"] == 4 and films[0]["item"] is None
    assert films[1]["art"]["top_path"] == "/p12.jpg" and films[1]["art"]["logo_path"] is None
    assert body["mural"]["path"] == "/b12.jpg" and "/b11.jpg" in body["mural"]["choices"]     # a seen film's
    assert body["art_pending"] == 1

    del tmdb.calls[:]
    assert send(owner, "POST", "/sets/collection-7/images", {"limit": 5})["fetched"] == 1
    assert [p for p in tmdb.paths() if p.endswith("/images")] == ["/movie/12/images"]     # seen films only
    body = get(owner, "/sets/collection-7")
    assert body["shelves"][0]["films"][1]["art"]["logo_path"] == "/logo12.png"             # png before svg
    assert body["art_pending"] == 0 and "/still12.jpg" in body["mural"]["choices"]
    assert not any("evil" in c for c in body["mural"]["choices"])


def test_the_owner_swaps_and_moves_the_pictures_and_it_is_kept(owner, tmdb, monkeypatch):
    act(owner, "seen", 11)
    choices = get(owner, "/art/11")
    assert choices["images"]["stills"] == ["/still11.jpg", "/words11.jpg"] and choices["poster_path"] == "/p11.jpg"
    saved = send(owner, "PUT", "/art/11", {"top_path": "/still11.jpg", "top_x": 30, "top_y": 70, "top_zoom": 2,
                                           "logo": "none"})["art"]
    assert saved["top_path"] == "/still11.jpg" and (saved["top_x"], saved["top_zoom"]) == (30, 2)
    assert saved["logo_path"] is None and saved["chosen_logo"] == "none"
    assert send(owner, "PUT", "/sets/collection-7/mural", {"mural_path": "/still11.jpg", "mural_y": 20})
    later(monkeypatch, 8)                                             # a refresh keeps the choices
    refresh(owner)
    body = get(owner, "/sets/collection-7")
    assert body["mural"]["path"] == "/still11.jpg" and body["mural"]["y"] == 20
    assert body["shelves"][0]["films"][0]["art"]["top_path"] == "/still11.jpg"
    export = get(owner, "/export")
    assert export["spine_art"][0]["tmdb_id"] == 11 and export["set_murals"][0]["key"] == "collection-7"
    back = send(owner, "PUT", "/art/11", {})["art"]                   # nothing sent = the defaults again
    assert back["top_path"] == "/p11.jpg" and back["logo_path"] == "/logo11.png"


@pytest.mark.parametrize("body", [
    {"top_path": "https://evil.example/a.jpg"}, {"top_path": "javascript:alert(1)"}, {"logo": "//x/y.png"},
    {"top_x": 10}, {"top_x": 10, "top_y": 200, "top_zoom": 2}, {"top_x": 1, "top_y": 1, "top_zoom": 9},
])
def test_bad_art_is_refused(owner, tmdb, body):
    send(owner, "PUT", "/art/11", body, code=422)
    send(owner, "PUT", "/sets/collection-7/mural", {"mural_path": "http://evil.example/a.jpg"}, code=422)


def test_unknown_sets(owner, tmdb):
    get(owner, "/sets/collection-999", code=404)
    get(owner, "/sets/universe-nope", code=404)
    get(owner, "/sets/anything", code=404)


# --- suggestions ---------------------------------------------------------------------------------


def suggestions(owner, **params):
    return get(owner, "/suggestions", **params)


def test_suggestions_say_why_and_leave_out_what_is_known(owner, tmdb):
    act(owner, "seen", 11, stars=5)
    refresh(owner)
    act(owner, "hide", 64)
    act(owner, "want", 13)
    body = suggestions(owner)
    titles = [s["title"] for s in body["suggestions"]]
    for wanted in ("Saga Two", "Recommended Ghost", "Also Liked", "Director Work"):
        assert wanted in titles
    for left_out in ("Saga One", "Saga Three", "Popular Thing", "Not Out Yet", "Saga Four"):
        assert left_out not in titles
    why = {s["title"]: s["why"] for s in body["suggestions"]}
    assert why["Saga Two"][0] == "Next in The Saga Collection: you have seen 1 of 3"
    assert "Because you gave Saga One 5 stars" in why["Recommended Ghost"]
    assert why["Director Work"] == ["Directed by Dana Director, who made Saga One (5 stars)"]
    assert all(s["why"] for s in body["suggestions"])
    assert body["seen"] == 1 and "so these are rough" in body["note"]
    act(owner, "unsure", 62)
    assert "Also Liked" not in [s["title"] for s in suggestions(owner)["suggestions"]]


def test_a_disliked_film_is_not_a_reason(owner, tmdb):
    act(owner, "seen", 11, stars=1)
    body = suggestions(owner)
    assert "/movie/11/recommendations" not in tmdb.paths()
    assert not any("Saga One" in w for s in body["suggestions"] for w in s["why"])


def test_only_on_my_service(owner, tmdb):
    act(owner, "seen", 11, stars=5)
    refresh(owner)
    body = suggestions(owner, provider="Netflix", region="US")
    titles = {s["title"] for s in body["suggestions"]}
    assert {"Saga Two", "Recommended Ghost", "Director Work"} <= titles
    assert "Also Liked" not in titles and "Saga Three" not in titles   # one is on Stan, one nowhere
    assert any(q.get("with_watch_providers") == "8" and q.get("watch_region") == "US" for _, q in tmdb.calls)
    nothing = suggestions(owner, provider="Stan", region="US")
    assert nothing["suggestions"] == [] and "not listed" in nothing["note"]
    get(owner, "/suggestions", code=422, region="FR")


def test_with_nothing_seen_there_are_still_suggestions(owner, tmdb):
    body = suggestions(owner)
    assert [s["title"] for s in body["suggestions"]] and "Nothing is marked seen" in body["note"]
    assert {w for s in body["suggestions"] for w in s["why"]} <= {"Popular right now", "Highly rated by many people"}
    assert len(tmdb.calls) <= 5


def test_suggestions_are_cached_and_survive_a_failing_source(owner, tmdb):
    act(owner, "seen", 11, stars=5)
    shelf_tmdb.clear_cache()
    del tmdb.calls[:]
    suggestions(owner)
    assert 0 < len(tmdb.calls) <= 25
    count = len(tmdb.calls)
    suggestions(owner)
    assert len(tmdb.calls) == count
    shelf_tmdb.clear_cache()
    tmdb.fail_paths = ("/person/",)
    body = suggestions(owner)
    assert body["notice"] and "Recommended Ghost" in [s["title"] for s in body["suggestions"]]


def test_suggestions_without_tmdb(owner, tmdb, monkeypatch):
    tmdb.fail = (500, {})
    assert "error" in get(owner, "/suggestions", code=502)["detail"]
    monkeypatch.delenv("TMDB_API_KEY")
    get(owner, "/suggestions", code=503)


def test_taste_weighs_stars_and_skips_dull_keywords():
    assert shelf_suggest.weight(5) > shelf_suggest.weight(None) > shelf_suggest.weight(3) > 0 > shelf_suggest.weight(1)
    item = ShelfItem(title="X", stars=5, keywords_json='[{"id": 1, "name": "sequel"}, {"id": 2, "name": "heist"}]',
                     genres_json="not json", directors_json=None, cast_json=None)
    assert list(shelf_suggest.taste([item])["keywords"]) == [2]


def test_a_big_history_stays_modest(owner, tmdb):
    db = SessionLocal()
    for i in range(2000):
        db.add(ShelfItem(source_id=str(20_000 + i), title=f"Old {i:04d}", year=2000, status="seen", hide_count=0,
                         genres_json='[{"id": 878, "name": "Science Fiction"}]', stars=(i % 10) / 2 + 0.5,
                         collection_id=None, details_at=shelf_library.utcnow()))
    db.commit()
    db.close()
    del tmdb.calls[:]
    body = suggestions(owner)
    assert body["seen"] == 2000 and len(tmdb.calls) <= 25
    assert get(owner, "/sets")["pending"] == 3                       # the three universes, however long the history


def test_the_universe_is_listed_first_even_with_none_of_it_seen(owner, tmdb):
    act(owner, "seen", 11)                                        # one Saga film, nothing Marvel
    refresh(owner)
    sets = get(owner, "/sets")["sets"]
    assert sets[0]["key"] == "universe-mcu" and sets[0]["seen"] == 0
    assert [s["tag"] for s in sets] == [None, None]


# --- DC, and Marvel outside the MCU --------------------------------------------------------------


def known(tmdb, *entries):
    """Add films to the fake: (id, title, date) or (id, title, date, extras)."""
    for tmdb_id, title, date, *extra in entries:
        tmdb.films[tmdb_id] = film(tmdb_id, title, date, **(extra[0] if extra else {}))


def test_dc_and_outside_the_mcu_are_universes_after_the_mcu(owner, tmdb):
    known(tmdb, (268, "Night Bat", "1989-06-23"), (2661, "Old Bat", "1966-08-01"), (59, "Quiet Town", "2005-09-01"),
          (900, "New Caped One", "2020-01-01"), (901, "Cartoon Caped", "2020-02-01", {"genres": (16,)}),
          (293660, "Red Suit", "2016-02-11"), (36657, "Gifted", "2000-07-13"), (533535, "Team Up", "2024-07-25"),
          (902, "Another Mutant", "2019-01-01"))
    tmdb.dc = [59, 900, 901]                  # an imprint film, a new one the list does not name, a cartoon
    tmdb.marvel_other = [533535, 902]
    act(owner, "seen", 293660)
    refresh(owner)
    sets = {s["key"]: s for s in get(owner, "/sets")["sets"]}
    assert [s["key"] for s in get(owner, "/sets")["sets"]][:3] == ["universe-mcu", "universe-dc", "universe-marvel-other"]
    assert sets["universe-dc"]["name"] == "DC films"
    assert [f["tmdb_id"] for f in sets["universe-dc"]["films"]] == [2661, 268, 900]     # listed ones, then found
    assert sets["universe-marvel-other"]["name"] == "Marvel, outside the MCU"
    assert [f["tmdb_id"] for f in sets["universe-marvel-other"]["films"]] == [36657, 293660, 902]
    assert sets["universe-marvel-other"]["seen"] == 1 and sets["universe-marvel-other"]["tag"] is None


def test_the_new_rules_ask_for_cinema_releases_without_cartoons_or_the_mcu(owner, tmdb):
    act(owner, "seen", 11)
    refresh(owner)
    queries = [q for p, q in tmdb.calls if p == "/discover/movie"]
    dc = next(q for q in queries if q["with_companies"] == "429|128064|9993|184898")
    other = next(q for q in queries if q["with_companies"] == "7505|19551|11106|420")
    for query in (dc, other):
        assert query["with_release_type"] == "2|3" and query["region"] == "US"
        assert query["without_genres"] == "16,99,10770" and query["with_runtime.gte"] == "60"
        assert "with_keywords" not in query
    assert other["without_keywords"] == "180547" and "without_keywords" not in dc


def test_one_universe_at_a_time_and_a_dropped_id_does_not_empty_a_set(owner, tmdb):
    known(tmdb, (268, "Night Bat", "1989-06-23"), (364, "Night Bat Again", "1992-06-19"))
    act(owner, "seen", 11)
    out = send(owner, "POST", "/sets/refresh", {"limit": 10})
    assert out["fetched"] == 1 and out["pending"] == 3               # the MCU alone; DC, Marvel and the Saga wait
    refresh(owner)                                                   # every other listed id is unknown here
    dc = next(s for s in get(owner, "/sets")["sets"] if s["key"] == "universe-dc")
    assert [f["tmdb_id"] for f in dc["films"]] == [268, 364]


def test_series_tags_look_only_at_the_mcu_for_in_the_mcu(owner, tmdb):
    known(tmdb, (36657, "Gifted", "2000-07-13", {"collection": 70}), (36658, "Gifted Two", "2003-05-02", {"collection": 70}),
          (268, "Night Bat", "1989-06-23", {"collection": 71}), (364, "Night Bat Again", "1992-06-19", {"collection": 71}))
    tmdb.collections.update({70: "Mutant Collection", 71: "Bat Collection"})
    for tmdb_id in (41, 36657, 268):
        act(owner, "seen", tmdb_id)
    refresh(owner)
    tags = {s["name"]: s["tag"] for s in get(owner, "/sets")["sets"] if s["kind"] == "collection"}
    assert tags == {"Mutant Collection": "Marvel, not MCU", "Bat Collection": None}


def test_every_override_id_is_listed_once_and_sets_fit_a_bulk_add():
    from shelf_universes import UNIVERSES
    assert [u["key"] for u in UNIVERSES] == ["mcu", "dc", "marvel-other"]
    for rule in UNIVERSES:
        assert len(set(rule["include"])) == len(rule["include"]) and not set(rule["include"]) & set(rule["exclude"])
        assert len(rule["include"]) < shelf_sets.MAX_PARTS <= 150
    included = [i for u in UNIVERSES for i in u["include"]]
    assert len(set(included)) == len(included)                      # no film is in two universes by hand


def test_for_you_does_not_call_dc_or_the_rest_of_marvel_a_series(owner, tmdb):
    known(tmdb, (268, "Night Bat", "1989-06-23"), (364, "Night Bat Again", "1992-06-19"))
    act(owner, "seen", 268)
    refresh(owner)
    why = [line for film_ in get(owner, "/suggestions", region="US")["suggestions"] for line in film_["why"]]
    assert not [line for line in why if "DC films" in line or "outside the MCU" in line]


# --- a picture to every five (or ten) spines ------------------------------------------------------


def long_series(tmdb, count=13):
    """A series 700 of `count` films, ids 701 on."""
    tmdb.collections[700] = "The Long Collection"
    for n in range(1, count + 1):
        tmdb.films[700 + n] = film(700 + n, f"Long {n}", f"{1960 + n}-01-01", collection=700)


def blocks(body):
    return [b["path"] for b in body["mural"]["blocks"]]


def test_each_five_films_get_a_picture_of_their_own(owner, tmdb):
    long_series(tmdb)
    act(owner, "seen", 704)
    act(owner, "seen", 712)
    body = get(owner, "/sets/collection-700")
    mural = body["mural"]
    assert mural["block_size"] == 5 and len(mural["blocks"]) == 3            # 5, 5 and a short 3
    assert blocks(body) == ["/b704.jpg", "/b706.jpg", "/b712.jpg"]          # a seen film's, where there is one
    assert mural["blocks"][0]["own"] == [f"/b{n}.jpg" for n in range(701, 706)]
    assert (mural["path"], mural["y"], mural["chosen"]) == ("/b704.jpg", 50, None)
    assert "/c700.jpg" in mural["choices"]

    assert send(owner, "PUT", "/sets/collection-700/mural-size", {"block_size": 10}) == {"block_size": 10}
    body = get(owner, "/sets/collection-700")
    assert body["mural"]["block_size"] == 10 and blocks(body) == ["/b704.jpg", "/b712.jpg"]


def test_no_two_blocks_are_alike_even_when_films_share_pictures(owner, tmdb):
    long_series(tmdb)
    for n in range(701, 714):
        tmdb.films[n]["backdrop_path"] = "/same.jpg"
    act(owner, "seen", 701)
    body = get(owner, "/sets/collection-700")
    assert blocks(body) == ["/same.jpg", "/c700.jpg", "/same.jpg"]          # only two pictures exist
    send(owner, "PUT", "/sets/collection-700/mural", {"mural_path": "/c700.jpg"})
    assert blocks(get(owner, "/sets/collection-700"))[:2] == ["/c700.jpg", "/same.jpg"]   # not the chosen one again


def test_each_block_can_be_changed_and_put_back(owner, tmdb, monkeypatch):
    long_series(tmdb)
    act(owner, "seen", 701)
    path = "/sets/collection-700/mural"
    send(owner, "PUT", path, {"mural_path": "/b702.jpg", "mural_y": 10})            # the first, as before
    send(owner, "PUT", path, {"block": 1, "mural_path": "/b709.jpg", "mural_y": 90})
    send(owner, "PUT", path, {"block": 2, "mural_path": None, "mural_y": 30})       # only moved
    later(monkeypatch, 8)
    refresh(owner)
    mural = get(owner, "/sets/collection-700")["mural"]
    assert [(b["path"], b["y"], b["chosen"]) for b in mural["blocks"]] == [
        ("/b702.jpg", 10, "/b702.jpg"), ("/b709.jpg", 90, "/b709.jpg"), ("/b711.jpg", 30, None)]
    assert mural["path"] == "/b702.jpg" and mural["y"] == 10

    entry = get(owner, "/export")["set_murals"][0]
    assert entry["mural_path"] == "/b702.jpg" and entry["block_size"] == 5
    assert entry["blocks"]["5:1"] == {"path": "/b709.jpg", "y": 90}

    send(owner, "PUT", "/sets/collection-700/mural-size", {"block_size": 10})
    mural = get(owner, "/sets/collection-700")["mural"]
    assert [b["chosen"] for b in mural["blocks"]] == ["/b702.jpg", None]            # the first block keeps its
    send(owner, "PUT", "/sets/collection-700/mural-size", {"block_size": 5})
    send(owner, "PUT", path, {"block": 1})                                          # reset
    mural = get(owner, "/sets/collection-700")["mural"]
    assert [b["chosen"] for b in mural["blocks"]] == ["/b702.jpg", None, None]
    assert (mural["blocks"][1]["path"], mural["blocks"][1]["y"]) == ("/b706.jpg", 50)
    assert mural["blocks"][2]["y"] == 30


def test_a_picture_chosen_before_blocks_stays_on_the_first(owner, tmdb):
    long_series(tmdb)
    act(owner, "seen", 701)
    get(owner, "/sets/collection-700")
    db = SessionLocal()
    row = db.query(ShelfSet).filter(ShelfSet.key == "collection-700").one()
    row.mural_path, row.mural_y = "/old.jpg", 12
    db.commit()
    db.close()
    first = get(owner, "/sets/collection-700")["mural"]["blocks"][0]
    assert (first["path"], first["y"], first["chosen"]) == ("/old.jpg", 12, "/old.jpg")


def test_bad_block_choices_are_refused(owner, tmdb):
    long_series(tmdb)
    for size in (0, 7, "5", None):
        send(owner, "PUT", "/sets/collection-700/mural-size", {"block_size": size}, code=422)
    for block in (-1, 30, "1"):
        send(owner, "PUT", "/sets/collection-700/mural", {"block": block}, code=422)
    send(owner, "PUT", "/sets/collection-700/mural", {"block": 1, "mural_path": "http://evil.example/a.jpg"}, code=422)
    send(owner, "PUT", "/sets/collection-999/mural-size", {"block_size": 10}, code=404)
