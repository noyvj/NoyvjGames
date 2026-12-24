"""RES-4: the owner-notes sync, tested against a stub HTTP server on 127.0.0.1 (nothing leaves the machine)."""

import datetime
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from resident import diary, wake
from resident import sync as sync_mod

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ADMIN = "adm-TOKEN-1234567890"
OWNER = "own-TOKEN-abcdefghij"


class Stub:
    """A tiny stand-in for /owner/notes/{key}: GET needs the admin token or the owner bearer, PUT only the owner bearer."""

    def __init__(self):
        self.notes = {}
        self.requests = []   # (method, path, headers dict, body text)
        self.fail = {}       # (method, key) -> status to answer with
        self.allow_admin_put = False
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(self, status, body):
                raw = json.dumps(body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def _handle(self, method):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length).decode("utf-8") if length else ""
                headers = dict((k.lower(), v) for k, v in self.headers.items())
                outer.requests.append((method, self.path, headers, body))
                key = self.path.rsplit("/", 1)[-1]
                forced = outer.fail.get((method, key))
                if forced:
                    return self._send(forced, {"detail": "forced"})
                is_owner = headers.get("authorization") == "Bearer " + OWNER
                is_admin = headers.get("x-admin-token") == ADMIN
                if method == "GET":
                    if not (is_owner or is_admin):
                        return self._send(401, {"detail": "Admin token required"})
                    return self._send(200, {"key": key, "value": outer.notes.get(key), "updated_at": None})
                if not (is_owner or (outer.allow_admin_put and is_admin)):
                    return self._send(401, {"detail": "Missing bearer token"})
                value = json.loads(body)["value"]
                if len(json.dumps(value, separators=(",", ":")).encode("utf-8")) > 1000000:
                    return self._send(413, {"detail": "Note too large"})
                outer.notes[key] = value
                return self._send(200, {"key": key, "updated_at": "now"})

            def do_GET(self):
                self._handle("GET")

            def do_PUT(self):
                self._handle("PUT")

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def puts(self):
        return [r for r in self.requests if r[0] == "PUT"]


@pytest.fixture
def stub():
    s = Stub()
    yield s
    s.close()


@pytest.fixture
def woken(tmp_path):
    """A state folder after one real fake wake."""
    wake.run_wake(str(tmp_path), fake=True, date="2026-12-23", seed=2)
    return str(tmp_path)


def run_sync(stub, state_dir, **kw):
    kw.setdefault("admin_token", ADMIN)
    kw.setdefault("owner_token", OWNER)
    kw.setdefault("machine", "mac-a")
    return sync_mod.sync_resident(state_dir, base_url=stub.url, **kw)


# ------------------------------------------------------------------------------------------------ happy path

def test_first_sync_writes_the_three_notes_with_the_right_shapes(stub, woken):
    res = run_sync(stub, woken)
    assert res.ok, res.line
    assert sorted(stub.notes) == ["resident-diary", "resident-dreams", "resident-requests", "resident-state", "resident-usage"]
    state = stub.notes["resident-state"]
    assert state["character"] == "ohm" and state["wish"] is None
    assert set(state["moods"]) == {"boredom", "curiosity", "attachment"}
    assert state["biases"]["favourite"]["game"] and len(state["memories"]) == 2
    entry = stub.notes["resident-diary"]["entries"][0]
    assert set(entry) >= {"id", "date", "text", "mood"} and set(entry["mood"]) == {"boredom", "curiosity", "attachment"}
    assert "Ohm" in json.dumps(stub.notes["resident-diary"]) or "tile" in entry["text"] or entry["text"]
    usage = stub.notes["resident-usage"]["records"]
    assert usage[0]["kind"] == "wake" and "calls" in usage[0] and "seconds" in usage[0]
    assert res.line.startswith("sync: ") and "\n" not in res.line


def test_requests_carry_the_tokens_and_a_browser_like_user_agent_and_no_token_in_the_url(stub, woken):
    run_sync(stub, woken)
    gets = [r for r in stub.requests if r[0] == "GET"]
    assert len(gets) == 5 and len(stub.puts()) == 5
    for method, path, headers, _body in stub.requests:
        assert path.startswith("/owner/notes/resident-")
        assert ADMIN not in path and OWNER not in path
        assert headers["user-agent"].startswith("Mozilla/5.0")
        assert headers["x-admin-token"] == ADMIN
        assert headers["authorization"] == "Bearer " + OWNER
    for _m, _p, headers, body in stub.puts():
        assert headers["content-type"] == "application/json"
        assert set(json.loads(body)) == {"value"}
        assert ADMIN not in body and OWNER not in body


