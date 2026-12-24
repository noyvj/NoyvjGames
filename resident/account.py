"""The resident's OWN site account, used only to keep its game save with the normal save system.

The owner creates the account and writes its sign-in to ``.resident-account`` in the repo folder (git-ignored):

    username=aitest-ohm
    password=...
    # test_account=yes     (only needed if the name does not start with "aitest" and you flagged it in admin.html)

This code reads that file and nothing more: it never creates an account, never writes a credential, keeps the session
token in memory only, and works normally when the file is absent. It can reach exactly three things on the site:
sign in, list its own saves, and write its own slot 1 of a game it can play. Never a leaderboard, rating or pool.

The account must be marked as test data so its saves stay out of community statistics: a name starting with "aitest" is
marked automatically by the server; otherwise flag it in admin.html and add test_account=yes. The owner's account is
refused. urllib is imported only when a request is made, so a wake without the file loads no network library.
"""

import json
import os
import re

from resident.games import registry

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACCOUNT_FILE = os.path.join(REPO_ROOT, ".resident-account")
ACCOUNT_ENV = "RESIDENT_ACCOUNT_FILE"
TEST_PREFIX = "aitest"
OWNER_NAME = "noyvj"
SLOT = 1
SAVE_NAME = "Ohm"
TIMEOUT_SECONDS = 15
_SLOT_PATH = re.compile(r"^/users/me/saves/([a-z0-9-]+)/slots/%d$" % SLOT)


class AccountError(Exception):
    """Signing in or saving failed. The message is safe to print (no password, no token)."""


def account_path(value=None, env=None):
    env = os.environ if env is None else env
    return value or env.get(ACCOUNT_ENV) or ACCOUNT_FILE


def read_account(path):
    """(account, problem): ({"username", "password"}, None), (None, None) with no file, or (None, why it is not used)."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    except FileNotFoundError:
        return None, None
    except (OSError, UnicodeDecodeError):
        return None, "the account file could not be read"
    values = {}
    for line in text.split("\n"):
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#"):
            values[key.strip().lower()] = value.strip()
    name, password = values.get("username", "").lower(), values.get("password", "")
    if not name or not password:
        return None, "the account file needs a username= line and a password= line"
    if name == OWNER_NAME:
        return None, "that is the owner's account; Ohm needs its own"
    if not name.startswith(TEST_PREFIX) and values.get("test_account", "").lower() != "yes":
        return None, ("the account is not marked as test data. Use a name starting with \"%s\", or flag it in admin.html "
                      "and add test_account=yes to the file" % TEST_PREFIX)
    return {"username": name, "password": password}, None


def allowed(method, path):
    """The only requests this module may make."""
    if (method, path) in (("POST", "/auth/login"), ("GET", "/users/me/saves")):
        return True
    m = _SLOT_PATH.match(path)
    return method == "PUT" and bool(m) and registry.has_game(m.group(1))


class AccountSaves:
    """One signed-in session for one wake. ``account`` is what read_account gave; ``base_url`` the site's server."""

    def __init__(self, account, base_url):
        self._account = account
        self.base = str(base_url).rstrip("/")
        self._token = None

    def __repr__(self):
        return "AccountSaves(%r)" % self.base

    def _call(self, method, path, body=None):
        if not allowed(method, path):
            raise AccountError("refused to call %s %s" % (method, path))
        import urllib.error
        import urllib.request
        from resident import sync
        try:
            sync.check_base_url(self.base)
        except sync.SyncError as exc:
            raise AccountError(str(exc))
        headers = {"User-Agent": sync.USER_AGENT, "Accept": "application/json"}
        if self._token:
            headers["Authorization"] = "Bearer " + self._token
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
        request = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with sync._opener(self.base).open(request, timeout=TIMEOUT_SECONDS) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            status = exc.code
            exc.close()
            raise AccountError("the server answered %d to %s" % (status, path))
        except (urllib.error.URLError, OSError, ValueError) as exc:
            reason = getattr(exc, "reason", exc)
            raise AccountError("could not use the server (%s)" % reason.__class__.__name__)

    def login(self):
        body = self._call("POST", "/auth/login", {"username": self._account["username"], "password": self._account["password"]})
        token = body.get("bearer_token") if isinstance(body, dict) else None
        if not isinstance(token, str) or not token:
            raise AccountError("signing in gave no session")
        self._token = token

    def load(self, game_id):
        """This account's save data for ``game_id`` in slot 1, or None when there is none yet."""
        rows = self._call("GET", "/users/me/saves")
        if not isinstance(rows, list):
            raise AccountError("the save list was not understood")
        for row in rows:
            if isinstance(row, dict) and row.get("game_id") == game_id and row.get("slot") == SLOT:
                return row.get("save_data") if isinstance(row.get("save_data"), dict) else None
        return None

    def store(self, game_id, data):
        self._call("PUT", "/users/me/saves/%s/slots/%d" % (game_id, SLOT), {"save_data": data, "name": SAVE_NAME})
