"""Owner-notes sync: publishes the resident's private state to the owner notes store, three notes:

    resident-state   moods, biases, memories, history, and a placeholder for the current wish
    resident-diary   the newest diary entries (id, date, text, mood snapshot), oldest dropped to stay under the size cap
    resident-usage   the recent usage records and the totals

The notes are read by the owner-gated page resident.html (GET /owner/notes/<key> with the owner's session token).
Nothing here runs unless a wake is started with --sync (resident/wake.py): the rest of the package does no network I/O,
and this is the only module that imports a network library (a test pins that).

Each note is PULLED first, MERGED with this machine's copy and then written back, so a second machine does not wipe
the first. The merge works on the published copy only; the local state.json is never changed by a sync.
  * state:  the side with the newer ``updated`` supplies moods, biases, counters and history (this machine wins a tie);
            memories are the union (the same id, text and time counted once; the same id for a different moment keeps both);
            keys the owner page writes (``wish``, ``wishes``) are kept from the server copy, never overwritten.
  * diary:  union by entry id, ordered by date then wake, the oldest dropped first when the note would be too big.
  * usage:  union of identical records, newest 200 kept.
A failure (no token, offline, a refusal, a note too big) is reported as ONE line and never raises, so it never stops a wake.

AUTH (see backend app/routes_owner.py). Reading a note accepts the admin token (header X-Admin-Token) or the owner's
session token (Authorization: Bearer). WRITING a note accepts ONLY the owner's session token: the backend deliberately
refuses the AI admin token for PUT. So a write needs the owner token in the env var NOYVJ_OWNER_TOKEN or in the file
<state-dir>/owner-token (git-ignored, private); the admin token (env NOYVJ_ADMIN_TOKEN or the repo's .ai-admin-token)
is sent as well, so the sync works unchanged if the backend later lets the admin token write resident-* notes.
Tokens are never printed, logged or put in a URL; any message that could contain one is scrubbed first.
"""

import json
import os
import platform
import urllib.error
import urllib.parse
import urllib.request
import zlib

from resident import diary as diary_mod
from resident import books
from resident import state as st

DEFAULT_BASE_URL = "https://noyvjgames.fastapicloud.dev"
NOTE_STATE = "resident-state"
NOTE_DIARY = "resident-diary"
NOTE_USAGE = "resident-usage"
NOTE_DREAMS = "resident-dreams"
NOTE_WISH = "resident-wish"
NOTE_REQUESTS = "resident-requests"
NOTE_OWNER = "resident-owner"       # the owner's button answers: written only by resident.html, only read here
# Notes that hold a list of records with ids: (note, local file, list name)
ITEM_NOTES = ((NOTE_DREAMS, "dreams.json", "dreams"), (NOTE_WISH, "wishes.json", "wishes"),
              (NOTE_REQUESTS, "requests.json", "requests"))
NOTE_VERSION = 1
SERVER_NOTE_LIMIT = 1000000          # the backend's cap per note (app/routes_owner.py), counted on ASCII-escaped JSON
NOTE_SIZE_CAP = 600000               # what this module keeps a note under, well below the server's limit
MAX_USAGE_RECORDS = 200
MAX_ENTRY_TEXT = 4000
PRESERVED_REMOTE_KEYS = ("wish", "wishes")   # written by the owner page (RES-7), never overwritten from here
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36 NoyvjResident/1.0"
TIMEOUT_SECONDS = 15
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADMIN_TOKEN_FILE = os.path.join(REPO_ROOT, ".ai-admin-token")
OWNER_TOKEN_FILE_NAME = "owner-token"
LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")


class SyncError(Exception):
    """One note could not be synced; the message is safe to print (tokens are scrubbed before it is shown)."""


class SyncResult:
    def __init__(self, ok, line, notes=None, wrote=0):
        self.ok = ok
        self.line = line
        self.notes = notes or {}
        self.wrote = wrote


# ------------------------------------------------------------------------------------------------ settings

