"""RES-11: its own account and save slot, against a stub server. It never creates an account or writes a credential."""

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from resident import account, wake

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PASSWORD = "pw-SECRET-123456"
TOKEN = "session-TOKEN-zzzz"


class Site:
    """A stand-in for login, the save list and the slot write."""

    def __init__(self):
        self.requests = []
        self.saves = {}   # (game, slot) -> save_data
        self.fail = {}    # path -> status
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _handle(self, method):
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length).decode("utf-8")) if length else None
                outer.requests.append((method, self.path, dict((k.lower(), v) for k, v in self.headers.items()), body))
                status, answer = outer.fail.get(self.path, 200), {}
                if status == 200:
                    if self.path == "/auth/login":
                        status = 200 if body["password"] == PASSWORD else 401
                        answer = {"bearer_token": TOKEN, "username": body["username"]}
                    elif self.headers.get("Authorization") != "Bearer " + TOKEN:
                        status = 401
                    elif method == "GET":
                        answer = [{"game_id": g, "slot": n, "save_data": d} for (g, n), d in outer.saves.items()]
                    else:
                        game, slot = self.path.split("/")[4], int(self.path.split("/")[6])
                        outer.saves[(game, slot)] = body["save_data"]
                raw = json.dumps(answer).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                self._handle("GET")

            def do_PUT(self):
                self._handle("PUT")

            def do_POST(self):
                self._handle("POST")

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def calls(self):
        return [(m, p) for m, p, _h, _b in self.requests]


@pytest.fixture
def site():
    s = Site()
    yield s
    s.close()


def write_account(tmp_path, text="username=aitest-ohm\npassword=%s\n" % PASSWORD):
    path = tmp_path / "account-file"
    path.write_text(text, encoding="utf-8")
    return str(path)


def signed(site, password=PASSWORD):
    return account.AccountSaves({"username": "aitest-ohm", "password": password}, site.url)


def test_no_file_means_nothing_happens(tmp_path):
    assert account.read_account(str(tmp_path / "nothing")) == (None, None)


def test_the_file_is_read_and_owner_or_unmarked_accounts_are_refused(tmp_path):
    assert account.read_account(write_account(tmp_path)) == ({"username": "aitest-ohm", "password": PASSWORD}, None)
    for text, word in (("username=noyvj\npassword=x\ntest_account=yes\n", "owner"), ("username=ohm\npassword=x\n", "test data"),
                       ("username=aitest-ohm\n", "password"), ("junk", "username")):
        found, why = account.read_account(write_account(tmp_path, text))
        assert found is None and word in why, text
    assert account.read_account(write_account(tmp_path, "# c\nusername=Ohm\npassword=x\ntest_account=yes\n"))[0]["username"] == "ohm"


def test_only_sign_in_and_its_own_slot_are_reachable():
    assert account.allowed("POST", "/auth/login") and account.allowed("GET", "/users/me/saves")
    assert account.allowed("PUT", "/users/me/saves/signal/slots/1")
    for method, path in (("POST", "/auth/signup"), ("PUT", "/leaderboards/signal/x"), ("POST", "/ratings"), ("POST", "/scores"),
                         ("POST", "/pools/signal/x"), ("PUT", "/users/me/saves/signal/slots/2"),
                         ("PUT", "/users/me/saves/sol/slots/1"), ("DELETE", "/users/me"), ("PUT", "/users/me/profile")):
        assert not account.allowed(method, path), path


def test_a_wake_saves_to_its_slot_and_the_next_one_carries_on(site, tmp_path):
    first = wake.run_wake(str(tmp_path / "a"), fake=True, mode="daily_easy", date="2026-12-23", seed=1, account=signed(site))
    assert first["account_problem"] is None
    saved = site.saves[("signal", 1)]
    assert "daily:easy:2026-12-23" in json.dumps(saved) or "2026-12-23" in json.dumps(saved["days"])
    assert site.calls() == [("POST", "/auth/login"), ("GET", "/users/me/saves"), ("PUT", "/users/me/saves/signal/slots/1")]
    # another machine with nothing local: the site's save says today's easy one is already played
    second = wake.run_wake(str(tmp_path / "b"), fake=True, mode="daily_easy", date="2026-12-23", seed=2, account=signed(site))
    assert second["mode"] == "practice" and "already played" in second["diary_entry"]
    after = site.saves[("signal", 1)]
    assert set(saved["days"]) <= set(after["days"])    # the save grows, nothing is lost


