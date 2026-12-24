"""Reads catalog.json, the summaries of every current and planned game (scripts/generate-resident-catalog.py writes it).
A missing or broken file is an empty catalogue: nothing to wish for or ask about beyond the built-in ideas."""

import os

from resident import books

FILE = "catalog.json"
FOLDER = os.path.dirname(os.path.abspath(__file__))


def load(folder=None):
    games = books.read_json(folder or FOLDER, FILE).get("games")
    if not isinstance(games, list):
        return []
    return [g for g in games if isinstance(g, dict) and isinstance(g.get("slug"), str) and isinstance(g.get("name"), str)]


def doorless(games):
    """Built games the resident cannot play yet."""
    return [g for g in games if g.get("built") and not g.get("adapter")]
