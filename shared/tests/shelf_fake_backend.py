"""The real backend (app/) with a fake TMDB, for test_shelf_browser.py. Run as its own process so app/
modules never mix with the test session's imports. It reads one JSON request per line on stdin and writes
one JSON answer per line; the database is in memory, and nothing reaches the network."""

import base64
import json
import os
import sys
import urllib.parse
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["OWNER_SIGNUP_ALLOWED"] = "1"
if "--no-key" in sys.argv:
    os.environ.pop("TMDB_API_KEY", None)
else:
    os.environ["TMDB_API_KEY"] = "0123456789abcdef0123456789abcdef"
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))

from fastapi.testclient import TestClient  # noqa: E402

import shelf_tmdb  # noqa: E402
from database import SessionLocal  # noqa: E402
from main import app  # noqa: E402
from shelf_models import ShelfItem  # noqa: E402

GENRES = {27: "Horror", 35: "Comedy", 878: "Science Fiction"}
# The third title is hostile on purpose: it must appear as text and never run.
TITLES = ["The Long Night Shift", "Paper Lanterns", '<img src=x onerror="window.pwned=1">', "A Very Extraordinarily Long Film Title About The Sea And Everything Beneath It",
          "Harbour Lights", "Second Helpings", "The Quiet Orchard", "Moon Ferry"]
MOVIES = [{"id": 100 + i, "title": TITLES[i] if i < len(TITLES) else f"Film {i}", "release_date": f"{1980 + i % 40}-03-02",
           "genre_ids": [list(GENRES)[i % 3]], "poster_path": f"/poster{i}.png", "vote_count": 500 - i, "popularity": 500 - i,
           "overview": "A made-up film for testing. " * 6} for i in range(60)]


def answer(path, query):
    if path == "/genre/movie/list":
        return {"genres": [{"id": i, "name": n} for i, n in GENRES.items()]}
    if path == "/watch/providers/movie":
        return {"results": [{"provider_id": 8, "provider_name": "Netflix"}, {"provider_id": 21, "provider_name": "Stan"}]}
    if path == "/discover/movie":
        found = MOVIES
        if query.get("with_genres"):
            found = [m for m in found if int(query["with_genres"]) in m["genre_ids"]]
        page = int(query.get("page", 1))
        return {"total_pages": (len(found) + 19) // 20, "results": found[(page - 1) * 20:page * 20]}
    if path == "/search/movie":
        words = query["query"].casefold()
        found = [m for m in MOVIES if words in m["title"].casefold()]
        year = query.get("primary_release_year")
        return {"results": [m for m in found if not year or m["release_date"].startswith(year)][:20]}
    if path in ("/search/person", "/search/company"):
        return {"results": [{"id": 7, "name": "Robin Example", "known_for": [{"title": "Paper Lanterns"}]}]}
    if path.startswith("/movie/"):
        movie = next((m for m in MOVIES if str(m["id"]) == path.split("/")[2]), None)
        return movie and dict(
            movie, genres=[{"id": g, "name": GENRES[g]} for g in movie["genre_ids"]], runtime=97,
            credits={"crew": [{"id": 1, "job": "Director", "name": "Sam Director"}], "cast": [{"id": 2, "name": "Kit Actor"}]},
            keywords={"keywords": []},
            **{"watch/providers": {"results": {"US": {"flatrate": [{"provider_name": "Netflix"}]},
                                               "AU": {"flatrate": [{"provider_name": "Stan"}], "rent": [{"provider_name": "Apple TV"}]}}}})
    return None


def transport(url, headers):
    parsed = urllib.parse.urlparse(url)
    body = answer(parsed.path[2:], dict(urllib.parse.parse_qsl(parsed.query)))
    return (200, {}, json.dumps(body).encode()) if body is not None else (404, {}, b"")


def seed(count):
    db = SessionLocal()
    for i in range(count):
        db.add(ShelfItem(source_id=str(10_000 + i), title=f"Shelf film {i:04d}", year=1950 + i % 70, status="seen",
                         poster_path=f"/s{i}.png", genres_json="[]", hide_count=0, stars=(i % 11) / 2 or None,
                         details_at=__import__("shelf_library").utcnow()))
    db.commit()
    db.close()


def main():
    shelf_tmdb.transport = transport
    client = TestClient(app)
    tokens = {name: client.post("/auth/signup", json={"username": name, "password": "hunter22"}).json()["bearer_token"]
              for name in ("noyvj", "someoneelse")}
    print(json.dumps({"tokens": tokens}), flush=True)
    for line in sys.stdin:
        request = json.loads(line)
        if "seed" in request:
            seed(request["seed"])
            print("{}", flush=True)
            continue
        response = client.request(request["method"], request["path"], headers=request["headers"],
                                  content=base64.b64decode(request["body"]) if request["body"] else None)
        print(json.dumps({"status": response.status_code,
                          "type": response.headers.get("content-type", "application/json"),
                          "body": base64.b64encode(response.content).decode()}), flush=True)


if __name__ == "__main__":
    main()