def test_without_an_account_it_still_keeps_a_local_save(tmp_path):
    wake.run_wake(str(tmp_path), fake=True, mode="daily_easy", date="2026-12-23", seed=1)
    assert json.loads((tmp_path / "signal-save.json").read_text())["days"]
    again = wake.run_wake(str(tmp_path), fake=True, mode="daily_easy", date="2026-12-23", seed=2)
    assert again["mode"] == "practice"


@pytest.mark.parametrize("path", ["/auth/login", "/users/me/saves"])
def test_a_failed_sign_in_or_read_never_writes_and_never_stops_the_wake(site, tmp_path, path):
    site.fail[path] = 500
    res = wake.run_wake(str(tmp_path), fake=True, date="2026-12-23", seed=1, account=signed(site))
    assert "500" in res["account_problem"] and res["signals"]["finished"]
    assert [m for m, _p in site.calls() if m == "PUT"] == []
    assert PASSWORD not in res["account_problem"] and TOKEN not in res["account_problem"]


def test_a_save_the_game_cannot_read_is_not_overwritten(site, tmp_path):
    site.saves[("signal", 1)] = {"schema": 999, "days": {}}
    res = wake.run_wake(str(tmp_path), fake=True, date="2026-12-23", seed=1, account=signed(site))
    assert "left as it is" in res["account_problem"] and site.saves[("signal", 1)]["schema"] == 999


def test_the_command_signs_in_from_the_file_and_writes_no_credential_anywhere(site, tmp_path, capsys, monkeypatch):
    path = write_account(tmp_path)
    before = open(path).read()
    state = tmp_path / "state"
    code = wake.main(["--fake", "--date", "2026-12-23", "--seed", "1", "--state-dir", str(state), "--account-file", path,
                      "--sync-url", site.url])
    out = capsys.readouterr()
    assert code == 0 and ("signal", 1) in site.saves and open(path).read() == before
    written = "".join(p.read_text(encoding="utf-8") for p in state.iterdir()) + out.out + out.err
    assert PASSWORD not in written and TOKEN not in written
    assert ("POST", "/auth/signup") not in site.calls()
    assert json.loads((state / "usage.jsonl").read_text().splitlines()[0])["account_save"] == "saved"


def test_a_wrong_password_is_one_line(site, tmp_path, capsys):
    path = write_account(tmp_path, "username=aitest-ohm\npassword=wrong-PW-999\n")
    code = wake.main(["--fake", "--quiet", "--date", "2026-12-23", "--state-dir", str(tmp_path / "s"), "--account-file", path,
                      "--sync-url", site.url])
    err = capsys.readouterr().err
    assert code == 0 and err.count("\n") == 1 and "401" in err and "wrong-PW-999" not in err


def test_a_wake_with_no_account_file_loads_no_network_library(tmp_path):
    code = ("import sys, os\nsys.path.insert(0, %r)\n"
            "import resident.wake\n"
            "assert resident.wake.main(['--fake', '--quiet', '--date', '2026-12-23', '--state-dir', %r, '--account-file', %r]) == 0\n"
            "assert 'urllib.request' not in sys.modules and 'socket' not in sys.modules\n") % (REPO, str(tmp_path / "s"), str(tmp_path / "none"))
    subprocess.run([sys.executable, "-I", "-c", code], check=True, stdout=subprocess.PIPE)


def test_no_source_file_can_create_an_account():
    for folder, _dirs, files in os.walk(os.path.join(REPO, "resident")):
        if os.path.basename(folder) in ("tests", "__pycache__"):
            continue
        for name in (f for f in files if f.endswith(".py")):
            with open(os.path.join(folder, name), encoding="utf-8") as handle:
                assert "/auth/signup" not in handle.read(), name
