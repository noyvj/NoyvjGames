"""Chronicle -- things to come back to: the puzzle shelf (named puzzle layouts that can be played again) and
restore points (a named copy of the board in play, to rewind to). Rewinding never takes anything from the archive.

A puzzle is a pure function of set, chapter and round, so a shelf entry only needs those. A timeline entry is
{name, set, section, round}; the other boards add "mode" and keep the chapter or account id in "section"."""

import json

from actions import _Bad, _str
from core import BOOKMARK_NAME_MAX, MAX_BOOKMARKS, S, SETS
from views import (_account_unlocked, _astart, _myth_unlocked, _mstart, _start, _unlocked, _web_unlocked,
                   _wstart)

BOARDS = {"timeline": ("session", "section"), "web": ("wsession", "chapter"), "myth": ("msession", "chapter"),
          "account": ("asession", "account")}
BOARD_WORDS = {"timeline": "Timeline", "web": "Cause web", "myth": "Myth or record", "account": "Whose account?"}

ACTIONS = {}
READERS = {}
CLEANERS = {}          # mode -> the engine's own session check, filled by game.py
MAX_RESTORES = 10


def _item(cset, mode, ident):
    finder = {"timeline": cset.section, "web": cset.web_chapter, "myth": cset.myth_chapter, "account": cset.account}[mode]
    return finder(ident)


def _title(cset, mode, item):
    return cset.events[item["event"]]["title"] if mode == "account" else item["title"]


def _clean(raw):
    """A shelf entry, or None if anything about it is not what the engine could have made."""
    if not isinstance(raw, dict):
        return None
    name, set_id, ident, round_no = raw.get("name"), raw.get("set"), raw.get("section"), raw.get("round")
    mode = raw.get("mode", "timeline")
    if not (isinstance(name, str) and name.strip() and len(name) <= BOOKMARK_NAME_MAX and isinstance(mode, str) and mode in BOARDS
            and isinstance(set_id, str) and isinstance(ident, str) and len(set_id) <= 80 and len(ident) <= 80
            and type(round_no) is int and 0 <= round_no <= 10000):
        return None
    if set_id in SETS and _item(SETS[set_id], mode, ident) is None:
        return None
    entry = {"name": name.strip(), "set": set_id, "section": ident, "round": round_no}
    if mode != "timeline":
        entry["mode"] = mode
    return entry


def current():
    """The board in play as (mode, session), or None."""
    mode = S["settings"].get("mode", "timeline")
    if mode not in BOARDS:
        return None
    sess = S[BOARDS[mode][0]]
    return (mode, sess) if sess and sess.get("set") in SETS else None


def _find(name):
    return next((i for i, e in enumerate(S["bookmarks"]) if e["name"] == name), None)


def _act_bookmark(req):
    name = _str(req, "name").strip()
    if not name:
        raise _Bad("Give the bookmark a name.")
    if len(name) > BOOKMARK_NAME_MAX:
        raise _Bad("Names are at most 30 characters.")
    held = current()
    if held is None:
        raise _Bad("Open a puzzle first. Decision points and Review have no layout to keep.")
    mode, sess = held
    entry = {"name": name, "set": sess["set"], "section": sess[BOARDS[mode][1]], "round": sess["round"]}
    if mode != "timeline":
        entry["mode"] = mode
    i = _find(name)
    if i is not None:
        S["bookmarks"][i] = entry
        return True
    if len(S["bookmarks"]) >= MAX_BOOKMARKS:
        raise _Bad("The shelf is full (20). Remove one first.")
    S["bookmarks"].append(entry)
    return True


def _act_unbookmark(req):
    i = _find(_str(req, "name"))
    if i is None:
        raise _Bad("No bookmark with that name.")
    S["bookmarks"].pop(i)
    return True


def _act_bookmark_play(req):
    i = _find(_str(req, "name"))
    if i is None:
        raise _Bad("No bookmark with that name.")
    entry = S["bookmarks"][i]
    mode, set_id, ident = entry.get("mode", "timeline"), entry["set"], entry["section"]
    if set_id not in SETS:
        raise _Bad("That set is not in this version.")
    item = _item(SETS[set_id], mode, ident)
    unlocked = {"timeline": lambda: _unlocked(set_id, ident), "web": lambda: _web_unlocked(set_id, item),
                "myth": lambda: _myth_unlocked(set_id, item), "account": lambda: _account_unlocked(set_id, item)}[mode]
    if item is None or not unlocked():
        raise _Bad("That puzzle is still locked. Find more moments first.")
    S["settings"]["set"], S["settings"]["mode"] = set_id, mode
    {"timeline": _start, "web": _wstart, "myth": _mstart, "account": _astart}[mode](set_id, ident, entry["round"])
    return True