def test_a_second_sync_with_nothing_new_writes_nothing(stub, woken):
    run_sync(stub, woken)
    before = len(stub.puts())
    res = run_sync(stub, woken)
    assert res.ok and res.wrote == 0 and len(stub.puts()) == before


def test_a_new_wake_updates_the_notes(stub, tmp_path):
    wake.run_wake(str(tmp_path), fake=True, date="2026-12-23", seed=2)
    run_sync(stub, str(tmp_path))
    wake.run_wake(str(tmp_path), fake=True, date="2026-12-24", seed=3)
    res = run_sync(stub, str(tmp_path))
    assert res.ok and res.wrote == 5
    assert len(stub.notes["resident-diary"]["entries"]) == 2
    assert len(stub.notes["resident-usage"]["records"]) == 2


def test_nothing_to_send_before_the_first_wake(stub, tmp_path):
    res = run_sync(stub, str(tmp_path))
    assert res.ok and "has not woken" in res.line and stub.requests == []


def test_the_local_files_are_never_changed_by_a_sync(stub, woken):
    names = sorted(os.listdir(woken))
    blobs = dict((n, open(os.path.join(woken, n), "rb").read()) for n in names)
    run_sync(stub, woken)
    assert sorted(os.listdir(woken)) == names
    assert all(open(os.path.join(woken, n), "rb").read() == b for n, b in blobs.items())


# ------------------------------------------------------------------------------------------------ merge

