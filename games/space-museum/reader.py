"""Space Museum -- reads which achievements other games have recorded, from data the page hands over. Read only: it never writes to, changes or
sends anything from another game. Two places are read, the same two the site's own pages use: the account's saves (GET /users/me/saves) and each
game's own "<slug>:state" copy in this browser."""

import json
import re

import catalogue

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def earned_in(data):
    """The achievement ids one save records (the hub-wide `achievements_earned` list)."""
    listed = data.get("achievements_earned") if isinstance(data, dict) else None
    return [a for a in listed if isinstance(a, str) and len(a) <= 64] if isinstance(listed, list) else []


def read(account=None, local=None):
    """[(game, achievement id)] in a stable order, every save slot and the local copy together. Malformed input is skipped."""
    found = {}
    for save in account if isinstance(account, list) else []:
        if isinstance(save, dict) and isinstance(save.get("game_id"), str) and SLUG.match(save["game_id"]):
            for aid in earned_in(save.get("save_data")):
                found[(save["game_id"], aid)] = True
    for slug, raw in (local if isinstance(local, dict) else {}).items():
        if not (isinstance(slug, str) and SLUG.match(slug) and isinstance(raw, str) and len(raw) <= 2000000):
            continue
        try:
            data = json.loads(raw)
        except (ValueError, RecursionError):
            continue
        for aid in earned_in(data):
            found[(slug, aid)] = True
    return sorted(k for k in found if catalogue.SITE_ID.match("s.%s.%s" % k))
