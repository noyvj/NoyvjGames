"""Shared Station -- reading what the page collected from the player's saves. Pure and read-only.

The page hands over a list of {"game": slug, "data": save-data} read from this browser, the signed-in account and the
player's own save codes. Only `achievements_earned` is looked at; everything else is ignored and nothing is written."""

import re

import deeds

ID_RE = re.compile(r"^[a-z0-9_]{1,64}$")
MAX_IDS = 200
MAX_SOURCES = 2000


def earned_in(data):
    """The achievement ids in one save, or an empty set for anything malformed."""
    if not isinstance(data, dict):
        return set()
    found = data.get("achievements_earned")
    if not isinstance(found, list):
        return set()
    return {i for i in found[:MAX_IDS] if isinstance(i, str) and ID_RE.match(i)}


def facts_from(sources):
    """game slug -> set of earned ids: the union over every source (a light earned once stays earned)."""
    facts = {}
    if not isinstance(sources, list):
        return facts
    for source in sources[:MAX_SOURCES]:
        if not isinstance(source, dict) or source.get("game") not in deeds.DEED_GAMES:
            continue
        found = earned_in(source.get("data"))
        if found:
            facts.setdefault(source["game"], set()).update(found)
    return facts