def test_a_second_machine_does_not_wipe_the_first(stub, tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    wake.run_wake(str(a), fake=True, date="2026-12-23", seed=2)
    run_sync(stub, str(a), machine="mac-a")
    wake.run_wake(str(b), fake=True, date="2026-12-24", seed=9)
    res = run_sync(stub, str(b), machine="mac-b")
    assert res.ok
    entries = stub.notes["resident-diary"]["entries"]
    assert sorted(e["machine"] for e in entries) == ["mac-a", "mac-b"]
    assert [e["date"] for e in entries] == sorted(e["date"] for e in entries)
    assert len(stub.notes["resident-usage"]["records"]) == 2
    memories = stub.notes["resident-state"]["memories"]
    assert len(memories) == 4 and len(set(m["id"] for m in memories)) == 4   # the same id on both machines is kept twice


def test_wishes_written_by_the_owner_page_survive_a_sync(stub, woken):
    run_sync(stub, woken)
    stub.notes["resident-state"]["wish"] = {"id": "w1", "text": "a second game", "status": "active"}
    stub.notes["resident-state"]["wishes"] = [{"id": "w0"}]
    wake.run_wake(woken, fake=True, date="2026-12-24", seed=4)
    run_sync(stub, woken)
    state = stub.notes["resident-state"]
    assert state["wish"]["id"] == "w1" and state["wishes"] == [{"id": "w0"}]


def test_merge_state_newer_updated_wins_the_scalars_and_a_tie_goes_to_this_machine():
    remote = {"updated": "2026-12-25T00:00:00+00:00", "moods": {"boredom": 0.9}, "memories": [], "history": {"sessions": 5}}
    local = {"updated": "2026-12-24T00:00:00+00:00", "moods": {"boredom": 0.1}, "memories": [], "history": {"sessions": 4}}
    assert sync_mod.merge_state(remote, local)["moods"]["boredom"] == 0.9
    local["updated"] = remote["updated"]
    assert sync_mod.merge_state(remote, local)["moods"]["boredom"] == 0.1
    assert sync_mod.merge_state(None, local)["moods"]["boredom"] == 0.1


def test_merge_memories_union_and_collision():
    a = [{"id": "m0001", "text": "x", "created": "2026-01-01"}]
    b = [{"id": "m0001", "text": "x", "created": "2026-01-01"}, {"id": "m0001", "text": "y", "created": "2026-01-02"}, {"junk": 1}]
    merged = sync_mod.merge_memories(b, a)
    assert [m["text"] for m in merged] == ["x", "y"]
    assert merged[0]["id"] == "m0001" and merged[1]["id"].startswith("m0001-")


def test_merge_diary_and_usage_are_unions_without_duplicates():
    e1 = {"id": "d-1", "date": "2026-12-23", "wake": 1, "text": "a"}
    e2 = {"id": "d-2", "date": "2026-12-22", "wake": 1, "text": "b"}
    merged = sync_mod.merge_diary({"entries": [e1, e2, "junk", {"id": 3}]}, {"entries": [e1]})
    assert [e["id"] for e in merged["entries"]] == ["d-2", "d-1"]
    r = {"kind": "wake", "at": "2026-12-23T01:00:00+00:00"}
    merged = sync_mod.merge_usage({"records": [r, 5]}, {"records": [dict(r), {"kind": "wake", "at": "2026-12-22T01:00:00+00:00"}]})
    assert [x["at"][:10] for x in merged["records"]] == ["2026-12-22", "2026-12-23"]


# ------------------------------------------------------------------------------------------------ size cap

def test_the_diary_note_is_capped_and_the_oldest_entries_go_first(stub, tmp_path):
    folder = str(tmp_path)
    newest = datetime.datetime(2026, 12, 23, 10, tzinfo=datetime.timezone.utc)   # a fixed day, so the order is known
    wake.run_wake(folder, fake=True, date="2026-12-23", seed=2, clock=lambda: newest)
    big = "x" * 3900
    with open(os.path.join(folder, diary.RECORDS_FILE), "a", encoding="utf-8") as handle:
        for i in range(400):
            rec = {"id": "d-%04d" % i, "date": "2025-01-%02d" % (1 + i % 28), "wake": 1, "text": "é" + big, "mood": None}
            handle.write(json.dumps(rec) + "\n")
    res = run_sync(stub, folder)
    assert res.ok, res.line
    sent = stub.puts()
    for _m, path, _h, body in sent:
        assert len(json.loads(body)["value"].__str__()) > 0
        assert len(json.dumps(json.loads(body)["value"], separators=(",", ":"))) <= sync_mod.NOTE_SIZE_CAP
    entries = stub.notes["resident-diary"]["entries"]
    assert 0 < len(entries) < 401
    assert entries[-1]["date"] == "2026-12-23"          # the newest wake is kept
    assert entries[0]["date"] >= "2025-01-01"
    assert sync_mod.NOTE_SIZE_CAP < 1000000


def test_each_entry_text_is_cut(stub, tmp_path):
    folder = str(tmp_path)
    wake.run_wake(folder, fake=True, date="2026-12-23", seed=2)
    with open(os.path.join(folder, diary.RECORDS_FILE), "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"id": "d-long", "date": "2026-12-22", "wake": 1, "text": "y" * 50000, "mood": None}) + "\n")
    run_sync(stub, folder)
    longest = max(len(e["text"]) for e in stub.notes["resident-diary"]["entries"])
    assert longest <= sync_mod.MAX_ENTRY_TEXT


def test_a_note_that_cannot_be_made_small_enough_is_reported_not_sent(stub, woken):
    res = run_sync(stub, woken, size_cap=50)
    assert not res.ok and "too big" in res.line and "\n" not in res.line
    assert stub.puts() == []


# ------------------------------------------------------------------------------------------------ failures (one line, never a crash)

def test_a_write_refused_for_the_admin_token_alone_says_what_is_needed(stub, woken):
    res = run_sync(stub, woken, owner_token="")
    assert not res.ok and "\n" not in res.line
    assert "owner" in res.line and "refused" in res.line
    assert ADMIN not in res.line
    assert len(stub.puts()) == 1   # it stops after the first refusal


def test_the_admin_token_alone_works_once_the_backend_allows_it(stub, woken):
    stub.allow_admin_put = True
    res = run_sync(stub, woken, owner_token="")
    assert res.ok and len(stub.notes) == 5


def test_a_wrong_token_is_reported_on_the_read(stub, woken):
    res = run_sync(stub, woken, admin_token="wrong-token-value", owner_token="")
    assert not res.ok and "refused the token" in res.line and "wrong-token-value" not in res.line
    assert stub.puts() == []     # a failed read never writes (so it cannot wipe the server copy)


def test_a_server_error_on_read_writes_nothing_and_is_one_line(stub, woken):
    stub.fail[("GET", "resident-state")] = 500
    res = run_sync(stub, woken)
    assert not res.ok and "resident-state" in res.line and "500" in res.line
    assert "resident-state" not in stub.notes
    assert "resident-diary" in stub.notes     # the other notes still went


def test_a_413_from_the_server_is_reported(stub, woken):
    stub.fail[("PUT", "resident-usage")] = 413
    res = run_sync(stub, woken)
    assert not res.ok and "413" in res.line and "\n" not in res.line


def test_an_unreachable_server_is_one_line(woken):
    s = Stub()
    url = s.url
    s.close()
    res = sync_mod.sync_resident(woken, base_url=url, admin_token=ADMIN, owner_token=OWNER)
    assert not res.ok and res.line.startswith("sync failed: could not reach the server") and "\n" not in res.line


def test_no_token_at_all_is_reported_and_nothing_is_sent(stub, woken):
    res = run_sync(stub, woken, admin_token="", owner_token="")
    assert not res.ok and "no token" in res.line and stub.requests == []


def test_a_plain_http_address_to_another_host_is_refused_so_a_token_never_travels_in_clear(woken):
    for base in ("http://example.com", "ftp://example.com", "example.com", "http://127.0.0.1.evil.test"):
        res = sync_mod.sync_resident(woken, base_url=base, admin_token=ADMIN, owner_token=OWNER)
        assert not res.ok and "https" in res.line, base
    sync_mod.check_base_url("https://noyvjgames.fastapicloud.dev")
    sync_mod.check_base_url("http://localhost:8000")


def test_the_default_base_url_is_the_live_backend_and_can_be_set():
    assert sync_mod.DEFAULT_BASE_URL == "https://noyvjgames.fastapicloud.dev"
    assert sync_mod.base_url_from(None, env={}) == sync_mod.DEFAULT_BASE_URL
    assert sync_mod.base_url_from(None, env={"NOYVJ_API_BASE": "http://127.0.0.1:9/"}) == "http://127.0.0.1:9"
    assert sync_mod.base_url_from("https://x.test/", env={"NOYVJ_API_BASE": "http://127.0.0.1:9"}) == "https://x.test"


def test_a_broken_local_file_is_reported_not_raised(stub, woken):
    os.remove(os.path.join(woken, "usage.jsonl"))
    with open(os.path.join(woken, "state.json"), "w") as handle:
        handle.write("{not json")
    res = run_sync(stub, woken)
    assert isinstance(res.line, str) and "\n" not in res.line


def test_tokens_load_from_the_environment_then_the_files(tmp_path):
    afile = tmp_path / "admin"
    afile.write_text("file-admin\n")
    (tmp_path / "owner-token").write_text("file-owner\n")
    assert sync_mod.load_tokens(str(tmp_path), env={}, admin_file=str(afile)) == ("file-admin", "file-owner")
    assert sync_mod.load_tokens(str(tmp_path), env={"NOYVJ_ADMIN_TOKEN": " e-a ", "NOYVJ_OWNER_TOKEN": "e-o"}, admin_file=str(afile)) == ("e-a", "e-o")
    assert sync_mod.load_tokens(str(tmp_path / "none"), env={}, admin_file=str(tmp_path / "missing")) == ("", "")


def test_the_scrub_hides_a_token_in_any_message():
    assert ADMIN not in sync_mod._scrub("failed with " + ADMIN, (ADMIN, ""))


# ------------------------------------------------------------------------------------------------ the --sync flag

def run_main(args, capsys):
    code = wake.main(args)
    out = capsys.readouterr()
    return code, out.out, out.err


def test_wake_without_sync_makes_no_network_call_and_loads_no_sync_module(tmp_path):
    code = (
        "import sys, socket\n"
        "sys.path.insert(0, %r)\n"
        "def boom(*a, **k):\n"
        "    raise AssertionError('network used')\n"
        "socket.socket = boom\n"
        "socket.create_connection = boom\n"
        "import resident.wake\n"
        "assert resident.wake.main(['--fake', '--quiet', '--date', '2026-12-23', '--seed', '2', '--state-dir', %r]) == 0\n"
        "assert 'resident.sync' not in sys.modules and 'urllib.request' not in sys.modules\n"
        "print('ok')\n"
    ) % (REPO, str(tmp_path))
    env = dict(os.environ, NOYVJ_ADMIN_TOKEN=ADMIN, NOYVJ_OWNER_TOKEN=OWNER)
    out = subprocess.run([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    assert out.returncode == 0 and out.stdout.decode().strip().splitlines()[-1] == "ok", out.stderr.decode()


def test_run_wake_never_syncs_even_with_tokens_set(tmp_path, monkeypatch):
    monkeypatch.setenv("NOYVJ_ADMIN_TOKEN", ADMIN)
    monkeypatch.setenv("NOYVJ_OWNER_TOKEN", OWNER)

    def boom(*a, **k):
        raise AssertionError("sync was called")
    monkeypatch.setattr(sync_mod, "sync_resident", boom)
    wake.run_wake(str(tmp_path), fake=True, date="2026-12-23", seed=2)


def test_sync_flag_publishes_after_the_wake(stub, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NOYVJ_ADMIN_TOKEN", ADMIN)
    monkeypatch.setenv("NOYVJ_OWNER_TOKEN", OWNER)
    code, out, err = run_main(["--fake", "--quiet", "--date", "2026-12-23", "--seed", "2", "--state-dir", str(tmp_path), "--sync", "--sync-url", stub.url], capsys)
    assert code == 0 and err == ""
    assert "\nsync: " in out and ADMIN not in out and OWNER not in out
    assert sorted(stub.notes) == ["resident-diary", "resident-dreams", "resident-requests", "resident-state", "resident-usage"]


def test_a_failed_sync_never_fails_the_wake(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NOYVJ_ADMIN_TOKEN", ADMIN)
    monkeypatch.setenv("NOYVJ_OWNER_TOKEN", OWNER)
    s = Stub()
    url = s.url
    s.close()
    code, out, err = run_main(["--fake", "--quiet", "--date", "2026-12-23", "--seed", "2", "--state-dir", str(tmp_path), "--sync", "--sync-url", url], capsys)
    assert code == 0
    assert err.startswith("sync failed: ") and err.count("\n") == 1 and ADMIN not in err + out and OWNER not in err + out
    assert os.path.exists(tmp_path / "state.json") and os.path.exists(tmp_path / "diary.md")


def test_an_unexpected_error_inside_sync_is_caught(tmp_path, monkeypatch, capsys):
    def boom(*a, **k):
        raise RuntimeError("secret " + ADMIN)
    monkeypatch.setattr(sync_mod, "sync_resident", boom)
    code, out, err = run_main(["--fake", "--quiet", "--date", "2026-12-23", "--seed", "2", "--state-dir", str(tmp_path), "--sync"], capsys)
    assert code == 0 and err == "sync failed: RuntimeError\n"


# ------------------------------------------------------------------------------------------------ diary records

def test_every_wake_appends_a_structured_diary_record(tmp_path):
    wake.run_wake(str(tmp_path), fake=True, date="2026-12-23", seed=2)
    wake.run_wake(str(tmp_path), fake=True, date="2026-12-24", seed=3)
    lines = [json.loads(x) for x in open(tmp_path / "diary.jsonl", encoding="utf-8")]
    assert len(lines) == 2 and lines[0]["id"] != lines[1]["id"]
    assert set(lines[0]) == {"id", "date", "wake", "text", "mood", "mode"}
    assert not lines[0]["text"].startswith("## ") and "Tallies" in lines[0]["text"]
    assert [r["id"] for r in diary.read_records(str(tmp_path))] == [x["id"] for x in lines]


def test_old_diaries_without_records_are_read_from_the_markdown(tmp_path):
    wake.run_wake(str(tmp_path), fake=True, date="2026-12-23", seed=2)
    os.remove(tmp_path / "diary.jsonl")
    recs = diary.read_records(str(tmp_path))
    assert len(recs) == 1 and recs[0]["mood"] is None and "Tallies" in recs[0]["text"]
    assert diary.read_records(str(tmp_path / "nothing")) == []


def test_a_duplicated_entry_is_not_listed_twice(tmp_path):
    wake.run_wake(str(tmp_path), fake=True, date="2026-12-23", seed=2)
    recs = diary.read_records(str(tmp_path))
    assert len(recs) == 1   # the jsonl record and the same entry in diary.md count once