def _copy(data):
    return json.loads(json.dumps(data))


def _spot(name):
    return next((i for i, e in enumerate(S["restores"]) if e["name"] == name), None)


def _act_restore_save(req):
    name = _str(req, "name").strip()
    if not name or len(name) > BOOKMARK_NAME_MAX:
        raise _Bad("Give the restore point a name of at most 30 characters.")
    held = current()
    if held is None:
        raise _Bad("Open a puzzle first. Decision points and Review have nothing to rewind.")
    entry = {"name": name, "mode": held[0], "data": _copy(held[1])}
    i = _spot(name)
    if i is not None:
        S["restores"][i] = entry
    elif len(S["restores"]) >= MAX_RESTORES:
        raise _Bad("There are already 10 restore points. Remove one first.")
    else:
        S["restores"].append(entry)
    return True


def _act_restore_load(req):
    i = _spot(_str(req, "name"))
    if i is None:
        raise _Bad("No restore point with that name.")
    entry = S["restores"][i]
    session = CLEANERS[entry["mode"]](_copy(entry["data"]))
    if session is None:
        raise _Bad("That restore point no longer fits this version of the set.")
    S[BOARDS[entry["mode"]][0]] = session
    S["settings"]["set"], S["settings"]["mode"] = session["set"], entry["mode"]
    return True


def _act_restore_remove(req):
    i = _spot(_str(req, "name"))
    if i is None:
        raise _Bad("No restore point with that name.")
    S["restores"].pop(i)
    return True


ACTIONS.update({"restore_save": _act_restore_save, "restore_load": _act_restore_load,
                "restore_remove": _act_restore_remove})
ACTIONS.update({"bookmark": _act_bookmark, "unbookmark": _act_unbookmark, "bookmark_play": _act_bookmark_play})


def view(cset):
    rows = []
    for e in S["bookmarks"]:
        other = SETS.get(e["set"])
        mode = e.get("mode", "timeline")
        item = _item(other, mode, e["section"]) if other else None
        if item is None:
            continue
        rows.append({"name": e["name"], "about": "%s: %s, puzzle %d, %s" %
                     (BOARD_WORDS[mode], _title(other, mode, item), e["round"] + 1, other.title)})
    spots = []
    for e in S["restores"]:
        data, mode = e["data"], e["mode"]
        other = SETS.get(data["set"])
        item = _item(other, mode, data[BOARDS[mode][1]]) if other else None
        if item is not None:
            spots.append({"name": e["name"], "about": "%s: %s, puzzle %d" %
                          (BOARD_WORDS[mode], _title(other, mode, item), data["round"] + 1)})
    return {"shelf": rows, "restores": spots, "can_keep": current() is not None}


def saved():
    out = {"bookmarks": [dict(e) for e in S["bookmarks"]]} if S["bookmarks"] else {}
    if S["restores"]:
        out["restores"] = _copy(S["restores"])
    return out


def merge(data):
    raw = data.get("bookmarks") if isinstance(data.get("bookmarks"), list) else []
    for item in raw[:MAX_BOOKMARKS]:
        entry = _clean(item)
        if entry and _find(entry["name"]) is None and len(S["bookmarks"]) < MAX_BOOKMARKS:
            S["bookmarks"].append(entry)
    spots = data.get("restores") if isinstance(data.get("restores"), list) else []
    for item in spots[:MAX_RESTORES]:
        if not isinstance(item, dict) or not isinstance(item.get("mode"), str) or item["mode"] not in BOARDS:
            continue
        name, mode = item.get("name"), item["mode"]
        session = CLEANERS[mode](item.get("data"))        # the same check a saved session gets
        if (session and isinstance(name, str) and 0 < len(name.strip()) <= BOOKMARK_NAME_MAX
                and _spot(name) is None and len(S["restores"]) < MAX_RESTORES):
            S["restores"].append({"name": name, "mode": mode, "data": _copy(session)})