def _read_token_file(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read().strip()
    except (OSError, UnicodeDecodeError):
        return ""


def load_tokens(state_dir, env=None, admin_file=None):
    """(admin_token, owner_token), each '' when not set. The environment wins over the files."""
    env = os.environ if env is None else env
    admin = (env.get("NOYVJ_ADMIN_TOKEN") or "").strip() or _read_token_file(admin_file or ADMIN_TOKEN_FILE)
    owner = (env.get("NOYVJ_OWNER_TOKEN") or "").strip() or _read_token_file(os.path.join(state_dir, OWNER_TOKEN_FILE_NAME))
    return admin, owner


def base_url_from(value=None, env=None):
    env = os.environ if env is None else env
    return (value or env.get("NOYVJ_API_BASE") or DEFAULT_BASE_URL).strip().rstrip("/")


def check_base_url(base):
    """Raises SyncError unless ``base`` is https, or plain http to this machine (so a token never crosses the network unencrypted)."""
    parts = urllib.parse.urlsplit(base)
    host = parts.hostname or ""
    if parts.scheme == "https" and host:
        return
    if parts.scheme == "http" and host in LOOPBACK_HOSTS:
        return
    raise SyncError("the server address must start with https:// (plain http is only allowed for localhost)")


def default_machine():
    return (platform.node() or "").split(".")[0][:40] or "mac"


def _scrub(text, tokens):
    text = str(text)
    for token in tokens:
        if token and len(token) >= 4:
            text = text.replace(token, "***")
    return text


# ------------------------------------------------------------------------------------------------ http

def _opener(base):
    if (urllib.parse.urlsplit(base).hostname or "") in LOOPBACK_HOSTS:
        return urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return urllib.request.build_opener()


def _call(opener, method, url, headers, body=None):
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, exc.read()
        finally:
            exc.close()
    except (urllib.error.URLError, OSError, ValueError) as exc:
        reason = getattr(exc, "reason", exc)
        raise SyncError("could not reach the server (%s)" % (reason.__class__.__name__ if not isinstance(reason, str) else reason))


def _headers(admin, owner, with_body):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if admin:
        headers["X-Admin-Token"] = admin
    if owner:
        headers["Authorization"] = "Bearer " + owner
    if with_body:
        headers["Content-Type"] = "application/json"
    return headers


def note_json(value):
    """The exact text the server will measure (ASCII-escaped, compact)."""
    return json.dumps(value, separators=(",", ":"), sort_keys=True)


def fetch_note(opener, base, key, admin, owner):
    """The note's value (None when it does not exist yet). Raises SyncError."""
    status, raw = _call(opener, "GET", "%s/owner/notes/%s" % (base, key), _headers(admin, owner, False))
    if status in (401, 403):
        raise SyncError("%s: the server refused the token (%d)" % (key, status))
    if status == 503:
        raise SyncError("%s: the server has no admin access configured (503)" % key)
    if status != 200:
        raise SyncError("%s: could not read it (server said %d)" % (key, status))
    try:
        body = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise SyncError("%s: the server's answer was not JSON" % key)
    value = body.get("value") if isinstance(body, dict) else None
    return value if isinstance(value, dict) else None


def put_note(opener, base, key, value, admin, owner):
    if key == NOTE_OWNER:
        raise SyncError("%s: only the owner's page writes this note" % key)
    text = note_json(value)
    if len(text.encode("utf-8")) > SERVER_NOTE_LIMIT:
        raise SyncError("%s: the note is too big to send (%d bytes)" % (key, len(text)))
    body = json.dumps({"value": value}, separators=(",", ":"), sort_keys=True).encode("utf-8")
    status, _raw = _call(opener, "PUT", "%s/owner/notes/%s" % (base, key), _headers(admin, owner, True), body)
    if status in (401, 403):
        raise SyncError("%s: the server refused the write (%d): writing needs the owner's session token, see resident/README.md" % (key, status))
    if status == 413:
        raise SyncError("%s: the server said the note is too big (413)" % key)
    if status != 200:
        raise SyncError("%s: the write failed (server said %d)" % (key, status))


# ------------------------------------------------------------------------------------------------ local snapshots

def local_snapshots(state_dir, machine):
    """The three notes as this machine would publish them, or None for a note with nothing to say yet.
    Returns {"state": dict|None, "diary": dict|None, "usage": dict|None}."""
    from resident.usage import UsageLog
    out = {"state": None, "diary": None, "usage": None}
    state_path = os.path.join(state_dir, "state.json")
    if os.path.exists(state_path):
        state, _notes = st.load_state(state_path)
        out["state"] = {
            "version": NOTE_VERSION, "machine": machine, "updated": state.get("updated"),
            "character": state["character"], "style": state["style"], "moods": state["moods"],
            "biases": state["biases"], "memories": state["memories"], "counters": state["counters"],
            "history": state["history"], "wish": None,
        }
    records = diary_mod.read_records(state_dir)
    if records:
        entries = []
        for rec in records:
            entries.append({"id": rec["id"], "date": str(rec.get("date") or ""), "wake": int(rec.get("wake") or 0),
                            "text": str(rec["text"])[:MAX_ENTRY_TEXT], "mood": rec.get("mood") if isinstance(rec.get("mood"), dict) else None,
                            "mode": rec.get("mode"), "machine": machine})
        out["diary"] = {"version": NOTE_VERSION, "updated": entries[-1]["date"], "entries": entries}
    usage = UsageLog(state_dir).read()
    if usage:
        out["usage"] = {"version": NOTE_VERSION, "updated": str(usage[-1].get("at") or ""), "records": usage[-MAX_USAGE_RECORDS:]}
    for _key, name, list_key in ITEM_NOTES:
        items = books.read_items(state_dir, name, list_key)
        out[list_key] = {"version": NOTE_VERSION, list_key: items} if items else None
    return out


# ------------------------------------------------------------------------------------------------ merging

def _list(value):
    return value if isinstance(value, list) else []


def _short(text):
    return "%04x" % (zlib.crc32(text.encode("utf-8")) & 0xFFFF)


def merge_memories(remote, local):
    """Union by (id, text, created). The same id on two machines for different moments keeps both; the server's copy gets a suffix."""
    merged = []
    seen = set()
    taken = set()
    for item in _list(local):
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            key = (item["id"], item.get("text"), item.get("created"))
            if key not in seen:
                seen.add(key)
                taken.add(item["id"])
                merged.append(item)
    for item in _list(remote):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        key = (item["id"], item.get("text"), item.get("created"))
        if key in seen:
            continue
        seen.add(key)
        if item["id"] in taken:
            item = dict(item)
            item["id"] = "%s-%s" % (item["id"], _short(str(item.get("text"))))
        merged.append(item)
    merged.sort(key=lambda m: (str(m.get("created") or ""), m["id"]))
    return merged


def merge_state(remote, local):
    """The published state note after merging the server's copy into this machine's. ``local`` None gives ``remote`` back."""
    if not isinstance(local, dict):
        return remote
    if not isinstance(remote, dict):
        return local
    local_wins = str(local.get("updated") or "") >= str(remote.get("updated") or "")
    winner = local if local_wins else remote
    merged = dict(winner)
    merged["version"] = NOTE_VERSION
    merged["memories"] = merge_memories(remote.get("memories"), local.get("memories"))[-st.MAX_MEMORIES:]
    merged["wish"] = None
    for key in PRESERVED_REMOTE_KEYS:
        if key in remote:
            merged[key] = remote[key]
    return merged


def _entry_sort_key(entry):
    return (str(entry.get("date")), int(entry.get("wake") or 0), str(entry.get("id")))


def merge_diary(remote, local):
    by_id = {}
    for source in (remote, local):  # the local copy wins an id clash
        for entry in _list((source or {}).get("entries")):
            if isinstance(entry, dict) and isinstance(entry.get("id"), str) and isinstance(entry.get("text"), str):
                by_id[entry["id"]] = entry
    entries = sorted(by_id.values(), key=_entry_sort_key)
    updated = max(str((local or {}).get("updated") or ""), str((remote or {}).get("updated") or ""))
    return {"version": NOTE_VERSION, "updated": updated, "entries": entries}


def merge_usage(remote, local):
    seen = {}
    for source in (remote, local):
        for record in _list((source or {}).get("records")):
            if isinstance(record, dict):
                seen[json.dumps(record, sort_keys=True)] = record
    records = sorted(seen.values(), key=lambda r: (str(r.get("at") or ""), json.dumps(r, sort_keys=True)))
    updated = max(str((local or {}).get("updated") or ""), str((remote or {}).get("updated") or ""))
    return {"version": NOTE_VERSION, "updated": updated, "records": records[-MAX_USAGE_RECORDS:]}


def merge_items(remote, local, list_key):
    """Union by id. A closed record beats an open one (so an old copy cannot reopen it), else this machine's wins."""
    by_id = {}
    for source in (remote, local):
        for item in _list((source or {}).get(list_key)):
            if isinstance(item, dict) and isinstance(item.get("id"), str):
                old = by_id.get(item["id"])
                if old is not None and _closed(old) and not _closed(item):
                    continue
                by_id[item["id"]] = item
    items = sorted(by_id.values(), key=lambda i: (str(i.get("created") or i.get("date") or ""), i["id"]))
    return {"version": NOTE_VERSION, list_key: items}


def _closed(item):
    return item.get("status") not in (None, "active", "open")


def fit_to_size(value, list_key, limit=NOTE_SIZE_CAP):
    """Drop the oldest items of ``value[list_key]`` (the front of the list) until the note is under ``limit`` bytes; the newest one always stays."""
    items = value.get(list_key)
    dropped = 0
    while isinstance(items, list) and len(items) > 1 and len(note_json(value)) > limit:
        items.pop(0)
        dropped += 1
    return dropped


# ------------------------------------------------------------------------------------------------ the sync

def _describe(key, value):
    for note, _name, list_key in ITEM_NOTES:
        if key == note:
            return "%s %d" % (list_key, len(_list((value or {}).get(list_key))))
    if key == NOTE_DIARY:
        return "diary %d entries" % len(_list((value or {}).get("entries")))
    if key == NOTE_USAGE:
        return "usage %d records" % len(_list((value or {}).get("records")))
    return "state %d memories" % len(_list((value or {}).get("memories")))


def pull_for_wake(state_dir, base_url=None, admin_token="", owner_token=""):
    """Before a wake: fetch the owner's answers into owner.json and fold the published lists into the local ones (so a
    second machine knows about the active wish). Never raises; returns a SyncResult with one line."""
    tokens = (admin_token or "", owner_token or "")
    try:
        base = base_url_from(base_url)
        check_base_url(base)
        if not any(tokens):
            raise SyncError("no token: set NOYVJ_ADMIN_TOKEN or keep .ai-admin-token in the repo")
        opener = _opener(base)
        answers = fetch_note(opener, base, NOTE_OWNER, *tokens)
        if answers is not None:
            books.write_json(state_dir, "owner.json", answers)
        for note, name, list_key in ITEM_NOTES:
            remote = fetch_note(opener, base, note, *tokens)
            local = {list_key: books.read_items(state_dir, name, list_key)}
            merged = merge_items(remote, local, list_key)[list_key]
            if merged:
                books.write_items(state_dir, name, list_key, merged)
    except SyncError as exc:
        return SyncResult(False, "could not fetch the owner's answers: %s" % _scrub(exc, tokens))
    except Exception as exc:  # never stop a wake
        return SyncResult(False, "could not fetch the owner's answers: unexpected %s" % exc.__class__.__name__)
    return SyncResult(True, "sync: fetched the owner's answers")


def sync_resident(state_dir, base_url=None, admin_token="", owner_token="", machine=None, size_cap=NOTE_SIZE_CAP):
    """Pull, merge and push the three notes. Never raises: the result's ``line`` is the one line to show.
    ``ok`` is True when every note is up to date on the server."""
    admin_token = admin_token or ""
    owner_token = owner_token or ""
    tokens = (admin_token, owner_token)
    try:
        base = base_url_from(base_url)
        check_base_url(base)
        if not admin_token and not owner_token:
            raise SyncError("no token: set NOYVJ_ADMIN_TOKEN (or keep .ai-admin-token in the repo) and NOYVJ_OWNER_TOKEN for writes")
        machine = (machine or default_machine())
        local = local_snapshots(state_dir, machine)
    except SyncError as exc:
        return SyncResult(False, "sync failed: %s" % _scrub(exc, tokens))
    except Exception as exc:  # a broken local file must not crash a wake
        return SyncResult(False, "sync failed: could not read the local files (%s)" % exc.__class__.__name__)
    if not any(local.values()):
        return SyncResult(True, "sync: nothing to send yet (Ohm has not woken)")

    opener = _opener(base)
    parts, problems, wrote = [], [], 0
    notes = {}
    plan = ((NOTE_STATE, "state", merge_state, "memories"), (NOTE_DIARY, "diary", merge_diary, "entries"),
            (NOTE_USAGE, "usage", merge_usage, "records"))
    for note, _name, list_name in ITEM_NOTES:
        plan += ((note, list_name, lambda r, mine, k=list_name: merge_items(r, mine, k), list_name),)
    for key, slot, merger, list_key in plan:
        if local[slot] is None:
            continue
        try:
            remote = fetch_note(opener, base, key, admin_token, owner_token)
            merged = merger(remote, local[slot])
            fit_to_size(merged, list_key, size_cap)
            if len(note_json(merged)) > size_cap:
                raise SyncError("%s: the note is still too big after dropping old items" % key)
            if note_json(merged) != note_json(remote):
                put_note(opener, base, key, merged, admin_token, owner_token)
                wrote += 1
            notes[key] = merged
            parts.append(_describe(key, merged))
        except SyncError as exc:
            problems.append(_scrub(exc, tokens))
        except Exception as exc:  # never crash a wake
            problems.append("%s: unexpected %s" % (key, exc.__class__.__name__))
        if problems and (problems[-1].find("refused") != -1 or problems[-1].find("reach") != -1):
            break  # the same cause would stop the rest too
    if problems:
        return SyncResult(False, "sync failed: " + "; ".join(problems), notes, wrote)
    return SyncResult(True, "sync: %s (%d written)" % (", ".join(parts), wrote), notes, wrote)
